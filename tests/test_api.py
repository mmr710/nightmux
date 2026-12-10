"""test_api: /api/v1 tokens, bearer auth, scopes, rate limit, audit log, read endpoints."""
import io
import json
import os
import stat
import sys
import threading
import types

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import nightmux  # noqa: E402
from _iso import isolated  # noqa: E402

ROWS = [{"topic": "1", "session": "shop", "alive": True, "mode": "idle", "agent": "claude", "dir": "/w/shop/"},
        {"topic": "2", "session": "api", "alive": False, "mode": "offline", "agent": None, "dir": None}]
CFG = {"topics": {"1": "shop", "2": "api"}}


def call(method, path, tok, cfg=CFG):
    return nightmux.api_v1(method, path, f"Bearer {tok}" if tok else None, cfg, lambda: ROWS)


def test_tokens_are_hashed_and_private():
    with isolated(nightmux):
        tok = nightmux.token_new("hermes", ["read"])
        assert tok.startswith("nmt_") and len(tok) > 40
        p = os.path.join(nightmux.STATE_DIR, "api_tokens.json")
        assert stat.S_IMODE(os.stat(p).st_mode) == 0o600
        assert tok not in open(p).read()
        for bad in (("Hermes", ["read"]), ("x", []), ("x", ["root"]), ("hermes", ["read"])):
            try:
                nightmux.token_new(*bad)
            except ValueError:
                continue
            raise AssertionError(bad)
        assert nightmux.token_revoke("hermes") and not nightmux.token_revoke("hermes")
        assert call("GET", "/api/v1/projects", tok)[0] == 401


def test_auth_scope_method_and_read_endpoints():
    with isolated(nightmux):
        nightmux.has_session = lambda s: s == "shop"
        nightmux.pane = lambda s: ["old", "key sk-ant-api03-" + "a" * 40, "❯ "]
        nightmux.pane_state = lambda lines, quiet=False: "idle"
        r, w = nightmux.token_new("r", ["read"]), nightmux.token_new("w", ["prompt"])
        assert call("GET", "/api/v1/projects", None)[0] == 401
        assert call("GET", "/api/v1/projects", "nmt_" + "x" * 43)[0] == 401
        assert call("GET", "/api/v1/projects", w)[0] == 403
        assert call("POST", "/api/v1/projects", r)[0] == 405
        assert call("GET", "/api/v1/nope", r)[0] == 404
        assert call("GET", "/api/v1/events", r)[0] == 501
        st, body, _ = call("GET", "/api/v1/projects", r)
        assert st == 200 and body == [{"name": "api", "sessions": ["api"]}, {"name": "shop", "sessions": ["shop"]}], body
        st, body, _ = call("GET", "/api/v1/sessions", r)
        assert [(x["id"], x["state"]) for x in body] == [("shop", "idle"), ("api", "unknown")], body
        st, body, _ = call("GET", "/api/v1/sessions/shop/screen?lines=2", r)
        assert st == 200 and body["untrusted"] is True and body["state"] == "idle", body
        assert "sk-ant" not in body["text"] and "old" not in body["text"], body
        assert call("GET", "/api/v1/sessions/api/screen", r)[0] == 409
        assert call("GET", "/api/v1/sessions/other/screen", r)[0] == 404      # not a session nightmux owns
        log = open(os.path.join(nightmux.STATE_DIR, "api_audit.log")).read()
        assert r not in log and w not in log and '"token": "r"' in log and '"token": "-"' in log


def test_rate_limit():
    with isolated(nightmux):
        nightmux._api_hits.clear()
        tok = nightmux.token_new("r", ["read"])
        codes = [call("GET", "/api/v1/projects", tok)[0] for _ in range(nightmux.API_RATE + 1)]
        assert codes[:-1] == [200] * nightmux.API_RATE and codes[-1] == 429, codes[-3:]
        assert int(call("GET", "/api/v1/projects", tok)[2]["Retry-After"]) >= 1
        nightmux._api_hits.clear()


def test_handler_serves_api_without_the_cookie():
    with isolated(nightmux):
        nightmux._api_hits.clear()
        tok = nightmux.token_new("r", ["read"])
        h = nightmux.WebhookHandler.__new__(nightmux.WebhookHandler)
        h.path, h.headers, h.wfile = "/api/v1/projects", {"Authorization": f"Bearer {tok}"}, io.BytesIO()
        h.server = types.SimpleNamespace(cfg=CFG, state={}, lock=threading.Lock())
        sent = []
        h.send_response = lambda c: sent.append(c)
        h.send_header = lambda k, v: None
        h.end_headers = lambda: None
        nightmux.topics_status = lambda cfg, state: ROWS
        h.do_GET()
        assert sent == [200] and json.loads(h.wfile.getvalue())[0]["name"] == "api", (sent, h.wfile.getvalue())
        nightmux._api_hits.clear()


def test_tasks_and_prompts():
    with isolated(nightmux):
        rw = nightmux.token_new("mgr", ["read", "prompt"])
        ro = nightmux.token_new("viewer", ["read"])
        box = {"mode": "idle", "queue": [], "sent": [], "readonly": False}

        def act(kind, sess, text):
            if kind == "peek":
                return box["mode"], text in box["queue"]
            if kind == "unqueue":
                return bool(text in box["queue"] and not box["queue"].remove(text))
            if box["readonly"]:
                return "readonly"
            if box["mode"] == "waiting":
                return "🟠 a menu is open"
            if box["mode"] == "busy":
                box["queue"].append(text)
                return "📥 queued (1)"
            box["sent"].append(text)

        def post(path, tok, body):
            return nightmux.api_v1("POST", path, f"Bearer {tok}", CFG, lambda: ROWS, body, act)
        assert post("/api/v1/tasks", ro, {"session": "shop", "goal": "x"})[0] == 403
        assert post("/api/v1/tasks", rw, "nope")[0] == 400
        assert post("/api/v1/tasks", rw, {"session": "/etc", "goal": "x"})[0] == 404
        assert post("/api/v1/tasks", rw, {"session": "shop", "goal": " "})[0] == 400
        assert post("/api/v1/tasks", rw, {"session": "shop", "goal": "x" * 5000})[0] == 400
        code, body, _ = post("/api/v1/tasks", rw, {"session": "shop", "goal": "fix tests"})
        assert code == 202 and body["queued"] is False and box["sent"] == ["fix tests"]
        tid = body["task_id"]
        get = lambda p: nightmux.api_v1("GET", p, f"Bearer {ro}", CFG, lambda: ROWS, None, act)
        assert get(f"/api/v1/tasks/{tid}")[1]["state"] == "idle"
        box["mode"] = "busy"
        assert get(f"/api/v1/tasks/{tid}")[1]["state"] == "running"
        assert post("/api/v1/tasks", rw, {"session": "shop", "goal": "again"})[0] == 409
        assert post("/api/v1/sessions/shop/prompt", rw, {"text": "more"})[1] == {"queued": True}
        assert post(f"/api/v1/tasks/{tid}/cancel", rw, {})[0] == 409     # already running, not queued
        box["mode"] = "waiting"
        assert post("/api/v1/sessions/shop/prompt", rw, {"text": "hi"})[0] == 409
        box["mode"], box["readonly"] = "idle", True
        assert post("/api/v1/sessions/shop/prompt", rw, {"text": "hi"})[0] == 403
        box["readonly"], box["mode"] = False, "busy"
        nightmux._api_tasks.clear()
        tid = post("/api/v1/tasks", rw, {"session": "api", "goal": "later"})[1]["task_id"]
        assert get(f"/api/v1/tasks/{tid}")[1]["state"] == "queued"
        assert post(f"/api/v1/tasks/{tid}/cancel", rw, {})[1]["state"] == "cancelled"
        assert "later" not in box["queue"]
        assert "fix tests" not in open(os.path.join(nightmux.STATE_DIR, "api_audit.log")).read()


def test_text_cannot_reach_the_agents_shell():
    for bad in ("!id", "  !id", "\r!id", "\x01!id", "\x1b/permissions", "/clear"):
        assert nightmux.agent_command(bad), repr(bad)
        assert nightmux._api_send({"topics": {"1": "s"}}, "s", bad, None)[1][0] == 400
    assert not nightmux.agent_command("fix /etc handling!")
    assert nightmux.typeable("hello\r!id\x1b[Z\x03\tx") == "hello\n!id[Z    x"
    calls = []
    with nightmux.stubbed(tmux=lambda *a: calls.append(a) or "", agentless=lambda s: False,
                          close_picker=lambda s: None, settle=lambda s, t: True):
        assert nightmux.inject("s", "hi\r!id;")
    sent = [a for c in calls for a in c]
    assert "!id\\;" in sent and not any("\r" in a for a in sent)


def test_a_typed_task_is_busy_until_its_turn_shows():
    st = {"mode": "idle", "ran": False, "last_at": 100.0}
    assert nightmux._api_mode(st, 105.0) == "busy"
    assert nightmux._api_mode(st, 200.0) == "idle"
    assert nightmux._api_mode(dict(st, ran=True), 105.0) == "idle"

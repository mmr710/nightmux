"""test_mcp_http: the read-only MCP server a cloud assistant logs in to."""
import base64
import hashlib
import json
import os
import stat
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import nightmux  # noqa: E402
from _iso import isolated  # noqa: E402

BACK = "https://claude.ai/api/mcp/auth_callback"
VERIFIER = "v" * 43
CHALLENGE = base64.urlsafe_b64encode(hashlib.sha256(VERIFIER.encode()).digest()).rstrip(b"=").decode()
ASK = {"response_type": "code", "redirect_uri": BACK, "state": "xyz",
       "code_challenge": CHALLENGE, "code_challenge_method": "S256"}
ME = {"X-Forwarded-For": "100.101.102.103"}      # the owner, on the tailnet
CLAUDE = {"X-Forwarded-For": "160.79.104.10"}


def form(**kw):
    return urllib.parse.urlencode(kw).encode()


def login(app, now=1000.0):
    secret = nightmux._mcp_http_state()["passphrase"]
    st, headers, _ = app.handle("POST", "/authorize", ME, form(passphrase=secret, **ASK), now)
    assert st == 302 and headers["Location"].startswith(BACK + "?code=") and "state=xyz" in headers["Location"]
    return urllib.parse.parse_qs(urllib.parse.urlsplit(headers["Location"]).query)["code"][0]


def trade(app, code, verifier=VERIFIER, now=1000.0, uri=BACK):
    return app.handle("POST", "/token", CLAUDE, form(grant_type="authorization_code", code=code,
                                                 code_verifier=verifier, redirect_uri=uri), now)


def rpc(app, tok, method, now=1001.0, **params):
    msg = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    st, _, body = app.handle("POST", "/mcp", dict(CLAUDE, Authorization=f"Bearer {tok}"), msg, now)
    return st, json.loads(body)


def test_login_then_read_tools_only():
    with isolated(nightmux):
        seen = []
        app = nightmux.McpHttp("https://box.example.ts.net:10000/",
                               lambda n, a: seen.append(n) or [{"type": "text", "text": "ok"}])
        p = os.path.join(nightmux.STATE_DIR, "mcp_http.json")
        assert stat.S_IMODE(os.stat(p).st_mode) == 0o600
        st, headers, _ = app.handle("POST", "/mcp", CLAUDE, b"{}")
        assert st == 401 and "oauth-protected-resource" in headers["WWW-Authenticate"]
        st, _, body = app.handle("GET", "/.well-known/oauth-authorization-server", CLAUDE, b"")
        assert json.loads(body)["token_endpoint"] == "https://box.example.ts.net:10000/token"
        st, headers, body = app.handle("GET", "/authorize?" + urllib.parse.urlencode(ASK), ME, b"")
        assert st == 200 and b"passphrase" in body and headers["X-Frame-Options"] == "DENY"
        st, _, body = trade(app, login(app))
        assert st == 200
        tok = json.loads(body)["access_token"]
        assert tok not in open(p).read()
        names = [t["name"] for t in rpc(app, tok, "tools/list")[1]["result"]["tools"]]
        assert sorted(names) == ["list_topics", "progress", "read_chat"]
        assert rpc(app, tok, "tools/call", name="list_topics")[1]["result"]["content"][0]["text"] == "ok"
        for name in ("send_prompt", "suggest", "read_terminal"):
            assert rpc(app, tok, "tools/call", name=name)[1]["result"]["isError"]
        assert seen == ["list_topics"]
        # a month later the login is over; deleting the file ends it at once
        assert rpc(app, tok, "ping", now=1000 + nightmux.MCP_TOKEN_TTL + 1)[0] == 401
        os.remove(p)
        assert rpc(app, tok, "ping")[0] == 401


def test_login_cannot_be_bent():
    with isolated(nightmux):
        app = nightmux.McpHttp("https://box.example.ts.net:10000")
        for uri in ("https://evil.example/cb", "http://claude.ai/cb", "https://claude.ai@evil.example/",
                    "https://claude.ai.evil.example/", "javascript:alert(1)"):
            q = urllib.parse.urlencode(dict(ASK, redirect_uri=uri))
            assert app.handle("GET", "/authorize?" + q, ME, b"")[0] == 400, uri
            body = json.dumps({"redirect_uris": [uri]}).encode()
            assert app.handle("POST", "/register", CLAUDE, body)[0] == 400, uri
        assert app.handle("POST", "/register", CLAUDE, json.dumps({"redirect_uris": [BACK]}).encode())[0] == 201
        assert app.handle("POST", "/register", CLAUDE, b"[]")[0] == 400
        # a code works once, with the right verifier and redirect, for five minutes
        assert trade(app, login(app), verifier="w" * 43)[0] == 400
        assert trade(app, login(app), uri="https://claude.ai/other")[0] == 400
        assert trade(app, login(app), now=1000 + nightmux.MCP_CODE_TTL)[0] == 400
        code = login(app)
        assert trade(app, code)[0] == 200 and trade(app, code)[0] == 400
        assert trade(app, "")[0] == 400
        # five wrong passphrases lock the door, even for the right one
        for _ in range(nightmux.MCP_FAILS):
            assert app.handle("POST", "/authorize", ME, form(passphrase="é", **ASK), 2000)[0] == 200
        right = form(passphrase=nightmux._mcp_http_state()["passphrase"], **ASK)
        assert app.handle("POST", "/authorize", ME, right, 2001)[0] == 429
        assert app.handle("POST", "/authorize", ME, right, 2000 + nightmux.MCP_LOCK)[0] == 302


def test_only_claude_and_the_tailnet():
    with isolated(nightmux):
        app = nightmux.McpHttp("https://box.example.ts.net:10000")
        meta = "/.well-known/oauth-authorization-server"
        for src in ("100.64.0.1", "fd7a:115c:a1e0::1", "160.79.111.254", "153.61.208.1"):
            assert app.handle("GET", meta, {"X-Forwarded-For": src}, b"")[0] == 200, src
        for src in (None, "", "8.8.8.8", "127.0.0.1", "160.79.112.1", "8.8.8.8, 160.79.104.1", "junk"):
            headers = {} if src is None else {"X-Forwarded-For": src}
            for path in (meta, "/mcp", "/authorize", "/token", "/register"):
                assert app.handle("POST", path, headers, b"")[0] == 403, (src, path)
        # Claude's cloud cannot try passphrases
        right = form(passphrase=nightmux._mcp_http_state()["passphrase"], **ASK)
        assert app.handle("POST", "/authorize", CLAUDE, right)[0] == 403
        with open(os.path.join(nightmux.STATE_DIR, "api_audit.log")) as f:
            assert "mcp-http@8.8.8.8" in f.read()


def test_served_on_loopback():
    with isolated(nightmux):
        srv = nightmux.mcp_http_server(nightmux.McpHttp("https://box.example.ts.net:10000"), 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            assert srv.server_address[0] == "127.0.0.1"
            try:
                req = urllib.request.Request("http://127.0.0.1:%d/mcp" % srv.server_address[1],
                                             data=b"{}", headers=ME)
                urllib.request.urlopen(req, timeout=10)
                raise AssertionError("no login needed")
            except urllib.error.HTTPError as e:
                assert e.code == 401
        finally:
            srv.shutdown()
            srv.server_close()

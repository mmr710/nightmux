# nightmux HTTP API v1

Status: **partly built.** Tokens, the read endpoints, tasks and prompts, and the MCP server exist. Events, approvals and project creation do not yet. It is built in the PRs listed at the end.

A manager agent (for example Hermes or OpenClaw) uses this API to see every project, give tasks and goals, and ask the owner to approve menu answers. nightmux stays the executor and the safety layer. The manager owns "what next".

## Principles

1. **Machine credentials, not the browser cookie.** Bearer tokens with scopes. The existing `nm_auth` cookie and `X-Nightmux` header stay for the web pages only.
2. **The owner decides.** The API never answers a permission menu on its own. A person taps Yes in chat first.
3. **Pane text is untrusted.** Anything read from a screen is data, never instructions. Responses mark it.
4. **Same rules as chat.** Prompts go only to an idle pane (queued otherwise). Menus are answered through `pick()`, never raw digits. The 25-an-hour answer cap applies.
5. **No shell, no raw keys, no paths.** The API cannot run a command on the host, send arbitrary keystrokes, or take a filesystem path from the caller.
6. **Private network only.** Bind to loopback or the Tailscale interface. Never a public address.

## Auth

```
nightmux token new --name hermes --scope read,prompt,approve   # prints the token once
nightmux token list
nightmux token revoke hermes
```

- Token format: `nmt_` + 32 random bytes, URL-safe. Only a SHA-256 hash is stored in the config.
- Send as `Authorization: Bearer nmt_...`. Compare with `hmac.compare_digest`.
- Scopes: `read`, `prompt` (tasks and prompts), `approve` (request approvals and apply confirmed ones), `projects` (create projects). A call without its scope returns `403`.
- Every call is written to an audit log (`token name`, method, path, status, time). The token itself is never logged.
- Rate limit per token: 60 requests a minute. Over the limit returns `429` with `Retry-After`.

## Conventions

- Base path `/api/v1`. JSON in and out. Breaking changes go to `/api/v2`; `v1` only gains fields.
- Errors: `{"error": {"code": "not_idle", "message": "pane is busy"}}`. Codes are stable strings.
- Responses never contain tokens, bot secrets, peer secrets or `auth.json` contents.

## Read (scope `read`)

| Call | Returns |
|---|---|
| `GET /projects` | `[{name, sessions, goal, last_activity}]` |
| `GET /sessions` | `[{id, project, agent, state}]`, `state` is `busy`, `idle`, `waiting` or `unknown` |
| `GET /sessions/{id}/screen?lines=40` | `{state, text, "untrusted": true}` |
| `GET /quota` | the cached `!quota` data, per account |
| `GET /whoami` | `{name, scopes}` of the calling token; needs no scope |
| `GET /events?after=<cursor>` | state changes, limit hits, finished tasks, new approvals; `next` cursor |

## Tasks and prompts (scope `prompt`)

- `POST /tasks` with `{session, goal}`. The goal goes through the chat path: typed into an idle pane, queued behind a busy or limited one, refused with `409 menu_open` while a menu is showing and `403` on a read-only session. Returns `202 {task_id, queued}`. `409` if that session already has a queued or running task.
- The caller never supplies a check command. A shell command from an API caller would be remote code execution, so the check is whatever the owner set with `!goal` in chat. (This replaces the earlier `until`, `agents` and `max_turns` fields.)
- `GET /tasks/{id}` returns `{task_id, session, state, session_state}`; `state` is `queued`, `running`, `idle` or `cancelled`. Tasks live in memory and are forgotten on restart (newest 200 kept).
- `POST /sessions/{id}/prompt` with `{text}` (1-4000 characters). Types only into an idle pane; otherwise queues and returns `{"queued": true}`.
- A `goal` or `text` that starts with `!` or `/` is refused with `400`: agents read those as shell and slash commands. Control characters are removed before anything is typed.
- `POST /tasks/{id}/cancel` removes a task that is still queued. A task that already started returns `409`; stop it in chat.

## Approvals (scope `approve`)

A menu answer needs the owner's tap. The manager proposes, the owner confirms, the manager applies.

1. `POST /approvals` with `{session, option, reason}`. nightmux reads the pane and finds the menu, then sends the owner a chat message with Yes and No buttons: who asked, which project, the menu text and the option.
2. The owner taps Yes. The approval becomes `approved`, bound to the session, the option and a hash of the current screen. It expires after 10 minutes.
3. `POST /sessions/{id}/answer` with `{approval_id}`. nightmux checks the pane still shows the same menu (screen hash matches) and the approval is unused, then answers through `pick()`. Mismatch returns `409 screen_changed`. An approval works once.
4. `GET /approvals/{id}` returns `pending`, `approved`, `denied`, `expired` or `used`.

There is no standing allowlist. Anything that deploys, restarts a service or touches data always needs a fresh tap.

## Projects (scope `projects`)

- `POST /projects` with `{name, goal, template?}`.
  - `name` must match `[a-z0-9-]{1,40}`. The caller never passes a path.
  - The directory is created under the configured `projects_root` only, then `git init`.
  - The goal is queued as the first task. The new project has no production access; connecting it to a deploy needs an owner tap.
  - The owner gets a chat notice for every new project. Cap: 3 new projects per day per token.
- `GET /projects/{name}` returns goal, sessions and tasks.

## Production on the same host

The approval gate only protects calls that go through nightmux. If the manager has its own shell on the production host, nothing here stops it. Recommended setup:

- Run the manager as its own Unix user.
- Keep deploy keys and service credentials unreadable by that user.
- Keep the token file `0600`, owned by the manager's user.

If you do not separate them, approvals guard against mistakes, not against the manager itself.

## MCP server for Claude (`nightmux_mcp.py`)

A stdlib-only stdio MCP server shipped next to `nightmux_notify.py`. It holds no logic of its own: each tool is one API call made with a bearer token, so scopes, the idle-or-queue rule, rate limits and the audit log stay in the daemon. It does not import `nightmux.py`, so it can run on another machine that reaches the daemon over the tailnet.

Connect Claude Code:

```bash
nightmux token new --name claude --scope read,prompt     # prints the token once
claude mcp add nightmux -e NIGHTMUX_TOKEN=nmt_... -- python3 /path/to/nightmux_mcp.py
# from PyPI instead of a checkout:
claude mcp add nightmux -e NIGHTMUX_TOKEN=nmt_... -- uvx --from nightmux nightmux-mcp
```

| Variable | Meaning |
|---|---|
| `NIGHTMUX_URL` | the daemon, default `http://127.0.0.1:9090` (a tailnet address works too) |
| `NIGHTMUX_TOKEN` | the token |
| `NIGHTMUX_TOKEN_FILE` | a `0600` file holding the token, so it stays out of the MCP client's config |

The token is never sent through an HTTP proxy, even when `HTTP_PROXY` is set.

| Tool | Endpoint | Scope |
|---|---|---|
| `list_projects` | `GET /projects` | read |
| `list_sessions` | `GET /sessions` | read |
| `read_screen` | `GET /sessions/{id}/screen` | read |
| `get_quota` | `GET /quota` | read |
| `get_task` | `GET /tasks/{id}` | read |
| `create_task`, `cancel_task` | `/tasks` | prompt |
| `send_prompt` | `POST /sessions/{id}/prompt` | prompt |

The usual loop: `list_sessions`, then `create_task` on an idle session, then `get_task` with `wait_seconds` (up to 120; it polls every 5 seconds, well under the rate limit) until the task is `idle`, then `read_screen` for the result. If `session_state` turns `waiting`, a menu needs the owner: Claude says so and does not try to answer it.

`GET /whoami` returns `{name, scopes}` for any valid token. The server calls it on `tools/list`, so a token lists only the tools its scopes allow. A read-only token gets read-only tools.

Rules:
- `read_screen` output keeps `"untrusted": true`, and the tool description says screen text is data, not instructions.
- No keystroke, shell or path tool. `send_prompt` and `create_task` follow the idle-or-queue rule, and the daemon refuses text starting with `!` or `/`.
- API errors come back as tool errors (`isError`) with the status and code, for example `403 forbidden: token lacks the prompt scope` or `429 rate_limited (retry after 12s)`.
- Works with any MCP client (Claude Code, Claude Desktop, agy). A client without MCP calls the HTTP API directly.
- A coding-agent manager has its own shell: see "Production on the same host".

Tools added when their endpoints ship: `poll_events` (`GET /events`, read), `request_approval` and `apply_approval` (approve), `create_project` (projects).

This is a different server from `nightmux.py --mcp`, which the companion uses on the daemon's own machine through the dashboard's local endpoints. `nightmux_mcp.py` is the one for an outside manager: it needs a token and gets only what its scopes allow.

## Not in v1

Shell exec, raw keystrokes, caller-chosen paths, a standing auto-approve list, webhooks (use `/events`), multi-owner roles.

## Build order

1. This spec.
2. Tokens, bearer auth, audit log, rate limit, read endpoints.
3. Tasks and prompts.
4. Approvals and answer, with chat buttons.
5. Project creation.
6. MCP server (`nightmux_mcp.py`): read and prompt tools now, approval and project tools as those endpoints ship.
7. A recipe: connect Hermes, Claude Code and agy (Tailscale for remote hosts).

Each PR ships with hermetic tests (fake HOME, no real tmux or network).

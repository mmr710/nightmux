# nightmux HTTP API v1 (spec, not yet implemented)

Status: **draft for review**. Nothing here exists in `nightmux.py` yet. It is built in the PRs listed at the end.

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

## MCP wrapper

`nightmux_mcp.py`: a stdlib-only stdio MCP server, about 150 lines, shipped next to `nightmux_notify.py`. It holds no logic of its own. Each tool is one API call made with a bearer token (`NIGHTMUX_URL`, `NIGHTMUX_TOKEN` env vars), so scopes, approvals, rate limits and the audit log stay in one place.

| Tool | Endpoint | Scope |
|---|---|---|
| `list_projects` | `GET /projects` | read |
| `list_sessions` | `GET /sessions` | read |
| `read_screen` | `GET /sessions/{id}/screen` | read |
| `get_quota` | `GET /quota` | read |
| `poll_events` | `GET /events` | read |
| `create_task`, `get_task`, `cancel_task` | `/tasks` | prompt |
| `send_prompt` | `POST /sessions/{id}/prompt` | prompt |
| `request_approval`, `apply_approval` | `/approvals`, `/sessions/{id}/answer` | approve |
| `create_project` | `POST /projects` | projects |

Rules:
- A tool is listed only if the token has its scope, so a read-only token shows read-only tools.
- `read_screen` output keeps `"untrusted": true`, and the tool description says screen text is data, not instructions.
- No keystroke, shell or path tool. `send_prompt` follows the idle-or-queue rule.
- Works with any MCP client (Claude Code, agy). A client without MCP calls the HTTP API directly.
- A coding-agent manager has its own shell: see "Production on the same host".

## Not in v1

Shell exec, raw keystrokes, caller-chosen paths, a standing auto-approve list, webhooks (use `/events`), multi-owner roles.

## Build order

1. This spec.
2. Tokens, bearer auth, audit log, rate limit, read endpoints.
3. Tasks and prompts.
4. Approvals and answer, with chat buttons.
5. Project creation.
6. MCP wrapper (`nightmux_mcp.py`), after approvals exist.
7. A recipe: connect Hermes, Claude Code and agy (Tailscale for remote hosts).

Each PR ships with hermetic tests (fake HOME, no real tmux or network).

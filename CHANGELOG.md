# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
versions follow [semver](https://semver.org/). The public surface is the command
names and the shape of `~/.nightmux.json` — those are what a major bump protects.

## [Unreleased]

### Added
- `nightmux_mcp.py` (`nightmux-mcp` when installed from PyPI): an MCP server that lets Claude Code or any MCP client run the development flow through the HTTP API: list projects and sessions, read a screen, give a task, wait for it and cancel it, send a follow-up prompt, check quota. It uses an API token, so it lists only the tools the token's scopes allow and every call goes through the daemon's checks, rate limit and audit log. Setup is in [docs/API.md](docs/API.md#mcp-server-for-claude-nightmux_mcppy).
- `GET /api/v1/whoami` returns the calling token's name and scopes.

### Fixed
- Security: text from the HTTP API or the MCP server could reach an agent's shell mode (a leading `!`, or one hidden behind a carriage return). Both now refuse `!` and `/` prompts, and control characters are removed from everything typed into a pane.
- A Telegram rate limit of up to 40 seconds no longer drops a new message.
- An API task no longer reads `idle` in the seconds before its turn appears.
- A prompt line ending in `;` keeps the semicolon.

## [1.6.0] — 2026-11-11

### Added
- `nightmux run "<task>" --until "<check>"`: one task from a terminal with no bot, daemon or config. Starts the first installed agent in tmux, runs your check after every turn and feeds failures back, and hands the work to the next agent on a Claude Code usage limit, an exit, or a turn over an hour. `--agents` and `--max-turns` tune it. Exits 0 passed, 1 max turns, 2 bad arguments or no tmux, 3 no agent left.
- `nightmux wrapped [days] --json [--projects]`: the totals as one JSON object (tokens, prompts, dollars at API list prices, per agent) for scripts and badges. An agent with no list price shows `null` dollars and its tokens count as unpriced. `--projects` adds the top six projects by prompt count and is off by default so project names do not leak into shared output.
- `!kanban` and a `/board` page: every topic (on every server) as a card in columns: needs you, running, queued, waiting for a limit, idle (review), offline. Derived from live state, nothing to maintain.
- `!review` and a `/review/<topic>` page: what the agent changed against main, per file, with the PR's checks.
- `!sandbox on|off` (or `--nm-sandbox` on a new session): the agent runs in a Docker container that sees only its folder and its own login files, with every capability dropped. Build the image with `docker build -t nightmux-agent -f docker/agent.Dockerfile docker`.

### Changed
- `install.sh` installs and upgrades to the newest release tag (`vX.Y.Z`) instead of main, and says so when it falls back to main. `NIGHTMUX_REF` overrides the ref, and an upgrade of a detached checkout moves to the newest tag too.

## [1.5.0] — 2026-10-22

### Added
- A Claude Code plugin: `/plugin marketplace add mmr710/nightmux`, then `/plugin install nightmux@nightmux`. `/nightmux:wrapped` and `/nightmux:handoff` bring the two commands that need no bot into Claude Code, and the handoff has Claude write where it stopped into the brief.
- The nightly drift guard starts the newest Claude Code, Codex, Gemini CLI, Qwen Code, OpenCode and Aider in tmux and checks how nightmux reads each one's first screen (`tests/live_agents.py`). The run's summary lists each version and reading, and the screens are kept as an artifact, ready to become pane fixtures.
- `nightmux up`: the first run with no Telegram bot. Checks for tmux, will not start a second copy when the dashboard port is already in use, starts the dashboard on this machine and says what a phone needs to reach it (`tailscale serve --bg <port>`, then **+ Pair phone**). Nothing is opened to the LAN or the internet.
- `nightmux handoff [agent [instruction...]]`: the plain-CLI side of `!teleport`. Reads the newest Claude Code or Codex conversation that ran in the current repo, writes its last instruction, recent actions, `git status`, diffstat and recent commits to `.nightmux/HANDOFF.md`, and starts the agent you name on it (Claude Code, Codex, OpenCode, agy, Gemini, Qwen Code; any other gets the prompt to paste). No bot, token, config or daemon.
- `nightmux wrapped [days]`: the Wrapped cards from your own agent logs alone — no bot, token, config or daemon. Prints what the tokens would cost at API list prices, tokens by agent and when you work, then writes a private card and a share card (projects as counts) to the current folder, as PNGs when Chromium is installed. Nothing is uploaded.
- A dollar estimate, "at API list prices", in `!wrapped` and `nightmux wrapped`, from a built-in price table (Claude, GPT/Codex, Gemini; dated in the output). A model with no price is named and left out, never counted as free. `"prices": {"model": [input, output, cache read, cache write]}` in `~/.nightmux.json` adds or overrides a model.
- Doctor checks (`!doctor`, `--doctor`, the setup panel): "office link opens" asks `office_url` itself and reports a 404, a 5xx or a refused connection with the fix; "service runs the code on disk" says when the service started before nightmux's own files last changed.
- The daemon tells the center topic once when its own files changed on disk after it started (a `git checkout` or `pip install -U` that nobody restarted) and gives the restart command; `/office` shows the same warning. A deploy directory had been checked out six times over a week while the service kept running the first copy.
- `android/keystore.sh`: makes the release key once and prints the two `gh secret set` commands. Without them every CI APK is signed with a throwaway key, and Android refuses to update an installed app over a differently signed one.
- `!budget $20 [day|week|month]`: a budget in dollars at API list prices, next to the token one. Each usage record is priced at its own model's rate; a model nightmux has no price for counts at the dearest rates it knows, never as free.
- `!stopall`: one command stops every agent of every topic. A working turn is interrupted, and nothing starts again until `!stopall off`: prompts, shifts and schedules queue, and goal loops, failover, auto-yes and autocompact wait. A usage window that resets does not lift it, and a restart keeps it.

### Changed
- README: an agent table lists the dialogs, usage windows and token counts nightmux reads for each agent, and which agents CI starts every night.
- A new README and website: the benefits first, a 48-second video (on the website) with a 12-second cut at the top of the README, a new social card, and absolute links so the PyPI page shows its images. The PyPI summary, keywords and classifiers say what nightmux is now, not only the Telegram bridge it started as.
- The `!teleport` / `!failover` packet lists the five latest commits, caps `git status` and the diffstat at 40 lines, leaves out git's own error text when the folder is not a repository, and reads only the tail of the transcript instead of the whole file (a long Claude Code session runs to hundreds of MB).
- The Wrapped card's "agent sessions" cell is now "active days": agy counts every conversation record as a session, which made the number meaningless. A cell that would read `0%` or `$0.00` is left off.
- `!office` asks the `office_url` before it sends the button. A link that answers 404 or 5xx, or refuses the connection (another service owns that address), gets the cause and a tailnet-only fix (`tailscale serve --bg --https=<port> <port>`, then `office_url` with that port) instead of a button that opens a blank page.
- Peers are asked together, for the office, `/api/topics`, `/api/metrics`, `/api/servers` and fleet analysis, and a route a peer just failed on is not waited on again for 15 seconds (one background probe checks whether it answers again, and its failure is logged once). That is kept per route, so a peer too old for one route still shows everywhere else, and a failure no poll has looked at for a minute is asked again, so a report run now and then does not leave out a peer that is back. One unreachable peer used to add its whole 3-second timeout to every poll, and the Android service polls every 15 seconds.
- `agy -p /usage` and the opencode token scan no longer run on the request thread. They refresh in the background (agy at most every 5 minutes, failures included; opencode every 10) and the office shows the last reading. A slow or missing `agy` used to hold the daemon's lock for seconds on every poll.
- Responses over 1 KB are gzipped when the client accepts it: the office poll goes from about 33 KB to 11 KB.
- The office page keeps one request in flight, pauses while the tab is hidden, gives up after 8 seconds and says "can't reach nightmux, retrying…" after two failures. It used to swallow every error, which looked like a quiet night.
- Android: the alert service backs off from 15 seconds to 2 minutes while the daemon does not answer; the notification, the widget and the app say "answers 404, pair again" or "wants a login" when the address responds but is not the dashboard, not "can't reach", and any other HTTP error shows its status.
- The installer no longer asks for a GitHub star. nightmux asks once, in the message for the first session it resumes after a usage limit on that machine.
- `ROADMAP.md` is rewritten in plain words: what shipped, what comes next, and where help is welcome.
- The high-context tip for Claude names `!autocompact 150k`, which makes Claude compact itself mid-turn near 120k tokens instead of 170k.

### Fixed
- A spent `!budget` said "!budget off or a bigger !budget to lift it", but a bigger budget did not lift the hold, and `!budget off` lifted it only for the topic's main agent: its other agents stayed held until the period ended. Both lift every agent of the topic now, and a new amount that is already spent holds again at once.
- Aider's questions ("Add file to the chat? (Y)es/(N)o [Yes]:") read as unknown: no buttons, and prompts waited behind them. They read as waiting now, and `!y`, `!n` and auto-yes type the letter and the Enter Aider waits for. An answered one stays on screen and no longer counts.
- Gemini CLI's folder trust dialog read as unknown: nothing reached the phone, and prompts waited behind it with only `!raw` to get past. A boxed row marked ● now counts as an option, so the dialog is waiting, with its three options as buttons. Auto-yes does not trust a folder by itself.
- "Recent Agent Reasoning" in the `!teleport` packet also picked up text blocks from the person's own messages (hook output, pasted prompts). It reads the agent's messages only.
- Claude Code token counts read each streamed response from its first log line, whose `output_tokens` is not final: output ran about 9% low over a month of real logs. The last line of each request is used now, so `!stats`, `!wrapped` and `!coach` show more output tokens than before.
- Dashboard-only first run: the browser that opened at start-up redeemed the pairing code the terminal QR carries, so the QR was dead by the time anyone scanned it. The browser now opens the dashboard without a code.
- Dashboard-only first run: with the dashboard on 127.0.0.1 and no `tailscale serve` mapping, the terminal printed a QR for the machine's LAN address, which refuses connections. It now says how to reach the dashboard from a phone instead, and still prints the QR when there is a route to it.
- A watcher that raised on every tick wrote the same line about 170 times in six minutes and told nobody. It logs when the reason changes (and every 150 ticks), and the session's topic is told once after a minute of it.
- The office's usage block swallowed every error with a bare `except:`; failures of the opencode scan now reach the log.
- OpenCode prompts were never counted by the prompt lessons and `!coach`: the reader used `sqlite3` without importing it, and the error was swallowed.
- A peer that answers 200 with something other than JSON (another app on that address) showed as a 500 for the whole office; it now shows as a peer that is down, and its log line says what answered. A peer cut off mid-answer counts as down too, instead of failing the request.
- After a Discord gateway reconnect, the old connection's heartbeat thread read the new connection's state.
- Auto-yes typed digits into a Claude prompt, up to 25 an hour, and they arrived in front of your next message. A topic that opted in for agy counted its Claude session as agy because Claude is the default agent, and a reply ending in a numbered list ("2. Run the release command") read as an open menu. The topic's one agent is now assumed only for a session nightmux knows nothing about, and a menu with the agent's input box drawn under it is part of the transcript, not a question.
- `!y`, `!n`, auto-yes and the approval buttons counted every numbered line near the bottom of the screen as an option, so a numbered list in the reply above a dialog, or in the command it asks about, could be picked instead of the dialog's own "1. Yes". A dialog's options are now the last run numbered from 1.
- The Stop and Notification hooks asked tmux for the current session without naming their pane, and outside tmux that is whichever session was used last: a Claude Code run in another terminal posted its reply, or its permission prompt with that session's buttons, in another session's topic. The hooks now look up their own pane and do nothing outside tmux.

## [1.4.0] — 2026-10-22

### Added
- Unified `AGENT_ADAPTERS` registry: launch commands, screen detectors, multi-schema transcript/usage readers, and limit readers for claude, agy, codex, opencode, gemini, and other agent CLIs.
- Dual-schema OpenCode reader: parses both `session_message`/`session_v2` and legacy `message`/`session` schemas directly.
- Antigravity transcript reader: extracts token usage (input, cache read, output, thinking) and clean user requests from `brain/<id>/.system_generated/logs/transcript.jsonl`.
- Doctor reader drift diagnostic (`!doctor`, `--doctor`, `/api/setup`): flags agents with active sessions/prompts/steps when reader yields 0 parsed tokens or when a screen classifies as unknown for >5m, reporting the CLI version seen.
- Scheduled CI drift guard workflow (`.github/workflows/drift-guard.yml`): daily cron job installing headless agent CLIs, testing pane classifiers and reader fixtures, and publishing version summary.
- `!wrapped` shows tokens by agent: a bar split by each agent's share, with a legend. Agents that keep no token counts (agy) show their step counts instead of a misleading 0%. The private card's caption lists the split too.
- Dashboard redesign: a sticky header with live counts (working / asking / idle / queued / at a limit), topics first, cards edged in their status colour, a pulsing dot on busy and asking agents, and limits and servers below.
- Office motion: drawing runs at ~30 fps between story frames, so walks move a pixel at a time. Walks ease in and out at each agent's own pace after a beat to stand up, with a four-beat stride, arm swing, facing direction and a shadow. Seated agents blink and glance at the keyboard. Dust drifts in the lamp light.
- Savings now include model choice: while `!ladder` runs a Claude turn on haiku or sonnet, the turn's cost below Opus is recorded (`MODEL_COST`) and shown in `!saved` and on the `!wrapped` cards.
- `!wrapped` now sends two cards: one with project names for you, and a shareable one that shows projects as counts only. The tweet button is on the shareable one. It also shows tokens used, plus the share saved as a percentage for the card's own window, from a new daily savings ledger.

- Discord and Slack (experimental): a Discord forum post or a Slack channel is a topic, beside Telegram or instead of it. Messages, buttons (as Discord components / Slack Block Kit), edits, reactions and file uploads go through the same code; incoming messages and taps arrive over the Discord gateway and Slack Socket Mode with a small stdlib websocket client — no public URL. Setup in the guide.
- Team roles and an audit log: `!team <user id> watch|prompt|admin` — watch reads only, prompt talks to agents and answers menus but runs no admin commands, admin is everything (and the default). With a role set, every message and tap goes to `~/.nightmux-state/audit.log`, redacted; `!audit [n]` reads it. See SECURITY.md.
- Office skins and avatars: 🎨 in the office cycles night, sunset, matrix, gameboy, vapor and mono (remembered per browser, or `?skin=`), and `!look <agent> shirt #hex hair #hex skin #hex hat cap|hood|headset|beanie|none` dresses an agent's avatar for everyone; `!look <agent> reset` undoes it.
- Night replay: the office records a frame whenever a desk changes state (states only, no screen text, the last 24 hours in `~/.nightmux-state/replay.jsonl`), and **⏪ last night** (`/office?replay`) scrubs or plays through it with the room's clock and sky following along. It opens at 22:00 last night.
- `/nightmux <what to do>` in a GitHub comment: with `!issues auto` on, a comment on an issue starts it like a tapped issue (with your ask appended), and on a PR the agent works on and pushes to that PR's branch. Only the repo's owner, members and collaborators are listened to; nightmux reacts 👀 when it takes one. Only comments made after `!issues auto` count.
- `!relay <planner>[,<reviewer>] <task>`: one agent writes the plan, this topic's agent builds it step by step, and an optional third reviews every change. `!plan`, `!shift` and `!pair` pointed at one task — the planner is started on the bench if it is not running.
- `!arena`: every `!race` you judged, added up — wins, win rate, checks passed and average time per agent, and which agent wins which kind of task (tests, bug fix, refactor, UI, docs, feature). Kept with the other counters; the last 500 races.
- `!briefing voice`: the morning briefing also arrives as a voice note. Uses whatever speaks on the machine — a `"tts"` command from the config (text on stdin, writes `{out}`; e.g. piper), macOS `say`, espeak-ng, or ffmpeg's built-in flite — and ffmpeg for Opus.
- `!events <url>`: a JSON POST on `needs_input`, `done`, `limit`, `resumed` and `budget` — for Home Assistant, smart lights, or anything with a webhook. First line only, redacted; fire-and-forget on its own thread. `!events test` / `off`. Guide has a Home Assistant automation.
- `nightmux --mcp`: nightmux as a stdio MCP server. Any MCP client can `list_topics`, `read_terminal`, `read_chat` and `send_prompt` (queued like a prompt from your phone); `!` commands are not exposed. A thin client over the running daemon's local API. See the guide.
- `!budget <50M> [day|week|month]`: a token allowance per project, in the same base-equivalent tokens as `!cost`. A warning at 80%; at 100% the turn in flight finishes and new prompts queue (on every agent of the topic) until the period rolls over in your `tz_offset`. `!budget` shows where you are, `!budget off` lifts it. Claude Code sessions only — the tokens come from their transcripts.
- A full terminal page, `/term/<topic>`: up to 5,000 lines of the session's scrollback, refreshed live, with find-in-page and a switch between the topic's agents. Read-only and redacted like the office. Opened from ⌨️ on the dashboard or *full terminal ↗* in the office; remote topics are fetched from their peer.
- `!upgrade` updates nightmux itself on this machine and every peer, then restarts in place — agents keep running. A git checkout fast-forwards (a detached deploy moves to origin's default branch) and refuses over local edits; pip/pipx installs upgrade the package; new code that does not compile is rolled back. `!upgrade here` skips the peers.
- The office: the window follows your clock (night, dawn, day, dusk; `?hour=` previews), agents on a break together chat, hand-offs get a "yours" / "got it", optional sounds (🔈) for done, asking and limit, and tapping an agent shows its last 24 terminal lines.
- Android app: several servers (⚙ to switch, add, forget), pinch-zoom, and store listing metadata in `fastlane/metadata/android/` for F-Droid and Play.

- An Android app (`android/`, `nightmux.apk` on every release): office, chat and dashboard in one app, opt-in alerts when an agent finishes, needs you or hits its limit, answering a menu from the notification, a home-screen widget, and an ambient mode that keeps the office on screen. `/app` on the dashboard pairs it with a QR code.

### Changed

- README cut to the essentials (quickstart, comparison, feature grid, install); the long form moved to [docs/GUIDE.md](docs/GUIDE.md). [docs/COMMANDS.md](docs/COMMANDS.md) is generated from `!help` by `nightmux --commands`, and selfcheck fails when it goes stale. Added ROADMAP, CODE_OF_CONDUCT and a PR template.
- `!wrapped` card is taller and says more: tokens saved by compactions, how many projects you worked in and the top six with bars, a 24-hour chart of when you prompt (in your `tz_offset`), peak hour, share after midnight, longest daily streak, busiest day, cache hit, tokens per prompt and top model. The chat analysis now records each prompt's project folder and hour — never its text.
- `!help` is now an index of eight sections (sessions, talking, overnight, several agents, tokens, git, watching, setup) with a button for each; `!help <section>` opens one, `!help <word>` finds every command that mentions it, `!help all` is the full list.
- README and SECURITY.md say what the QR shortcut in `--setup` trusts (the maintainer's onboarding relay; paste a BotFather token to keep the token on your machine), list the alternatives (Happy, HAPI, ccbot, ccgram, claude-squad, Anthropic's Remote Control) in place of a comparison table, and drop claims nobody could check. The `--setup` prompt mentions the relay too.

### Fixed

- `!agy <name> [dir]` where `<name>` is this topic's own session now says to send bare `!agy` (which adds agy beside it in the same folder) instead of pointing at `!bind`.

- The `/public` office never fetched anything since `!public` landed: a line inserted above the poll turned it into an `else`. Both offices poll again, and selfcheck pins it.
- `POST /topic/<id>` now needs the `X-Nightmux` header like `/api/topic`. A plain-text POST needs no CORS preflight, so before this any web page opened on a device in your tailnet could type into your agents.
- `GET /pair` crashed with `UnboundLocalError` (a local named `html` shadowed the module).
- An unknown command-line option no longer starts the daemon on your real config: it prints the usage and exits 2. `nightmux --help` (or `-h`) prints it on request.

### Security

- Over loopback the dashboard answers only to this machine's own names (addresses, one-word names, `.local`, `.lan`, `.internal`, `.ts.net`), which stops DNS rebinding. A name of your own on a public domain goes in `"allowed_hosts"`. SECURITY.md has a new section on the dashboard's trust model.
- `/pair` hands out a pairing code only to this machine or a device that is already paired, and a request a proxy says came from a public address (`tailscale funnel`, a tunnel) counts as remote. `/api/pair/code` and `/api/pair/revoke` need the `X-Nightmux` header like the other writes.
- The option and ⏎ buttons under an approval prompt are pinned to a fingerprint of the prompt they were posted for. A tap on an older message, after the agent has moved on to another prompt, presses nothing and re-posts the one that is waiting. Typed `!1`/`!y`, the `!ctl` pad and the dashboard's buttons are not pinned and still answer whatever is on screen.

## [1.3.0] — 2026-10-08

### Added

- `!qa HH:MM [url]|now|off` (nightly browser QA pass that files issues), `!leaderboard [post]` (opt-in counts on a public board), a GitHub Pages site (landing, live office demo, leaderboard), a Docker image on ghcr.io, a cloud-init for fresh VPSes, an installer that works with `curl | sh`, and a new README top.

- `!saved` counts what nightmux did for you (context not re-read, night turns, limit resumes, green checks); `!wrapped [days]` draws a shareable card with a tweet button; the night reel is signed and gets one too; `!public on|expose|off` serves a read-only office (states only) at /public/<token>.

- `!race [claude,codex] <task>`: several agents do the same task, each in its own git worktree; one card compares changes and `!goal` results, a 🏆 tap stages the winner. Voice notes are transcribed with your own `transcribe_cmd` (e.g. whisper.cpp) and shown back as 🎙.

- Built-in agents: `!cursor` (Cursor CLI), `!amp`, `!goose`, `!qwen` (Qwen Code) — start, resume, `!update` and their own look in the office.

- Dashboard-only mode: with no bot token nightmux runs on the dashboard and its chat view alone — `--setup` offers it at the token prompt, + project numbers topics locally, `--doctor` accepts it.

- `nightmux --demo [port]`: serves the office with a made-up night across three projects — working, asking, hitting limits — no Telegram bot, config or API keys needed.

- The office has a lounge: idle agents walk to the coffee machine, TV or toilet and back; an agent on a usage limit goes to bed until the window resets. Demo GIF re-recorded.

- Token savings and a prompt coach: auto-compact on by default (200k), `!fresh` (memory → /clear → re-read after a green `!goal`), `!lint` (holds vague prompts; ✨ improve rewrites them from your first-try prompts), correction detection feeding `!route stats` and learned routing, `!coach`, and `!ladder` (haiku/sonnet/opus by task class, stepping up when the agent struggles).
- `!briefing HH:MM|now|off`: one message each morning — done overnight, waiting for you (questions, open PRs with GitHub's merge verdict, production errors), usage windows with their forecast, and what is queued, held or stopped — with night reel and stats buttons.

- Dashboard: **💬** on each topic opens it as a live chat — messages both ways, working menu buttons, a composer, a working indicator, in-page notifications — at `/chat?t=<topic>`, peers included; the dashboard is installable as an app (manifest, service worker, icon).

- `!deps`: known vulnerabilities (npm audit, pip-audit, govulncheck) worst first and packages a major version behind, with an **upgrade with agent** button; `!deps nightly HH:MM` checks every night and reports only findings.

- Limit forecast: usage windows are sampled every minute; when one will fill before it resets (within 90 min) at the last hour's pace, topics working on that agent get one ⏳ warning with a switch button; `!forecast`, and the dashboard limit cards show the projected time.

- Project memory: `.nightmux/memory.md` per project (what it is, how to run/test, decisions, gotchas, in progress), rewritten by the live agent after 6 turns and 15 quiet minutes and read first by every session nightmux starts or switches to; `!memory [update|on|off]`.

- Office: a server strip with status dots, ⚙ dashboard / + project / + server links (deep-linking to the form and the add-server steps), and a banner when a server is not answering. Topics on a peer that is down no longer vanish from the office and dashboard: they show, marked, with where to fix it.

- Dashboard: **+ add server** gives the steps and a one-use, 30-minute `nightmux.py --join <code>` command; the new machine fetches the bot settings and a peer secret over the tailnet, configures itself as a peer and installs the service, and appears in the new **servers** section (status, agents, topics, remove). A **setup** panel lists what is missing on this machine with the fix — the same checks as `--doctor`, which gained bot topic rights, agents, projects folder, tailnet dashboard, gh and Chromium.

- Deploy previews: `!watch` posts the preview URL a host attaches to the PR's commit (GitHub deployment, deploy-preview status, or a bot comment) with open/screenshot buttons; bot comments are no longer fed to the agent as reviews. `!errors`: a per-topic webhook for Sentry (or any JSON) — new errors become 🛠 fix buttons or, on `auto`, prompts; `!errors expose` publishes only /hook on :8443 via Tailscale Funnel.

- `!desktop`: a virtual screen (Xvfb + openbox) with a password-protected noVNC link over the tailnet; `!tools add desktop` gives the agent nightmux's own computer-use MCP server (screenshot, click, type, key, scroll, open); `!desktop open|shot|off`.

- Android: `!apk` builds the project's debug APK (Gradle wrapper at the root or under `android/`, or Flutter) and sends it to the topic; `!apk install` puts it on your phone over wireless debugging (`!android pair|connect <ip:port>`); `!shot android` sends the phone's screen, and a photo after it is a bug report with the activity on screen and recent logcat errors. A failed build offers "send to agent".

- `!issues` / `!issue <n>`: open issues as buttons; the agent gets the issue, a branch and the PR recipe, nightmux finds the branch's PR and watches it (CI failures, reviews, merge button). `!issues auto [label]` takes labelled issues one at a time while the topic is quiet.

- `!tools add browser [all]`: registers Playwright's MCP server with the topic's agent(s) via each CLI's own `mcp add` (Claude Code at local scope), tells the agent to verify UI changes with it, and offers a restart to load it; `!tools rm browser`, `!tools restart`.

- Dashboard: **+ new project** creates the Telegram topic, folder and session (optionally with an idea brief and check loop, on a peer if chosen); topic cards gain agent chips (tap to make live), **+ agent** and **close** (stops agents, unbinds, closes the Telegram topic, keeps files).

- `!route auto|off`: a prompt that starts a new task is classed light/normal/heavy and the topic switches to the best live bench agent for that class; mid-task prompts never move; `!goal` green/stuck results adjust per-class scores.

- Point and fix: a photo sent within two hours of `!preview`/`!shot` reaches the agent with the page URL, that page's console errors and its rendered DOM (as a file), and an instruction to fix what is marked and recheck.

- `!reel [hours]` / `!reel daily HH:MM`: the office's desks are recorded once a minute; the busiest room is replayed as a GIF (the office page draws each moment in headless Chromium, a stdlib PNG/GIF encoder stitches them) with captions and per-project commit stats.

- `!pair <agent> [rounds]`: after every turn that changed the tree, a second agent on the bench reviews `git diff <since>` in the same folder; real findings go back to the coder (2 rounds by default, then to you), LGTM is a quiet 👍.

- Loop guard: two independent signs of an agent circling (same error 3×, one file churned while the diff stays flat, repeated apologies, `!goal` failing the same way) ping the topic with step back / hand to another agent / pause buttons; `!loopguard auto|ping|off`.

- `!idea [@agent] <what to build>` in a fresh topic: a new folder under
  `projects_root` (never reusing one), `git init`, the agent started with a
  spec → MVP → `./check.sh` prompt queued, and `!goal sh ./check.sh` on.

- `!p`: saved prompts as tap-to-send buttons — built-ins `review`,
  `fix-tests`, `spec`, `explain`, `tidy`, `ship`; `!p save <name> <text>`
  with `{{args}}` for what follows the name; config overrides and hides
  built-ins.

- `!watch pr [n]`: polls the topic's pull request; a failed check's log and
  new review comments (inline too) are queued to the agent once each, the gh
  account's own comments skipped; green pings once per commit with a merge
  button (`!watch merge`); a merged or closed PR ends the watch.

- `!preview`: finds what the session's own processes serve over HTTP (by
  process tree, agents' own sockets excluded) and sends tap-to-open links on
  the tailnet — `tailscale serve` for loopback-only dev servers, never public.
  `!shot [:port][/path|url]` sends a phone-size screenshot (headless Chromium).

- `!goal [rounds] <check>`: after every finished turn the check (tests, build,
  lint) runs in the project dir; a failure's tail goes back to the agent as
  its next prompt until it passes. Reports green once; stops and pings on the
  same failure three times or when out of rounds; your next message resumes.

- Two (or more) servers behind one bot: the primary forwards a topic's
  updates to the peer that runs it (`!server <peer>` / `!server local`), the
  peer (`"poll_telegram": false`) replies to Telegram directly. Peers talk on a
  secret-gated `/peer/` listener; the dashboard and office aggregate every
  machine's topics, metrics and limits.

- Dashboard (`/` on the webhook port): server metrics (CPU, memory, disk,
  load, uptime, tmux sessions) and limits per agent — sessions live/busy/held
  plus the usage windows Claude Code and Codex report themselves.
- Chat analysis — `!stats [days]` (also `/tmstats`) and the dashboard's
  *analyze* button read Claude Code, Codex, opencode and agy transcripts on
  this machine and report prompts, model calls, tokens, cache hit rate,
  context size, nudge prompts and model mix, with concrete tips on what to
  change. Counts only; no prompt text leaves the function.

### Fixed

- A hand-broken `~/.nightmux.json` now stops the daemon with one line naming the line/column and the usual cause, instead of a traceback; `--join` keeps an unreadable config as `.broken` rather than replacing it silently. `install.sh` clones/updates `~/nightmux` from GitHub instead of installing the (lagging) PyPI release.

- `!apk`: a build that runs past `apk_timeout` (default 60 min, was a fixed 30) now stops entirely — the Gradle client no longer keeps running after the wrapper shell is killed.

- The daemon now adds your login shell's PATH (and common per-user bin dirs) at startup: under systemd/launchd, per-user installs like ~/.local/bin/agy and ~/.opencode/bin/opencode were "not installed" to the dashboard, failover buttons and `!update`, though tmux sessions ran them.

- selfcheck no longer fails when `tmux -V` gets no answer on a loaded CI runner; it skips that one check.

- Projects splitting across two folders: `!<agent> name` with no dir now
  starts in `projects_root/name` (default `~/projects/name`) instead of bare
  `$HOME`, and the topic's recorded dir is only filled when missing — an
  agent `cd`-ing elsewhere no longer drags the topic (and the next agent
  switched in) with it.
- A session whose folder was deleted and recreated under it is reported once
  in its topic instead of silently writing into the unlinked copy.
- Peers: the "don't poll Telegram" switch is `"poll_telegram": false`;
  `"poll"` is already the watcher's tick interval.

- `--setup` on a fresh machine crashed with `FileNotFoundError:
  ~/.claude/nightmux-statusline.sh` — the status-line script was written
  before `~/.claude` was created.
- A topic's bench could file one agent's session under another (Claude's
  session listed as agy), so `!agy` switched into Claude. The agent running
  in the pane now decides; config-defined agent keys are left alone.
- Dashboard: the send box no longer clears and the page no longer jumps on
  every 4-second refresh — cards are updated in place instead of rebuilt.

- The office, redrawn: a night city through the window (moon, shooting
  stars, lit windows) that turns to dawn, a lamp over the live agent, monitor
  glow on faces, a look per agent (claude's hood, codex's cap, agy's headset,
  opencode's beanie), real screen content per state, and a 3×5 bitmap font
  for the clock and name labels. A finished turn sparkles and a hand-off flies
  a folder between desks — live, from state changes. `/office?demo` plays a
  scripted night shift deterministically; `docs/office-demo.gif` is made
  from it.

- The office: `/office` on the webhook port is a pixel-art page with a room
  per topic and a desk per agent on its bench. Every animation is a real state:
  typing (busy, with what it is doing), hand up (asking — the menu's real
  options as buttons), asleep with a countdown (usage limit, with hand-off
  buttons), puzzled (unread screen), empty chair (gone), sticky notes (queued).
  Tap an agent for its screen, answers, a prompt box, esc/failover/restore.
  Screen text is redacted before it leaves; it reads the watcher's own capture,
  no tmux call per viewer. `!office` posts the link; `office_url` is where your
  phone reaches it (`tailscale serve --bg <port>` keeps it on your tailnet).
- `!failover <agent>`: a topic held on a usage limit hands its work to another
  installed agent now instead of waiting hours for the reset. The limit message
  carries one-tap buttons for it. The next agent gets the working tree and the
  instruction that was cut off, not a summary — the limited agent can't write
  one. `"failover": "codex"` in the config does it unasked, once per hold.
- Secrets pasted into the chat (Telegram bot tokens, Anthropic/OpenAI/GitHub/
  AWS/Google/Slack keys, private keys) are never typed into the agent, queued
  or logged, and are deleted from the chat when the bot has the rights. The
  message log line is redacted. `!raw` is the deliberate override.
- `!update [agent]` runs each installed agent's own updater (`claude update`,
  `codex update`, `agy update`, `opencode upgrade`, npm for gemini, pip for
  aider) and reports versions before and after. `"auto_update": true` (daily)
  or an interval like `"12h"` does it on a schedule in the background and posts
  only what changed or failed. Off by default — it runs installers unattended.
  `update_cmds` overrides or adds an agent's updater; `""` disables one.

- `!plan <big task>` asks the topic's agent to break it into steps, then runs
  them one at a time on idle — the same queue `!shift` drains, just filled by
  the agent instead of typed in by hand. `!shift` still reports progress or
  stops it early; `!plan cancel` drops a request still waiting on an answer.
- A page at the webhook port's `/` (enabled the same way, `"webhook_port"` in
  the config): every bound topic at a glance, polling `/api/topics`, with a
  box to send a prompt through the same POST route the webhook API already
  had. No new port, no new dependency, no new way to reach a session.
- Plugins: any executable file dropped in `~/.nightmux-plugins/` becomes a
  command — its filename is the trigger, stdout is the reply, same shape as
  `!git`/`!grep`. Never reaches a session's keyboard, so it runs in a
  read-only topic same as any other read command. `!plugins` lists what's
  there.

### Fixed

- A usage window that reset while the pane read as `unknown` cleared its hold
  silently and never sent the queue — the drain only types into a pane it reads
  as idle. The topic is now told what's queued and why, with `!pane`/`!raw`.
- tmux's own `[tmux timed out after 10s]` was classified as pane content, so
  under load every session read `unknown` and held prompts. A timed-out capture
  is now no reading; the last mode stands.
- Claude Code's select menu (`Enter to select · ↑/↓ to navigate`) now reads
  as `waiting` instead of `unknown`.
- Held work for sessions no topic watches was "restored" on every restart and
  could never be released. It is dropped at startup, and logged.
- Sessions already gone when the daemon started were each announced as
  "💀 gone" in the same second — a 429 from Telegram on every restart. Only a
  death this run actually saw is announced now.
- `pane_state()` read anything that didn't match a known busy pattern as idle —
  including a screen it had never seen before, which is exactly the case a
  misread dialog comes from. It now checks for a recognised idle shape too
  (a bare prompt, a shell prompt, opencode's bottom bar) and returns `unknown`
  for neither, instead of guessing. `send_prompt()` holds a prompt on `unknown`
  the same as on `busy` rather than typing into a screen nobody has confirmed
  is safe; `!raw` still overrides. Unrecognised screens are logged to stderr
  as they happen, so a new dialog shape shows up as a log line before it shows
  up as a bug report.
- A session whose agent exited into a bare shell, and a session about to be
  killed by `!restore`, now carry the pane's last lines in the message —
  the crash context used to disappear at exactly the moment someone would
  want to read it.
- The "no context figure" warning fired for every agent, including ones that
  never had a context figure to begin with — only Claude Code's status line
  reports one. It's gated to Claude Code sessions now, and the "already
  warned" flag survives a daemon restart instead of re-nagging once per boot.

- `pane()` asked tmux for the entire scrollback (`-S -`) on every watch tick.
  It now asks for the last 2000 lines — tmux's own default `history-limit`, so
  on a default server the content is identical and the capture measures ~19%
  faster across nine sessions, while a server configured to keep more history no
  longer makes every tick proportionally slower.
- The watcher polled every bound session serially — one tmux round-trip at a
  time — so a single slow or hung session stalled every other session's state
  update behind it for the rest of that tick, up to that call's own 10s
  timeout. Each session's slice of a tick (`watch_one`) now runs in a small
  thread pool, `min(len(bound), 8)` workers (capped so a large bench doesn't
  open dozens of tmux client processes against the one tmux server at once),
  so N sessions' tmux round-trips overlap instead of queueing. Measured on this
  box, a healthy 14-session tick went from ~0.25s to ~0.15–0.20s; the point of
  it is the tail, not the average — one laggy session no longer costs every
  other session up to 10s of silence. Two writes in the per-session chain were
  not session-scoped and needed a lock now that sessions run concurrently: the
  account-wide usage-limit warning dedup (`_warned`, one 5-hour/weekly window
  shared by every session on the account) and the chat-wide progress-message
  throttle (`_prog_at`). Everything else in the chain already lived in that
  session's own `state[sess]` dict and needed nothing.

- A menu digit or `!y`/`!n` sent to a pane that was not asking anything was
  typed into the agent as text. Claude Code queues that as a message, so five
  taps of `!3` at a working agent left `33333` sitting in its prompt box waiting
  to be sent, and the topic was told nothing. Answer keys now require a waiting
  pane; `!esc`, `!int`, the arrows and tab are meant for a working pane and are
  unaffected.

- The watcher only read the session a topic was bound to, so a benched agent
  could be written to and never read. `@agy <prompt>` sent a prompt whose answer
  nobody would ever see, and `!consult` sat out its full timeout on an agent that
  had answered on screen minutes earlier. It now walks every session on a topic's
  bench.

- Claude Code's trust prompt stopped being recognised, and the session that
  showed it was killed by the next thing sent to it. The dialog changed from a
  boxed numbered list to a bare pointed one (`❯ No, exit` / `Yes, I trust this
  folder` / `Enter to confirm`), which matched none of the waiting patterns — so
  the pane read idle, the prompt was typed into it, and Enter took the
  highlighted option, which is "No, exit". `CHOICE` matches a pointed option
  that is neither numbered nor boxed, counted only alongside one of `ARROWED`'s
  footers, and `ARROWED` now accepts "enter to confirm" as well as "enter
  confirm". Both dialog shapes are in the pane corpus.
- `!consult` waited the full timeout on a participant whose session had died,
  and hung outright when only one agent answered round one.


### Added

- `!autoyes <agent|off>` — answer one agent's own permission menus for it, per
  topic, never global and never on by default. A permission dialog is the last
  gate before an agent acts on the machine, so it presses only an option it can
  positively identify as the affirmative one (a menu with no recognisable yes is
  left for a human), announces every answer, and stops after 25 in an hour so a
  dialog loop cannot run all night.

- `@claude <text>` / `@agy <text>` — send one prompt to one agent on the topic's
  bench without switching the topic to it. Switching is the wrong verb when a
  project keeps two agents side by side and you want to put one question to one
  of them.
- `!use [agent]` — run the prompt a consultation settled on, in the agent the
  topic is on. The report carries it as a button: a prompt you have to retype on
  a phone is a prompt that does not get run.
- `!consult <question>` — ask every agent on the bench separately, then have each
  read the other's answer and return one self-contained prompt. Round one is
  blind on purpose: two independent reads are worth more than an agreement
  reached after they have seen each other.

### Added

- `!autocompact 150k` — compact on what a turn actually carries, not on a share
  of the context window. Measured on one box: windows of 530k–700k tokens, so
  `autocompact: 70` would not have fired until a turn carried ~490k tokens,
  while the sessions sat at 264k–319k and re-read every one of those tokens on
  every turn. The percentage form is unchanged, so existing configs keep their
  meaning.

### Fixed

- Keeping a snapshot for as long as its pane lives kept *every* snapshot for
  that pane. Claude Code names them after its own session id, so a pane collects
  another file each time a conversation starts, and `snapshot()` rescanned the
  pile on every look. Only the newest per live pane is kept now; the rest go
  back to ageing out.


## [1.2.0] — 2026-09-02

### Added

- **One topic, several agents.** A bare `!<agent>` in a bound topic switches that
  topic between claude, agy, codex, opencode and anything in `agents` — same
  directory, a tmux session per agent, the one you left still running. `!agents`
  lists the bench. Stored as `bench` in the config; `topics`, `dirs` and
  `started` are unchanged, so an existing config needs no edit.

- `!spendcap` can cap what the turns cost, not how many there were: a suffixed
  value (`!spendcap 500k`, `!spendcap 2M`) counts base-equivalent tokens over 5
  minutes and interrupts past it. A bare number is still turns, so an existing
  config means exactly what it did. Tokens come out of the transcript, so that
  form only bites on Claude Code sessions.
- `!agents` marks a session with no context figure, and the context warning says
  so once per session when `autocompact` is on: `ctx_pct` comes from Claude
  Code's status line, so on agy, codex or opencode the whole context brain was
  off and silent about it.
- macOS service install. `--setup` now writes a launchd agent
  (`~/Library/LaunchAgents/com.nightmux.plist`) on Darwin instead of stopping at
  "the service install is systemd". Everything else was already portable; this
  was the last Linux-only piece.
- An animated demo (`docs/demo.svg`) in the README showing the overnight
  ⏸ / ▶️ resume and a tap-button approval — the recording the README had a TODO
  for, minus the phone.

- A turn the usage limit cuts off now resumes itself. The prompt that started it
  was already consumed, so the queue was empty at reset time and the session sat
  idle until someone typed `continue` — which, for a limit that lands at 2am, was
  the whole night. When the pane was working as the hold went on, nightmux queues
  the continuation itself and the existing drain sends it when the window
  reopens. `"auto_continue": false` waits for a human; any other string replaces
  `continue`.
- `!at 03:00 <prompt>`, `!at +90m <prompt>`, `!every 4h <prompt>`, `!sched
  [clear]` — work that starts while you are asleep. A scheduled prompt is put on
  the queue rather than into the pane, so it inherits everything the queue
  already knows: it waits behind a usage-limit hold, it waits for a busy pane,
  and it survives a restart. A recurring job rearms from when it fired, not from
  when it was due, so a daemon that was off overnight does not wake up and run
  six hours of backlog at once.
- `"modes": {"<topic>": "readonly"}` — a topic that reports, greps, shows usage
  and pane output, and never reaches the keyboard of the session it watches.
  Every bound topic was writable by anyone on the allowlist, which is the right
  default for a session you are driving and the wrong one for a topic bound to
  something you only want to watch from a phone.
- `!shift` — a sequential overnight plan: one prompt per line in the same
  message, fired one at a time as each turn finishes. It rides the existing
  queue/drain machinery rather than a second wait-for-idle loop, so a
  usage-limit lockout pauses a shift exactly like it pauses a held prompt, and
  the plan survives a restart the same way the queue does. Progress posts as
  "shift 2/4 → <prompt>", with "shift done" at the end.
- A git snapshot before every prompt nightmux sends unattended — a queued
  prompt replayed after a lockout, an `!at`/`!every` firing, a `!shift` step —
  via `git stash create`, which builds the snapshot without ever touching the
  worktree. The branch is `nightmux/pre-<UTC timestamp>`, and only the last 5
  per repo are kept. A prompt typed live gets none: nobody needs a snapshot for
  work they watched happen. `!undo` lists a topic's snapshots newest-first with
  the exact `git restore`/`git diff` commands — it never runs them, on purpose.
- `!digest` — turns completed, a gist of the last answer, commits since the
  digest period started, token spend and current state, squeezed onto a phone
  screen. `!digest 08:00` schedules it daily (the same epoch math as `!every`,
  reporting instead of typing "!digest" into the agent); `!digest off` cancels.
  No automatic digest by default.
- `nightmux --doctor` — tmux found, config complete, token accepted by
  Telegram, the bot reachable in the configured chat, hooks wired, service
  active. One ✓/✗ line each, exit 1 if anything is off. Triage only; nothing
  gets fixed.
- Voice messages, audio and video notes are now saved and typed in like a photo
  or file — the same download path, just three more Telegram update fields
  feeding it. No transcription; the agent gets the path and decides.
- Auto-restore after a reboot. A reboot kills every tmux session; nightmux now
  checks each bound topic against tmux at startup and either relaunches with
  `"auto_restore": true` or posts a "machine restarted?" message with a Restore
  button, instead of a topic that quietly never comes back. `!restore` runs the
  same relaunch on demand — it was already what `!resume` did for a dead
  session, just under the name people actually look for.
- Git worktrees for running more than one agent on the same project without
  them fighting over the same files: `!new api ~/code/api @refactor-auth`
  checks out (or reuses) a worktree for that branch under `~/code/api-wt/` and
  starts the session there. `!worktrees` lists a repo's worktrees and which
  session is sitting in each.
- A command-center topic: `!center` binds the topic it's typed in to watch and
  control every session instead of one — it never gets an entry in `topics`,
  and plain text there points at `!board` instead of going nowhere. `!board`
  (usable from any topic) reuses `!status`'s own state classification for a
  one-glance summary of every session, with a cheap cost figure where a
  transcript is already known. A pending approval now mirrors into the command
  center alongside its own topic, and whichever copy is tapped first resolves
  it for both — the loser's buttons are pulled rather than left able to send a
  second, conflicting keystroke into the same pane. `!all <targets|--all>
  <prompt>` sends one prompt to several sessions at once, through the same
  hold/queue/type path a single topic already used, echoing exactly who it is
  about to hit before the first prompt goes anywhere; a `readonly` topic is
  never among them. `!digest` run from the command center loops every bound
  session instead of needing one run per topic.

### Fixed

- The status-line snapshot of a parked session was swept after a day, taking
  its context figure, its usage windows and its transcript path with it. Claude
  Code rewrites that file when it redraws its status line, and an idle session
  does not redraw — so age measured how long the agent had been quiet, not how
  wrong the file was, and the sessions pruned first were the parked ones
  `idle_hint` and `!ctx` exist to talk about. One box was down to five snapshots
  for twelve panes. A snapshot whose pane is still alive is now kept however
  old, and `STATE_FRESH` covers a session parked over a holiday.


- A session whose name matched a *window* name elsewhere was reported gone by
  every command typed at it. `real_session` asked `tmux display -t <name>`, and
  `-t` there is a target-**pane**, a grammar in which a bare word is a window
  name — so a session called `claude` resolved to whichever session held one of
  the windows every Claude Code pane is called, and the topic bound to it got
  "tmux session 'claude' is gone" for everything it typed while the watcher saw
  the session alive. The target is now `<name>:`, which addresses a session and
  still resolves the abbreviation `!bind` accepts.


- A tmux call that timed out was read as "no sessions are running". `run()`
  reports a timeout by returning `[tmux timed out after 10s]` — text, which
  `live_sessions()` then parsed as an empty pane list, so every bound topic was
  told its session had died and was rebaselined on the way back. Rebaselining
  drops the transcript byte offset, so whatever the agents produced during the
  gap was skipped silently. One box logged 209 of these timeouts and 72 false
  deaths in three days. `live_sessions()` now returns None when tmux did not
  answer and the watcher skips the tick, keeping the panes it already knows.
- A tmux server that stops answering is announced once, and its return once,
  instead of nine topics' worth of 💀 and ↩️ per outage.
- `track_cwd` spawned one `display-message` per session per tick to read a
  working directory the tick's own `list-panes` call could have returned. That
  is nine fewer processes per tick against the single-threaded tmux server these
  timeouts come from.


- Two topics could be bound to one tmux session. `state` is keyed by session
  name, so they shared a scrape cursor: whichever topic the watcher reached
  first consumed the new output and the other was told nothing, which reads
  exactly like output landing in the wrong topic. `!bind` refuses it, `!status`
  flags any pair already in the config.
- `!ctx` re-read the whole transcript every time it was typed. The report is
  cached on the file's size, which for an append-only transcript is the same
  thing as its contents.
- The context warning fired *after* the compaction it warns about. `CTX_WARN`
  was a fixed 75 while `autocompact` commonly sits at 70, so the warning was
  dead code; it now lands 10 points ahead of whatever `autocompact` is set to.
- A `/compact` that never landed — keystrokes eaten by an open menu, a turn
  starting on the same tick — was never retried. `compacted` stayed set, the
  `pct < at` re-arm never fired, and the session carried a full context for the
  rest of its life in silence. Retried once after a grace period, then reported.
- The directory-collision guard refused a topic a second agent on its own tree.
  Another topic's session in that directory is a collision; the topic's own is
  not.


- Without a status-line snapshot, a session now resolves to the pane running a
  known agent binary before falling back to the focused one — so a split window
  no longer sends keys into whichever pane happens to hold the focus on the
  sessions the sidecar does not cover. Two agent panes in one session with no
  snapshot between them is still a guess, and an agent added through the config
  still falls back to the active pane.
- A session now resolves to the pane its agent is actually in, for reads and for
  keystrokes alike. `-t <session>` means that session's *active* pane, so a split
  window — or a session left looking at another window — had nightmux capturing
  one pane and typing into another: the menu never got its answer and the output
  never moved, with nothing to say why. The pane a status-line snapshot was last
  written from wins; without one, the active pane, as before.
- Menu picks no longer leave the pane sitting on the question. `!1`..`!9` sent
  the digit and assumed the dialog acted on it, which is true of Claude Code's
  permission prompt and false of its `/model` picker, agy's trust prompt and a
  shell's `(y/n)` — those move a highlight and wait for Enter, so the session
  stayed parked on a menu the topic had been told was answered. The digit is now
  followed by a look at the pane, and by Enter only if the same question is still
  on screen. `!y`/`!n` send the digit of the matching menu option, since a
  numbered list does not answer to the letter.
- A banner still sitting on screen is no longer read as a fresh limit. Only the
  lines a tick actually gained are scanned, so a resumed session cannot re-hold
  on the banner of the window it just came out of — and a second, identically
  worded limit is no longer swallowed by the dedup that existed for the first.
- A prompt refused within a minute of being typed goes back on the queue whole,
  instead of being replaced by a `continue` that would resume nothing. This is
  also what rescues a resume that lands early because the reset time on the
  banner was optimistic; `"limit_slack"` (default 60s) tunes how early that is.
- A window that reopens onto a busy or blocked pane now says so, with the queue
  depth, rather than going quiet and reading as a hold that never lifted.
- A turn cut off in a session driven from its own terminal is now noticed. All
  three signals for "work was in flight" — a live trace, the previous tick, the
  pane's mode — assume nightmux either started the turn or caught the pane
  rendering while it ran, and neither holds when you type into the session
  yourself and the window is found spent between two polls. Three consecutive
  real limits were missed that way, each followed seconds later by kilobytes of
  delivered output. A transcript that grew within the last two minutes is now
  evidence in its own right.
- A prompt refused before it ever got a turn now goes back on the queue. The
  recovery existed but was reachable only when something was already running,
  which is the one state a refusal rules out — so the case it was written for
  could not reach it. Whether a turn ran is now tracked directly (the pane went
  busy, the transcript grew, or output arrived), which also keeps a prompt whose
  turn finished inside one poll interval from being sent a second time.
- A restart no longer re-announces a usage threshold the window had already
  crossed. The "once per threshold, once per account" state lived only in the
  process, so every restart re-armed it: three restarts in one afternoon meant
  three 🔶 warnings for a window nobody had left. It is now kept beside the queue,
  and swept only when the window it describes is long gone.
- A spent **weekly** window is now held on. Only the 5-hour window was read from
  the status-line snapshot, and a fresh snapshot outranks the on-screen banner —
  so a week that had run out while the 5-hour figure read healthy was seen as
  room, and prompts were injected into a session that could only refuse them.
  Both windows are read, and the hold runs to the later reset of the two.
- Restarting a tmux session no longer eats the prompts held for it. The watchdog
  rebaselines a rebuilt session by dropping its state, which is right for the
  screen cache and wrong for the queue — the next `save_queue` then wrote the
  loss to disk. The hold and its prompts now survive the rebuild.

## [1.1.0] — 2026-08-11

### Changed

- Model ladder and auto routing switch only on threads under 30k tokens (a step up when the agent struggles is the one exception, once per task); `!route stats` shows what switches re-billed.

- The hook scripts are now `nightmux_stop.py`, `nightmux_notify.py` and
  `nightmux_state.py` (was `tm-stop.py`, `tm-notify.py`, `tm-state.py`). Hyphens
  are not legal in a module name, and that was the only thing standing between
  this and a `pip install`. Re-run `--setup` to repoint Claude Code at them.
- Renamed from `tgctl` to `nightmux`, briefly by way of `telemux` — which turned
  out to be another project's name on PyPI and six other repositories' on GitHub,
  including one bridging Telegram to tmux for the same three agents. Paths move
  to `~/.nightmux.json`, `~/.nightmux-state`, `~/.nightmux-files`,
  `~/.nightmux-hooked` and `~/.nightmux.offset`; the systemd unit and the `/tg*`
  command aliases follow. Both older names are adopted automatically on first
  run, so an existing install keeps its config and any held prompts.

### Fixed

- A rate-limit hold that expired with an empty queue was never cleared, so the
  session stayed flagged as limited across restarts and the topic heard nothing
  at the time it was promised a resume.

### Added

- Any terminal agent, not just Claude Code. `AGENTS` ships entries for `claude`,
  `agy`, `codex`, `aider` and `gemini`; `!<agent> <name> [dir]` starts one, and
  `cfg["agents"]` adds or overrides them as `[command, resume-flags]` without a
  code change. An unknown key is treated as its own command.
- `cfg["agent"]` sets what `!new` starts. `!resume` remembers which agent a topic
  was started with, so it no longer resumes a codex session with claude's flag.

## [1.0.0] — 2026-08-09

First public release. nightmux had been running as the author's daily driver for a
while before this; 1.0.0 marks the point where the command names and the config
keys are considered stable, not the point where the code started working.

### Added

**Sessions.** One forum topic per tmux session. `!new` / `!agy` start one and
bind it, `!resume` relaunches a topic's directory with `--continue`, `!bind` and
`!unbind` attach to sessions started elsewhere, `!kill` stops one behind a
confirmation. `autostart` recreates configured sessions after a reboot;
`projects_root` lets a topic named after a directory start that project on its
first message.

**Output.** A `Stop` hook delivers the final answer as exact text; the daemon
tails the session's JSONL transcript for the tool trace, and falls back to
scraping `tmux capture-pane` when the hooks are not installed. Live progress is
one edited message rather than a stream of new ones.

**Approvals.** A `Notification` hook pushes permission prompts the moment Claude
Code asks, with the on-screen options as inline buttons. `!1`–`!9`, `!y`, `!n`,
`!esc`, `!int` and the rest send keys directly; `!raw` types text past an open
menu. An unanswered prompt is re-raised on a timer instead of silently blocking.

**Spend and limits.** A status-line sidecar supplies the real context percentage
and the 5-hour / 7-day windows. `!ctx` breaks down what is filling the window,
`!cost` weighs token spend by type for a session or every project, `!usage`
reports the limit windows for every topic. `!autocompact` runs `/compact` at a
threshold; `!idlectx` flags parked sessions still holding a large context.

**Rate limits.** A prompt sent while a session is rate-limited is held rather
than lost, and replayed after the stated reset. Held prompts persist to disk, so
they survive a daemon restart or a reboot. `!queue` inspects, clears or forces
them.

**Everything else.** `!status`, `!sessions`, `!pane`, `!ctl`, `!git`, `!diff`,
`!get`, `!grep` over every transcript, `!verbose`, `!tz` (zone names, so DST
follows), `!reload`, `!log`, `!version`, `!help`. Photos and files are saved with
their path typed into the session. Common commands are registered as `/`
commands so Telegram autocompletes them, alongside Claude Code's own.

**Setup.** `nightmux.py --setup` does the token, the group, the allowlist, the two
hooks, the status-line sidecar and the systemd user service, and is safe to
re-run.

### Notes

- Python 3.8+, stdlib only, no dependencies and no relay server.
- Tests are assert-based selfchecks: `--selfcheck` on each of the four scripts,
  run in CI against 3.8 through 3.13.
- `~/.nightmux.json` is written `0600` on every save. The bot token is a shell on
  the machine — see [SECURITY.md](SECURITY.md).

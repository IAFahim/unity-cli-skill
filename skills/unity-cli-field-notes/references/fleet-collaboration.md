# Fleet collaboration

How a manager agent runs workers on several PCs and AI vendors at once with Herdr, and what each worker must do. Rule 24 in `SKILL.md` is the short form.

## Manager

- See everything first: `hc ls --json` lists every terminal on every connected machine with its agent and status (`working`, `idle`, `done`, `blocked`); `herdr-app ls` gives spaces, tabs and their IDs. `hc read <terminal>` shows a screen. `hc machine ls` shows which machines are connected.
- Start agents visibly: `herdr-app do tab.new --space <Fleet space id> --name <tab name> --folder <worktree> --focus false`, then `hc send <terminal> "<launch command>"`. `hc run --bg` also works but the tab is not in the window, so the owner cannot see it.
- Copy the task to the worker's machine (`hc file write --on <machine> <path> < task.md`). A worker cannot read the manager's files; paste review findings into the task.
- Rename tabs as headroom changes: `herdr-app do tab.rename --id <tab> --name <account>-<5h>-<week>-<task>`. Herdr already shows the vendor icon and the agent's live status message beside the tab.
- Watch, do not poll by eye: a loop that reports `report` (the report file exists), `exited`, `blocked` and limit messages. Silence means the agents are still working.
- After a report: check the commit is pushed and the counts are real, then start the review on a different vendor.
- Close each finished agent's tab (`herdr-app do tab.close --id <tab> --confirmed true`): an idle agent still holds memory and CPU. Keep it only while you still have a follow-up for it, and never close tabs another manager or the owner started.

## Launch traps already hit

- Claude Code: `--add-dir` takes several values, so a prompt after it is swallowed. Write `--add-dir <dir> -- '<prompt>'`. A new folder asks "Yes, I trust this folder" and a new `--add-dir` asks "Yes, add it", both with "No, exit" selected; answer with down, enter.
- Antigravity (`agy`): a bare argument is not a prompt; use `-i '<prompt>'`. Orchestrator models reject `--effort`; in interactive mode a rejected flag silently starts the default model instead, so read the model in the status bar and stop the tab if it is wrong. A new folder asks "Do you trust the contents of this project"; answer enter. `agy usage` prints the 5-hour and weekly quota left per model family.
- Codex: the latest `~/.codex/sessions/**/rollout-*.jsonl` carries `rate_limits` (used percent per window). Its content filter can refuse reviews worded around memory lifetime; give those to another vendor.
- Windows tabs open a bash shell; `.cmd` launchers need their extension there (`claude-pro.cmd`).
- `hc exec --on <windows machine>` does not split a command string at `;`: `'git -C <repo> fetch origin -q; git -C <repo> worktree add ...'` reached `git fetch` as one argument list, and git printed its usage and did nothing. Send one command per `hc exec` (verified 2026-12-08, win-admin).

## Worker

1. Read the repo's `AGENTS.md` and this skill.
2. Work only in the worktree and branch the task names.
3. Commit, push the branch (never `--force`, never to main unless the task says so).
4. Write the report to the path the task names, then stop. If blocked, still write the report and say what blocks you.

## GitHub as the shared inbox

Issues and pull requests are the inbox between the manager, local agents and any outside AI (for example ChatGPT Dot, which works from `dot/...` branches, opens PRs only and never merges). Nobody relays through the owner.

- Before editing, check for an existing branch, PR or claim, then post `CLAIM: agent | repo | base SHA | branch | files owned`. The manager resolves overlap before work starts. If no issue fits, open one with a reproduction and a clear pass condition.
- `READY: PR link | head SHA and dependency pins | checks passed | untested gates | next reviewer`, `BLOCKED: exact failing check and SHA | what would unblock it`, `HANDOFF: branch and head SHA | what changed | remaining work`.
- Performance work: measured workload, before and after numbers, and a test proving behaviour stayed the same. A skipped gate is not a pass; run Unity, Windows and GPU gates on a machine that can.
- Feature branches and PRs, no force-push, receipts not secrets, no customer data. The manager owns final review and merge.
- Budget trap (verified 2026-12-08): three Opus max-effort sessions on one Claude account (the manager and two workers) used 71% of its 5-hour window in 35 minutes. Put at most one long Opus worker on the manager's account, and hand the manager role to a fresh session early: a manager with a ~130k-token context spends 1-2% of the window per event.

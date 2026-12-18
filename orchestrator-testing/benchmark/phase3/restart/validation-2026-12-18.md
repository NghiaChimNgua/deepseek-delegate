# Phase 3 restart validation, 2026-12-18 (Asia/Saigon = UTC+7)

## Restart check (free)
- Old daemon PID 65841 (start 2026-12-16 15:48:49Z) shut down: `daemon_shutdown_begin` 2026-12-18T05:16:45Z, `daemon_exit` 05:16:46Z (`~/.ao/logs/daemon-lifecycle.jsonl`).
- New desktop `app_start` 2026-12-18T05:21:58Z, version 0.16.1 (`~/.ao/logs/desktop-lifecycle.jsonl`).
- New daemon PID 94924 ready on port 3001 at 05:22:06Z (`~/.ao/running.json`).
- Result: Orchestra restarted. Restart check proceeds.

## Connector and tool count
- Session `dd-prerelease-31` (claude-haiku-5-5, claude-code harness, project dd-prerelease, branch orchestrator/phase-3-restart-validation/root).
- Agent reported tool count of `deepseek_ask`: 1.

## Single paid call
- Tool: mcp__ddtest__deepseek_ask
- Input: files `["fixtures/phase1-known-answer.md"]`, task as specified in the request.
- Returned: `CODENAME=BLUE-HERON-7; BUDGET=48213`
- Expected: `CODENAME=BLUE-HERON-7; BUDGET=48213`
- Result: PASS.
- Approval: one pending request (`mcp__ddtest__deepseek_ask`) was shown at 06:40:46Z. It was already answered when this turn tried to answer it (`CHAT_REQUEST_NOT_PENDING`). The decision id was NOT recorded. The old approver had already exited, so `approvals.jsonl` has no entry for it.
- Only one call was made, per the transcript. No retry.

## Repository
- HEAD `f60b6a4ed7ee99c80c817d200130af1a88244144`, `git status` clean. Unchanged.

## Not done
- No real Obsidian vault access. No connector or repo changes. No stress or parallel tests.

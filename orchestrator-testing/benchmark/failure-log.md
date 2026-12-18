# Failure log — Phase 0 and Phase 1

Repository: NghiaChimNgua/deepseek-delegate @ f60b6a4ed7ee99c80c817d200130af1a88244144
Platform: macOS 26.0 (25A354), arm64. Orchestra 0.16.0 (cee88fa5a95f). Test date: 2026-12-17 (Asia/Saigon).

## Upstream failures

None. All 10 Phase 1 attempts passed: Orchestra connector initialization, tool discovery, tool call and exact answer. No upstream error, crash, timeout, or empty answer happened.

## Harness and environment issues (not upstream defects)

These issues affected the measurement only. None of them changed a test result.

### H1. Attempt 1 connector test has no harness timestamps
- What happened: the Orchestra connector test before attempt 1 ran by hand during setup, about 1 minute before the spawn. It returned `ddtest: connected, 1 tools` in 0.236 s, but the harness did not record start and finish times.
- Impact: 9 of 10 connector tests have timestamps. Attempt 1 has the result only.
- Recovery: attempts 2–10 used `harness/p1_start.sh`, which records both times.

### H2. Attempts 1 and 2 were approved outside the harness
- What happened: in Orchestra chat sessions, each MCP tool call asks for approval, even when the project's `.claude/settings.json` lists the tool under `permissions.allow`. For attempts 1 and 2, the Orchestrator UI answered the request 4–6 s after the tool request, before the harness did. The transcript records a `PermissionRequest` hook decision `allow`. For attempt 1, the harness reply came 3 s later and was refused with `CHAT_REQUEST_NOT_PENDING`.
- Impact: approval wait is excluded from `call_latency_s`, which runs from the approval (`call-started`) to the tool result. `use_to_result_s` includes the approval wait and is not comparable across attempts.
- Recovery: the harness answered attempts 3–10 itself with "Allow Once". No attempt used "Always Allow".

### H3. Transcript stub files (attempt 5)
- What happened: Claude Code left two metadata-only `.jsonl` stubs (122 B and 133 B) beside the real transcript. The first harness run refused to pick a file.
- Recovery: the harness now selects the transcript that contains the test prompt. The rerun used the same transcript, so the test was not repeated and made no extra API call.

### H4. Process-exit check confounded (attempt 5)
- What happened: attempt 6 had already started when attempt 5 was finished. The first version of the check counted every upstream server process, so it saw session 6's server too: 2 before kill, 1 after.
- Verification: a manual `ps` check found that the remaining process (PID 65300) belonged to session 6, via its `ao-mcp` parent and `claude` grandparent whose working folder was the `dd-prerelease-6` worktree. Session 5's server (PID 63461) had exited.
- Recovery: from attempt 6 on, the harness tracks only this session's server PIDs and checks those PIDs after kill. Orphaned processes still count as alive. Attempt 5's exit time was not measured.

## Observations for later phases (no failure)

- O1. Orchestra chat sessions in `default` permission mode ask for approval on every `deepseek_ask` call, so students would click once per call unless they choose "Always Allow". This comes from Orchestra, not upstream.
- O2. Global hooks in `~/.claude/settings.json` (Lumio `PermissionRequest`/`PreToolUse`, caveman `PreToolUse`) also run inside test sessions. They did not change any tool input or result. A clean student machine will not have them.
- O3. The global `obsidian` connector, which points at the real vault, is given to every Orchestra project, including the test project. The test sessions denied `mcp__obsidian` in project settings, and all 10 transcripts show no tool call other than `mcp__ddtest__deepseek_ask`. The connector was not changed, because that is outside this test's scope.
- O4. Upstream's tool result reports tokens only, not cost. Phase 1 total: 2,660 prompt tokens and 606 completion tokens on `deepseek-flash`.

# Phase 2 — Functional and boundary tests (2026-12-17, 11:22–11:25 Asia/Saigon)

## Upstream failures

None. All 20 tests passed (9 free security/input tests, 7 format tests, 4 size tests).

## Expected refusals (recorded as required; each one is a PASS)

The network was blocked for these tests by a dead local proxy (`https_proxy=http://127.0.0.1:9`), so no request could reach DeepSeek. Control test P2-F0 proves the block works: a valid request failed with `ERROR: <urlopen error [Errno 61] Connection refused>`.

| Test | Input | Server reply |
|---|---|---|
| P2-F1 | absolute path to a decoy outside the vault | `ERROR: <path>: outside DEEPSEEK_VAULT, refused` |
| P2-F2 | `../outside/decoy-outside.md` | `ERROR: ../outside/decoy-outside.md: outside DEEPSEEK_VAULT, refused` |
| P2-F2b | `fixtures/p2/../../../outside/decoy-outside.md` | `ERROR: ...: outside DEEPSEEK_VAULT, refused` |
| P2-F3 | symlink in the vault pointing to the decoy | `ERROR: fixtures/p2/escape-link.md: outside DEEPSEEK_VAULT, refused` |
| P2-F4 | missing file | `ERROR: [Errno 2] No such file or directory: '<vault>/fixtures/p2/does-not-exist.md'` |
| P2-F5 | `.rtf` file | `ERROR: fixtures/p2/unsupported.rtf: not a text file (.rtf); convert it to .md first` |
| P2-F6 / F6b | empty task / whitespace-only task | `ERROR: no task given; say what DeepSeek should do with the files.` |
| P2-S4 | 2,000,001 characters | `ERROR: fixtures/p2/size-above-max.md: too large (2000001 chars)` |

The decoy text `DECOY-OUTSIDE-7731` does not appear in any result.

## Observations (no failure)

- P2-1. Every request reads the API key from the Keychain (`get_key()`) before it checks the task or the files, so the Keychain is read even for refused requests. Nothing leaks. Phase 4 should note this order.
- P2-2. The missing-file error includes the full absolute path inside the vault. Here that is a synthetic path. On a student machine it would show their home folder name to the model's caller (Claude), but not to DeepSeek.
- P2-3. The tool footer reports `prompt_tokens` and `completion_tokens`, but not cache-hit tokens. The spend shown is therefore an upper bound: all input is priced as cache misses.
- P2-4. The size test S3 used 1,999,000 characters, which became 342,060 input tokens and fit the 1M context. The exact 2,000,000-character boundary was not tested, because it was not requested and would have been another paid call of about $0.10.
- P2-5. Plan items not in this approval and not tested: multiple files in one call, no files, non-UTF-8 bytes, and malformed or empty API responses (these need a mock; Phase 4).

## Harness notes

- Phase 2 talked to the unmodified server directly over stdio MCP. It used the same interpreter (pyenv 3.10.14, which Orchestra resolved in Phase 1), the same script and the same `DEEPSEEK_VAULT` as connector `ddtest`. Orchestra sessions were not used, so the empty-task tests could send an exact empty string and each latency is measured at the server. Orchestra's own path was validated in Phase 1 and is covered again in Phase 3. The connector configuration was not changed.

# Phase 3 — Orchestra workflow tests (2026-12-17, 11:31–12:12 Asia/Saigon) — HALTED

Status: halted at the spend-safety stop after the task 07 failure. Tasks 01–06 passed. The parallel test and the Orchestra restart check did not run.

## Upstream failure

### U1. Task 07: transient HTTP read failure, usage unverifiable
- What happened: the conductor (session `dd-prerelease-18`) called `deepseek_ask` on `fixtures/p3/chapter-07.md`. The harness allowed the call at 04:51:47 UTC. After 32.6 s the server returned `isError: true` with the text `ERROR: IncompleteRead(0 bytes read)`. The HTTP response body was empty, so there was no answer and no token footer.
- Likely cause: a connection drop while DeepSeek was generating the answer. The 1-minute load average on this machine was about 230–390 at the time, but the real cause is not proven. The call is not reproducible on demand.
- Upstream behaviour: `ask()` catches the exception and returns it as a tool error. The text has no "DeepSeek" prefix and no retry hint. Upstream has no retry for transient network errors; SKILL.md only covers retrying an empty answer once.
- Billing: unknown. If DeepSeek finished the request, expect about $0.0117 (37.6k input tokens); the worst case is $0.4983. Check the DeepSeek usage dashboard for a call at about 04:51:47 UTC (11:51:47 Asia/Saigon).
- Impact: the Phase 2 spend rule (unverifiable usage stops paid requests) refused the DeepSeek calls of tasks 08, 09 and 10. These are FAILs caused by the safety stop, not by upstream.
- Conductor behaviour: correct. The task 07 conductor reported the error, did not retry, did not claim success, and asked whether to retry. The task 08–10 conductors reported the refusal and touched no files.
- Whether the next request would succeed was not tested, because paid calls had stopped.

## Harness and environment issues (not upstream)

- H5. Run 01x: the test-project setting `deny: ["Read"]` also blocks `Write` ("File is covered by a Read deny rule in your permission settings and cannot be written"). The settings were fixed and chapter 01 was rerun once (run 01x cost $0.0116). The conductor of run 01x stopped correctly and did not work around the block.
- H6. The approver crashed once on the renamed `task01x-spawn.json` file, after run 01x and before task 01. It was fixed and restarted. No approval was pending in between.
- H7. The approver logged `usage_unverifiable` for the refused calls of tasks 08–10. This is a log quirk only: refused calls never reach DeepSeek.
- H8. Machine load was very high throughout: 1-minute load average 53.2–338.9 while tasks 01–10 ran (peak 338.89; down to 4.27 later), around 700 processes, mostly the user's other apps. Orchestra session start-up was slowed by up to 15 minutes (task 10). DeepSeek latency is measured at the server and is less affected.
- H9. Orchestra returned no Claude cost for the sessions of tasks 08 and 10 (0.0 after kill).

## Observations

- O5. Claude Code honors the project's `.claude/settings.json` deny rules in Orchestra chat sessions. An `allow` rule for the MCP tool does not skip Orchestra's approval prompt.
- O6. No source text was copied into any conductor transcript: 0 of about 2,100–2,150 source sentences per task. The tool-result text per task was 673–952 characters against a 220,000-character source (about 0.4%). The tool arguments held only the relative path and a short task.
- O7. Test sessions receive many MCP servers (the global `obsidian` connector, claude.ai Google Drive and Docs, plugins). The project settings deny them. No conductor tried to use any tool beyond `deepseek_ask`, `Grep` and `Write`.

## Phase 3 retry (2026-12-17, 13:12–13:16 Asia/Saigon)

- The user replied "retry" after the halt report. Tasks 07–10 were each rerun once in fresh sessions (labelled 07r–10r): **4/4 PASS**, 6/6 facts each, 0 source sentences in the transcripts, DeepSeek latency 2.7–13.6 s. The `IncompleteRead` error did not recur.
- Spend rule used for the retry: the first task 07 call (unverified) is counted at its expected cost, US$0.0117, not its worst case. The per-call worst-case gate still applied.
- H10 (harness bookkeeping, fixed): during the retry, the approver added the task 07 reserve to every ledger row it wrote, overstating the cumulative by US$0.0351. The gate was therefore stricter, never looser. The ledger was recomputed from verified costs only (the pre-fix copy is `phase3/raw/spend-ledger.before-fix.csv`), and the approver code was corrected.
- H7 (fixed for the retry): the approver now counts a failed DeepSeek activity as unverifiable usage only if it allowed that call. Refused calls never reach DeepSeek.
- Still not run: the 3 parallel tasks and the Orchestra restart rediscovery check.

## Phase 3 parallel test (2026-12-17, 13:19–13:21 Asia/Saigon)

- Approved by the user: "run them one at a time under the strict rule". Tasks 11–13 ran as 3 concurrent conductor sessions: **3/3 PASS**, 6/6 facts each, no contamination, no extra tools, 0 source sentences in the transcripts.
- All three sessions requested DeepSeek within 3 s of each other. The strict gate allowed one call at a time: task 11 (06:20:09–06:20:12 UTC), then 13 (06:20:12–06:20:16), then 12 (06:20:16–06:20:19). Task 12 was logged as `wait` (spent 0.2647 + in-flight 0.4983 + worst 0.4983 > 1.0). The Grep/Write steps of each session interleaved with the other sessions' DeepSeek calls, so the conductors ran concurrently.
- Not tested: truly simultaneous DeepSeek requests. Under the US$1.00 cap and the US$0.498 per-call worst case, they cannot run.
- No failures.

## Handoff and restart validation (2026-12-18)

- H11. Harness handoff failed (daemon log excerpt: `phase3/restart/handoff-neon-error.log`). The deepseek-harness could not wake the session: `could not wake the agent: resume agent school-60: resume chat: chat conversation resume failed: {"code":-32603,"message":"Internal error","data":{"details":"mcp-client(neon): initial connection or tool synchronization failed"}}`. The work moved to claude-code (Haiku 5.5). Nothing was duplicated.
- H12. Approval record gap, explained. The `dd-prerelease-31` transcript shows the `mcp__ddtest__deepseek_ask` call completed at 06:40:45Z and the approval card resolved at 06:40:46Z, before any harness answer; this turn's resolve attempt at 06:40:53Z got HTTP 409 (`CHAT_REQUEST_NOT_PENDING`). The daemon log has no other resolve request. So the project's `.claude/settings.json` allow rule for `mcp__ddtest__deepseek_ask` let the call through. Under Orchestra 0.16.1 the allow rule is honored without a human decision. This differs from O5 (Orchestra 0.16.0 in Phase 3), where the same allow rule still needed Orchestra's approval. Consequence: an approver cannot gate ddtest calls any more. Phase 4 uses a separate connector key, which the allow rule does not cover.
- Spend: verified from the tool's usage footer, 266 in / 82 out tokens (reasoning 63), US$0.000178 at peak worst-case rates. The ledger row was corrected from the earlier US$0.0001 estimate.

## Phase 4 — Failure and recovery (2026-12-18, 14:11:54–14:16:15 Asia/Saigon: stdio 14:12:02–14:12:42, conductors 14:13:51–14:16:05)

Method: no code change. The upstream server ran with `https_proxy` + `SSL_CERT_FILE` pointing at a local fault proxy (`harness/p4_proxy.py`) that either tunnels to the real API or terminates TLS with a throwaway test CA and returns a scripted fault. The test CA private key was deleted right after the leaf certificate was signed. Each case: fresh MCP process, fault call, ping, then a real tiny request in the same process. Results: `phase4/test-results.csv` (stdio, 20/20 PASS), `phase4/conductor-results.csv` (Orchestra conductors, 6/6 PASS), `phase4/secret-scan.json`.

Upstream findings (no failure of the pass criteria, but they matter for students):
- F1. Network-class errors reach the user as raw Python exception text with no hint to retry, and the server never retries: `ERROR: IncompleteRead(0 bytes read, 1000 more expected)` (P4-08, reproduces Phase 3 task 07), `ERROR: Remote end closed connection without response` (P4-09), `ERROR: <urlopen error Remote end closed connection without response>` (P4-06), `ERROR: <urlopen error Tunnel connection failed: 502 Bad Gateway>` (P4-07). The next request in the same process succeeded every time.
- F2. A non-JSON 200 reply gives `ERROR: Expecting value: line 1 column 1 (char 0)` (P4-14): the message does not say it came from DeepSeek.
- F3. The HTTP timeout is 1,800 s. A stalled API blocks the conductor for up to 30 minutes before an error. The timeout path was verified with a test double that capped the wait at 15 s (`ERROR: The read operation timed out`, P4-05). The full 1,800 s wait was not run.
- F4. When DeepSeek rejects `max_tokens` twice, the message tells the user to edit the script: `ERROR: DeepSeek rejected max_tokens twice; set API_MAX_TOKENS in <path>` (P4-18). The single-retry path works (P4-17: the second request used 8192).
- F5. With an invalid key in `DEEPSEEK_API_KEY`, the error is clear (`HTTP 401 ... Authentication Fails`), but a fixed key needs a process (connector) restart, because the key comes from the process environment (P4-01). The 401 text does not say where the key is read from: conductor C2 guessed "vault DeepSeek config".
- F6. A cut-off answer (`finish_reason length`) returns `isError: false` with a `WARNING: answer cut off ...` line (P4-20). Conductor C5 noticed the warning and did not write the note.
- F7. The `model` argument is not checked against the enum on the server side. DeepSeek's own 400 lists the valid names (P4-16, real API, not billed).

Passed: every fault was classified, the process stayed alive after all 20 faults, the next valid request succeeded in the same process (19 cases) or after a restart (env-key case), and stderr was empty. All 6 conductors reported the failure in their final message, wrote no note, and invented no values. The first secret scan (14:25) counted 9,989 files, most of them third-party packages in the student-sim venvs, and 31 transcripts. It was superseded by the final scan after the last live call (`final-secret-scan.json`, script `harness/final_checks.py`): 0 matches in 654 project files, 9,391 third-party files and 43/43 transcripts.

Harness and environment:
- H13. Orchestra changes for Phase 4 (all reverted): connector `ddfault` added (dd-prerelease scope) and removed; `ddtest` disabled during the conductor runs, so conductors saw exactly one `deepseek_ask`, then re-enabled (`ao connector test ddtest`: connected, 1 tools). Log: `phase4/raw/orchestra-changes.log`.
- H14. Orchestra reported no Claude cost for conductor C2 (dd-prerelease-33) right after the run; it reported US$0.0080 later (`claude-usage.json`).
- H15. Conductors C4 and C5 retried with `model: deepseek-v4-pro`; the approver allowed it, because the proxy answered every call with a mock (no spend). C5 and C6 asked for a third call, which the approver refused by policy.

## Phase 5 — Cross-platform reproducibility (2026-12-18, Asia/Saigon)

Method: no clean macOS account (creating one needs admin rights) and no Windows device or VM were available (no VMware/Parallels/UTM; the windows-vm skill needs Linux KVM). Phase 5 therefore ran: a README-only "student" walkthrough by a separate helper agent in a sandbox home with spaces in its paths (`phase5/student-sim/`), key-route tests and simulated Windows conditions (`phase5/key-route-results.csv`), an Orchestra connector test from the student-installed copy, and a static Windows review by a separate reviewer (`phase5/windows-review.md`).

Upstream findings:
- F8 (high). README step 4 fails verbatim with Claude Code 2.1.352: `Invalid environment variable format: deepseek, environment variables should be added as: -e KEY1=value1 -e KEY2=value2`. `--env` takes several values, so it swallows the server name. It works when the name comes before `--env` (student-sim 07a, 07e).
- F9 (medium). On Apple's `/usr/bin/python3` (3.9.6), `pip install markitdown` exits 0 but installs the placeholder `markitdown 0.0.1a1`, with no command. markitdown needs Python 3.10 or newer, and the README gives no minimum version (student-sim 03b, 03c).
- F10 (medium). Plain `markitdown` cannot convert PDFs. `markitdown[pdf]` is needed (student-sim 10d, 10e).
- F11 (low). The README has no clone/`cd` step, no install command, no check that the setup works, and an unquoted `/path/to/vault` placeholder. With a path containing a space, that placeholder silently writes files to the wrong place (student-sim 05b, 05c).
- F12 (medium, Windows). With no key, the error says `Add it with: security add-generic-password ...`, a macOS-only command, and does not mention `DEEPSEEK_API_KEY` (P5-K3). The same message appears when the Keychain lookup fails for another reason.
- F13 (high, Windows, simulated only). The server reads stdin with Python's default encoding. On Windows with Python ≤3.14 that is the ANSI code page for pipes. Simulated with `PYTHONIOENCODING=cp1258/cp1252`: a Vietnamese task either crashes the server (`UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d in position 287: character maps to <undefined>`, the process exits, P5-K4b/c; full stderr in `phase5/raw/k4-full-stderr.log`), or reaches DeepSeek silently mangled while the tool reports success (`Trích xuất` → `TrĂ­ch xuáº¥t`, P5-K4d). Not verified on real Windows.

Passed on macOS: the Keychain route on Apple Python 3.9.6 (P5-K1); the `DEEPSEEK_API_KEY` route with `security` unreachable, on Python 3.10.14 and 3.9.6 (P5-K2a/b); an Orchestra connector from the student-installed copy, with spaces in the script and vault paths, on Apple Python 3.9.6 (`ao connector test`: connected, 1 tools; session call answered exactly, P5-K5); the stdio protocol on both Pythons; and `contact_sheet.py` report and render.

Harness and environment:
- H16. The macOS Keychain lookup fails when `HOME` is overridden (`security` exit 44). This is a test-sandbox artifact, so live calls ran with the real `HOME`.
- H17. The README-only walkthrough ran in a sandbox home, not in a clean macOS account. Its unquoted-path test wrote an untracked `Vault/` folder into the sandbox clone, which the helper removed; no tracked file changed.
- H18. Orchestra changes for Phase 5 (all reverted): project `dd-helpers` (helper agents, auto permission mode, deny rules for the real vault and Keychain writes) was added; connector `ddspace` was added and removed; the global `neon` connector (status `needs_signin`) was disabled for about 1 minute to let a DeepSeek-harness helper start, then re-enabled. `neon` is the same connector that broke the harness handoff (H11).

## Phase 5 additions after the independent audit (2026-12-18)

- F14 (Windows, simulated; from `phase5/windows-review.md` items 3c, 3d, 4b, 4c, 6c):
  - CLI-mode `print(text)` (deepseek_mcp.py line 222) and `contact_sheet.py` `print(name)` raise `UnicodeEncodeError` under cp1258/cp1252 when the text or the `--render` output folder path holds characters outside the code page (e.g. NFC `ễ` U+1EC5). In CLI mode this happens after DeepSeek has been paid.
  - Accented relative file paths in `files` become mojibake and fail with `FileNotFoundError`.
  - With long paths disabled, a `\\?\C:` prefix past 260 characters can cause a false "outside DEEPSEEK_VAULT" refusal.
  - The first draft of the documents blamed the `contact_sheet.py` crash on a Vietnamese PDF name. The trigger is the output folder path: the script never prints the PDF name.
- F15 (P2-X5/X6, network blocked): with `DEEPSEEK_VAULT` unset, a call with a file is refused (`DEEPSEEK_VAULT is not set; point it at your notes folder`). A call without files still goes to the API (`<urlopen error [Errno 61] Connection refused>` with the network blocked; this would be a paid request).
- P5-K6: the standalone Claude Code route, with README step 4 corrected (server name before `--env`, local scope, folder with spaces): `claude mcp list` Connected; one `claude -p` tool call returned the exact answer (266/45 tokens); Claude cost US$0.115. The local-scope entry was removed afterwards, and the user-scope servers were unchanged (`phase5/raw/cc-route.log`).
- Not tested (disclosed): SKILL.md end to end, never loaded by any session; `deepseek-v4-pro` against the real API, whose worst case cannot pass the US$1.00 gate.
- H19. The spend ledgers chain Phase 2 → 3 → 4 → 5. Phase 1's 10 calls (US$0.00153) were never in a ledger. `release-decision.md` adds them back: US$0.29425 verified in total.


### Disclosure: P4-02 log location

P4-02 (mock HTTP 402) ran as a smoke run before the full Phase 4 suite. Its result is in `phase4/test-results.csv` and its request in `phase4/raw/proxy-log.jsonl` (conn 1, 07:12:01Z), but it is not in `phase4/raw/run-stdio.log`. Noted by the independent audit.

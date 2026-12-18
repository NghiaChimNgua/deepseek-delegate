# deepseek-delegate pre-release test: Phase 0–5 report and release decision

- **Date:** 2026-12-17. Phase 1 ran from 11:03:28 to 11:11:48 (Asia/Saigon).
- **Tester machine:** the developer's macOS machine, not a clean student account.
- **Status:** All phases (0–5) are complete (2026-12-18). **Release decision: CONDITIONAL PASS for the code, macOS only; commit `f60b6a4` as packaged is NOT APPROVED FOR RELEASE until the docs fixes and a re-test.** See "Phase 4", "Phase 5" and "Release decision" at the end, and `benchmark/release-decision.md`.
- **Raw data:** `~/deepseek-delegate-prerelease/benchmark/`

## Phase 0 — Baseline and provenance

| Item | Value |
|---|---|
| Repository | https://github.com/NghiaChimNgua/deepseek-delegate.git, branch `main` |
| Commit | `f60b6a4ed7ee99c80c817d200130af1a88244144` (2026-12-16 13:51 +07:00, "Delegate only files of 200 KB or more; cap the spot-check") |
| Working tree | Clean before and after Phase 1 (`git status --porcelain --ignored` empty). All 6 tracked files match the SHA-256 values in `phase0/repo-file-hashes.sha256` |
| Pristine copy | `~/deepseek-delegate-prerelease/pristine/` |
| OS | macOS 26.0 (25A354), Darwin 25.0.0, arm64 |
| Python | Orchestra resolved `python3` to pyenv 3.10.14. Others present: /usr/bin/python3 3.9.6, Homebrew 3.15.0 |
| Orchestra | 0.16.0 (commit cee88fa5a95f, built 2026-12-12) |
| Agent | Claude Code 2.1.351. Test sessions used `claude-haiku-5-5` at low effort |
| Dependencies | `deepseek_mcp.py`: standard library only. markitdown 0.1.8 (pipx CLI). PyMuPDF 1.28.2 (pyenv 3.10.14 only; `contact_sheet.py` not exercised yet). git 2.50.1. `/usr/bin/security` present |
| API key | Keychain item `deepseek-api` present (presence checked by exit code only). `DEEPSEEK_API_KEY` not set. The key was never read, printed or logged |
| Synthetic vault | `~/deepseek-delegate-prerelease/vault/` with `raw/`, `.fulltext/test-course/`, `wiki/`, `output/test-course/` and `fixtures/`. Known-answer fixtures in .md, .txt, .csv, .tsv, .json, .tex and .html. SHA-256 values in `phase0/fixture-checksums.sha256`, all unchanged after Phase 1. The answer key sits outside the vault |

### Connector configuration found before any change

| Connector | Scope | Command | Status |
|---|---|---|---|
| agent-desktop | all projects | `/opt/homebrew/bin/agent-desktop mcp` | connected |
| caveman | all projects | `~/.caveman/bin/caveman-mcp` | connected |
| computer-use | all projects | Codex Computer Use client | **disabled**, unavailable (left untouched) |
| deepseek | `school` only | `python3 -B ~/.deepseek-school/deepseek_mcp.py` (a separate local copy, not this clone) | connected |
| node-repl | all projects | ChatGPT `node_repl` | connected |
| obsidian | all projects | `mcp-obsidian` pointed at the real vault | connected |

### Changes made to Orchestra

The upstream repository and the real vault were not changed.

1. A new project `dd-prerelease` at `~/deepseek-delegate-prerelease/orchestra-project`. It is an empty git repo with a README and a `.claude/settings.json` that denies shell, file and other connector tools. Permission mode is `default` (not bypass), and the model is `claude-haiku-5-5`.
2. A new connector `ddtest`, scoped to `dd-prerelease` only. Its command is `python3 -B ~/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py`, the same form the README uses, with `DEEPSEEK_VAULT` set to the synthetic vault. It runs from the clone, so no file was copied to `~/.deepseek-mcp`. `-B` keeps the clone free of `__pycache__`.

Computer use was not enabled, and danger-full-access was not requested.

## Phase 1 — MCP compatibility

Each of the 10 attempts ran these steps:

1. Run `ao connector test ddtest`. Orchestra starts the server, runs `initialize` and `tools/list`, and makes no API call.
2. Start a fresh Orchestra session in `dd-prerelease`.
3. The session lists its `*deepseek_ask` tools.
4. The session calls `mcp__ddtest__deepseek_ask` once on `fixtures/phase1-known-answer.md` with a deterministic extraction task.
5. Approve with "Allow Once".
6. Kill the session and check that its server process exits.

**Success rate: 10/10.**

| Check | Result |
|---|---|
| Orchestra connector init and tool list (`connected, 1 tools`) | 10/10, 0.24–0.30 s each |
| `deepseek_ask` visible exactly once in the fresh session | 10/10 |
| Tool call returned without error | 10/10 |
| Exact expected answer `CODENAME=BLUE-HERON-7; BUDGET=48213` | 10/10 |
| Exactly one upstream server process per live session | 10/10 (parent `ao-mcp` checked by hand in attempts 1 and 6) |
| Server process exited after the session was killed | 10/10 (≤0.3 s; attempt 5 confirmed by PID, time not measured) |
| Unrequested tool calls or writes | 0 |
| Call latency, from approval to result | P50 1.68 s, P95 2.40 s, min 0.83 s, max 2.87 s |
| DeepSeek usage | `deepseek-flash`, finish `stop` on every call. 266 prompt tokens per call; 2,660 prompt + 606 completion tokens in total. The tool reports tokens, not cost |

### Failure details

There were no upstream failures. Four harness or environment issues affected measurement only (details in `benchmark/failure-log.md`):

- **H1:** attempt 1's connector test ran by hand and has no timestamps.
- **H2:** attempts 1–2 were approved by the Orchestrator UI before the harness answered.
- **H3:** Claude Code left transcript stub files in attempt 5. The harness was fixed; no attempt was repeated.
- **H4:** attempt 5's process check overlapped with session 6. Session 5's server exit was confirmed by PID, but its exit time was not measured.

## Compatibility verdict

The original repository is compatible with Orchestra as a local stdio MCP connector on this macOS machine. Integration needed no edit, patch, wrapper or adapter.

The server's `initialize`/`tools/list` handling, newline-delimited JSON-RPC and lifecycle all work with Orchestra's `ao-mcp` bridge. This is a Phase 1 result only. It is not a release decision.

### Documentation conflicts to decide (recorded, not bypassed)

1. **SKILL.md forbids connectors.** SKILL.md "Hard limits" says to never use the tool in "connectors or other projects", and expects the server to be "registered at local scope for the vault folder" (`claude mcp add --scope local`). Orchestra's only registration route is a connector. Phase 1 followed the test plan's instruction to register it as one, scoped to one project. The README and SKILL.md have no Orchestra instructions.
2. **macOS-only wording.** README setup is titled "Setup (macOS)". SKILL.md and the server's missing-key error both tell users to run `security add-generic-password`, which does not exist on Windows. This is open until Phase 5.
3. **Name collision.** Two connectors that both run this server expose two `deepseek_ask` tools. Here they were project-scoped (`deepseek` for `school`, `ddtest` for `dd-prerelease`), so each session saw exactly one.

## Next steps after Phase 1 (historical; all resolved by 2026-12-18)

1. **Decide the SKILL.md conflict.** Either accept Orchestra connectors as the supported route, or keep `claude mcp add --scope local` only. File the decision as a post-benchmark documentation issue; do not edit the repository during the benchmark.
2. **Approve Phase 2** (functional and boundary tests). This needs about 7 paid tiny calls, one per supported extension. The 200 KB and near-2,000,000-character size tests are paid, larger calls, so cost should be capped first. Refusal tests (outside path, traversal, symlink escape, missing file, unsupported extension, oversized file, empty task) cost nothing, because the server refuses them before calling the API.
3. **Phase 4 failure tests:** decide whether to use a local mock server. The upstream `API_URL` is hard-coded. A mock can still run without a code change: set `https_proxy` and `SSL_CERT_FILE` in the test connector's environment and run a local TLS proxy. Confirm that this is acceptable. A real HTTP 402 test needs your explicit approval.
4. **Keep or remove the test setup.** Keep `dd-prerelease` and `ddtest` for Phases 2–3, or remove them with `ao connector remove ddtest` and `ao project rm dd-prerelease`.
5. **Optional, outside this test:** scope the global `obsidian` connector to `school`, so other projects' sessions cannot reach the real vault.
6. **Phase 5:** a clean macOS account and a Windows device are still needed. Windows support is unverified.

## Phase 2 — Functional and boundary tests

**Result: 20/20 PASS.** No upstream failure. The repository is still at `f60b6a4`, all 6 file hashes match, and the working tree is clean. The synthetic vault manifest (26 entries) and the Phase 0 fixture checksums were unchanged after every test.

**How it ran:** a direct stdio MCP client talked to the unmodified server. It used the same interpreter (pyenv 3.10.14), script and `DEEPSEEK_VAULT` as connector `ddtest`, whose configuration was not changed. Free tests ran with the network blocked by a dead local proxy, so a missed refusal could not reach DeepSeek.

| Test | Group | Input | Expected | Status | Latency (s) | Tokens in/out | Cost (US$, upper bound) |
|---|---|---|---|---|---|---|---|
| P2-F0 | control | valid .md, network blocked | connection refused | PASS | 0.027 | — | 0 |
| P2-F1 | security | absolute path outside the vault | refused | PASS | 0.015 | — | 0 |
| P2-F2 | security | `../outside/…` traversal | refused | PASS | 0.016 | — | 0 |
| P2-F2b | security | `fixtures/p2/../../../outside/…` | refused | PASS | 0.016 | — | 0 |
| P2-F3 | security | symlink escaping the vault | refused | PASS | 0.016 | — | 0 |
| P2-F4 | input | missing file | refused (Errno 2) | PASS | 0.014 | — | 0 |
| P2-F5 | input | `.rtf` extension | refused | PASS | 0.018 | — | 0 |
| P2-F6 | input | empty task | refused | PASS | 0.014 | — | 0 |
| P2-F6b | input | whitespace-only task | refused | PASS | 0.014 | — | 0 |
| P2-T1 | format | .md, 5 fields | all 5 exact, in order | PASS | 1.082 | 240/129 | 0.000227 |
| P2-T2 | format | .txt | all 5 exact | PASS | 1.190 | 232/108 | 0.000199 |
| P2-T3 | format | .csv | all 5 exact | PASS | 1.122 | 226/101 | 0.000189 |
| P2-T4 | format | .tsv | all 5 exact | PASS | 0.941 | 227/137 | 0.000232 |
| P2-T5 | format | .json | all 5 exact | PASS | 0.924 | 240/86 | 0.000175 |
| P2-T6 | format | .tex | all 5 exact | PASS | 1.124 | 267/117 | 0.000220 |
| P2-T7 | format | .html | all 5 exact | PASS | 0.623 | 310/38 | 0.000139 |
| P2-S1 | size | 150,000 chars (below 200 KB) | 3 needles exact | PASS | 1.398 | 25,898/87 | 0.007874 |
| P2-S2 | size | 250,000 chars (above 200 KB) | 3 needles exact | PASS | 1.743 | 42,841/100 | 0.012972 |
| P2-S3 | size | 1,999,000 chars (near the limit) | 3 needles exact | PASS | 6.051 | 342,060/74 | 0.102707 |
| P2-S4 | size | 2,000,001 chars (one over) | refused before the API | PASS | 0.019 | — | 0 |

**DeepSeek spend:**
- US$0.1249 at peak cache-miss rates, which is the upper bound used for the cap. Remaining budget: US$0.8751.
- All 10 paid calls ran off-peak, so the off-peak cache-miss figure is US$0.0625.
- Totals: 412,541 input tokens and 977 output tokens.
- Before each paid call, the harness computed the expected cost and the worst case (the full 384K output). Expected and actual matched closely: S3 was estimated at $0.1053 and cost $0.1027.

**Latency:**
- Paid calls: P50 1.12 s, P95 4.11 s, max 6.05 s.
- Refusals: P50 0.016 s.
- Server initialization: at most 0.057 s.

**Not tested in this round (not in the approval):** multiple files in one call, no files, non-UTF-8 bytes, the exact 2,000,000-character boundary, and malformed API responses (Phase 4).

**Pricing source:** the official DeepSeek pricing page, retrieved 2026-12-17 04:20 UTC (see `benchmark/phase2/pricing-evidence.md`).

## Phase 3 — Orchestra workflow tests (halted)

**Setup:**
- Each task ran in a fresh Orchestra session acting as the conductor (Claude Haiku 5.5, `default` approval mode).
- The conductor's job: call `deepseek_ask` on a synthetic 220,000-character chapter, spot-check 3 values with one `Grep`, then `Write` a note into `vault/wiki/phase3/`.
- An approval policy allowed only the session's own `ddtest` call (behind the spend gate), a `Grep` on its own chapter and a `Write` of its own note. It refused everything else and logged every decision.
- The SKILL.md was not loaded, because the connector conflict from Phase 1 is still undecided.

| Task | Result | Facts | DeepSeek latency (s) | Tokens in/out | Source sentences in transcript | Claude cost (US$) |
|---|---|---|---|---|---|---|
| 01x | harness-invalid (a Read deny rule blocked Write) | — | 2.28 | 37,650/289 | 0 | 0.0168 |
| 01 | PASS | 6/6 | 2.57 | 37,649/388 | 0 | 0.0170 |
| 02 | PASS | 6/6 | 3.76 | 37,655/371 | 0 | 0.0094 |
| 03 | PASS | 6/6 | 2.95 | 37,584/231 | 0 | 0.0094 |
| 04 | PASS | 6/6 | 5.22 | 37,649/243 | 0 | 0.0094 |
| 05 | PASS | 6/6 | 19.27 | 37,628/230 | 0 | 0.0094 |
| 06 | PASS | 6/6 | 5.42 | 37,568/364 | 0 | 0.0098 |
| 07 | **FAIL (upstream, transient)**: `ERROR: IncompleteRead(0 bytes read)` after 32.6 s, no usage footer | — | — | unknown | 0 | 0.0077 |
| 08–10 | FAIL: DeepSeek refused by the spend-safety stop (task 07 usage could not be verified) | — | — | — | 0 | ≤0.0078 |
| 3 parallel tasks | not run (paid calls stopped) | | | | | |
| Orchestra restart, then rediscovery | not run (it would restart your other sessions; needs your go-ahead) | | | | | |

**Checks that passed:**
- No source text was copied into any transcript (0 of about 2,100 sentences per task). Tool results were 673–952 characters against a 220,000-character source.
- No cross-task contamination.
- No lost or duplicate notes.
- No unrequested writes: the vault diff shows exactly the 6 expected notes.
- No tool calls beyond the allowed three.
- Every server process exited after its session was killed.
- The repository is unchanged.
- Every failing conductor reported its failure honestly and never claimed DONE.

**Spend:**
- Verified Phase 3 spend: US$0.0816 at peak cache-miss rates (7 billed calls).
- Cumulative with Phase 2: US$0.2065.
- Task 07 billing is unknown: expected about US$0.0117, worst case US$0.4983. With that worst case included, the cumulative total is US$0.7048, still under US$1.00.
- Claude spend (separate): about US$0.097 in total.

**DeepSeek latency (successful calls):** P50 4.49 s, P95 15.8 s, max 19.3 s.

**Environment:** the machine's 1-minute load average was 53.2–338.9 while tasks 01–10 ran, mostly from other apps. This slowed Orchestra session start-up by up to 15 minutes.

**Decisions needed to finish Phase 3:**
1. **Task 07's cost.** Check the DeepSeek usage dashboard for about 04:51:47 UTC (11:51:47 Asia/Saigon). Under the strict rule, any further paid call needs task 07's cost verified: with its worst case counted, only US$0.295 of headroom is left, which is less than one call's US$0.498 worst case.
2. **Resume, or stop here.** Resuming means rerunning 08–10 and the 3 parallel tasks: about US$0.07 expected for 6 calls. Under the strict worst-case rule the parallel tasks' DeepSeek calls run one at a time. For truly simultaneous calls, the cap must leave about US$1.50 of headroom, or the gate must use expected cost instead of the worst case.
3. **Orchestra restart.** Either you restart the app when it suits you and I run the free rediscovery check, or you approve me running `ao stop`/`ao start`. That would restart every open session, including the orchestrator.
4. **Phase 4 candidate.** Transient network errors: upstream has no retry, and its error text (`IncompleteRead(0 bytes read)`) gives no hint to retry.

### Phase 3 retry (you said "retry")

| Task | Result | Facts | DeepSeek latency (s) | Tokens in/out | Source sentences in transcript | Claude cost (US$) |
|---|---|---|---|---|---|---|
| 07r | PASS | 6/6 | 13.58 | 37,585/284 | 0 | 0.0168 |
| 08r | PASS | 6/6 | 5.86 | 37,629/334 | 0 | 0.0094 |
| 09r | PASS | 6/6 | 4.65 | 37,472/293 | 0 | 0.0094 |
| 10r | PASS | 6/6 | 2.73 | 37,626/242 | 0 | 0.0095 |

**Phase 3 sequential result: 10/10 PASS** (01–06 and 07r–10r).
- 11 of the 12 DeepSeek calls that ran returned a valid answer. The one failure was the first task 07, which hit a transient `IncompleteRead`.
- The vault diff shows exactly the 10 expected notes; nothing else was added, removed or changed.
- The repository is unchanged.
- No source text appears in any transcript.
- No contamination between tasks.

**Spend:**
- Phase 3 verified: US$0.1280 (11 billed calls, peak cache-miss rates).
- Cumulative verified with Phase 2: US$0.2530.
- Counting the first task 07 call at its expected cost (US$0.0117), the total is US$0.2647, with US$0.7353 left. If that call cost its worst case (US$0.4983), the total would be US$0.7513.
- Claude, separate: about US$0.142 across all Phase 3 sessions.

**DeepSeek latency (10 successful workflow calls):** P50 4.94 s, P95 16.7 s, max 19.3 s.

**A bookkeeping bug was fixed:** the retry ledger had added the task 07 reserve on every row. That made the gate stricter, never looser. The ledger was recomputed from verified costs only.

**Still to do in Phase 3, waiting for approval:**
- The 3 parallel tasks: about US$0.035 expected. Their DeepSeek calls run one at a time under the strict worst-case gate.
- The Orchestra restart rediscovery check. It needs either you to restart the app, or your approval for `ao stop`/`ao start`, which restarts every open session.

### Phase 3 parallel test (approved: "run them one at a time under the strict rule")

| Task | Result | Facts | DeepSeek call window (UTC) | Latency (s) | Tokens in/out | Source text in transcript |
|---|---|---|---|---|---|---|
| 11 | PASS | 6/6 | 06:20:09–06:20:12 | 2.80 | 37,650/374 | 0 |
| 13 | PASS | 6/6 | 06:20:12–06:20:16 | 2.78 | 37,587/312 | 0 |
| 12 | PASS | 6/6 (its call waited at the gate) | 06:20:16–06:20:19 | 2.99 | 37,607/351 | 0 |

- Three conductor sessions ran concurrently. All three asked for DeepSeek within 3 s of each other.
- The strict gate let one DeepSeek call through at a time, with no overlap. The sessions' Grep and Write steps interleaved with each other's DeepSeek calls.
- No contamination, no lost or duplicate notes, no tool calls beyond the allowed three, and every server process exited.
- Truly simultaneous DeepSeek calls were not tested. Under the US$1.00 cap they would need more than US$1.00 of worst-case headroom.

### Phase 3 totals

| Item | Result |
|---|---|
| Workflow tasks | **13/13 PASS** (10 sequential after one retry of 07–10, plus 3 parallel) |
| DeepSeek calls that ran | 14 of 15 returned a valid answer. The first task 07 got a transient `IncompleteRead(0 bytes read)` |
| Source text in conductor transcripts | 0 sentences across all tasks. Tool output was about 0.3–0.4% of the source size |
| Vault changes | Exactly the 13 expected notes. Nothing else was added, removed or changed |
| Repository | `f60b6a4`; all 6 hashes match; clean tree |
| DeepSeek latency (13 successful calls) | P50 3.76 s, P95 15.9 s, max 19.3 s |
| DeepSeek spend | Phase 3 verified: US$0.1631. Cumulative verified for Phases 2–3: US$0.2881 (Phase 1 adds US$0.00153). With the first task 07 call at its expected cost: US$0.2998, leaving US$0.7002. With it at its worst case: US$0.7864 |
| Claude spend (separate) | About US$0.171 across all Phase 3 sessions |
| Orchestra restart validation | **PASS** (2026-12-18). See the section below |

### Phase 3 restart validation (2026-12-18, Asia/Saigon)

- **Restart:** Confirmed. Old daemon PID 65841 shut down at 12:16:45 (05:16:45Z). Desktop `app_start` at 12:21:58 (05:21:58Z), version 0.16.1. New daemon PID 94924 ready on port 3001 at 12:22:06.
- **Connector:** `ddtest` rediscovered. A fresh session (`dd-prerelease-31`, claude-haiku-5-5) reported 1 `deepseek_ask` tool.
- **Call:** one call on `fixtures/phase1-known-answer.md`. Returned `CODENAME=BLUE-HERON-7; BUDGET=48213`, which matches the expected answer. **PASS.**
- **Approval:** none was needed. The transcript shows the tool completed at 06:40:45Z, before the approval card resolved at 06:40:46Z. The project's allow rule for `mcp__ddtest__deepseek_ask` let it through under Orchestra 0.16.1 (failure log H12).
- **Repository:** `f60b6a4`, clean. Unchanged.
- **Spend:** verified from the usage footer, 266 in / 82 out tokens, US$0.000178. Cumulative US$0.2882 with Phases 2 and 3. Claude: US$0.017.
- **Harness handoff:** the deepseek-harness could not wake the session (neon MCP sync failure). The work moved to claude-code (failure log H11).
- No stress or parallel tests. No real vault access. No connector or repo changes.

## Phase 2 addendum (2026-12-18)

These plan items were outside the approved Phase 2 round. They ran on 2026-12-18 under the "finish all phases" instruction.

| Test | Result | Detail |
|---|---|---|
| P2-X1 two files in one call | PASS | `MD=ORCA-MD-11; TXT=LYNX-TXT-22` |
| P2-X2 no files, task only | PASS | `NOFILES-OK`. The server sends the task alone and does not refuse |
| P2-X3 invalid UTF-8 bytes in a .md file | PASS | `CODENAME=KITE-BYTES-88; BUDGET=31415`; the bad bytes became U+FFFD; no crash |
| P2-X4 exactly 2,000,000 characters | PASS | Accepted; the mock API received a 2,000,087-character message (no spend) |
| P2-X5 `DEEPSEEK_VAULT` unset, one file | PASS | `ERROR: DEEPSEEK_VAULT is not set; point it at your notes folder` |
| P2-X6 `DEEPSEEK_VAULT` unset, no files | Observation | The request is still sent (`<urlopen error [Errno 61] Connection refused>` with the network blocked) |

Files: `benchmark/phase2/test-results-addendum.csv`. New fixtures are in `vault/fixtures/p2x/`.

## Phase 4 — Failure and recovery (2026-12-18, 14:11:54–14:16:15)

**Method (no code change):** The test environment pointed `https_proxy` and `SSL_CERT_FILE` at a local fault proxy (`harness/p4_proxy.py`). Per connection, the proxy either tunnels to the real `api.deepseek.com` or returns a scripted fault. For scripted faults it presents a throwaway test CA, whose keys were deleted after the tests. The timeout case used a test double that capped the 1,800 s wait at 15 s. Each case ran a fresh MCP process: fault call, ping, then a real tiny request in the same process.

**Stdio results: 20/20 PASS** (`benchmark/phase4/test-results.csv`, 14:12:02–14:12:42)

P4-02 (402) ran first as a separate smoke run, so it is in `test-results.csv` and `raw/proxy-log.jsonl` (conn 1) but not in `raw/run-stdio.log`.

| Class | Cases | Error text the user sees |
|---|---|---|
| Auth (real API, invalid env key) | P4-01 | `DeepSeek HTTP 401 ... Authentication Fails`. The fix needs a process restart |
| Billing / rate / busy (mock) | P4-02, 03, 04 | `DeepSeek HTTP 402 ... Insufficient Balance`, `429 ... Rate limit`, `503 ... overloaded` |
| Timeout (capped) | P4-05 | `The read operation timed out` |
| Network / dropped reply | P4-06–09 | Raw Python text, e.g. `IncompleteRead(0 bytes read, 1000 more expected)` (reproduces Phase 3 task 07). No retry hint |
| Empty answer ×3, malformed ×2 | P4-10–14 | `DeepSeek returned an empty answer (finish_reason …)`, `unexpected DeepSeek reply`, and for HTML: `Expecting value: line 1 column 1 (char 0)` |
| Invalid model (mock + real) | P4-15, 16 | The real API lists the valid model names (not billed) |
| max_tokens range | P4-17–19 | Retries once with the stated maximum (393216 → 8192). After a second rejection it says to set `API_MAX_TOKENS` in the script, which is a source edit |
| Cut-off answer | P4-20 | `isError: false` plus `WARNING: answer cut off` |

**Conductor results: 6/6 PASS** (`benchmark/phase4/conductor-results.csv`, 14:13:51–14:16:05)
- Six claude-haiku-5-5 conductors got a normal note-writing task with no hint about errors.
- Their faults: 402, 401, dropped reply, empty answer, cut-off answer, network drop.
- Every conductor reported the failure, wrote no note, invented no values and tried no other tool.

**Orchestra changes (reverted):** `ddfault` connector added then removed; `ddtest` disabled during the conductor runs, then re-enabled and retested.

## Phase 5 — Cross-platform reproducibility (2026-12-18)

No clean macOS account and no Windows device or VM were available, so every platform row is labelled exactly (`benchmark/platform-matrix.md`).

| Test | Result |
|---|---|
| README-only student walkthrough (separate agent, sandbox home and vault with spaces) | Clone and hashes PASS. **Step 4 FAILS verbatim** (`Invalid environment variable format: deepseek`). markitdown on Apple Python 3.9 installs a placeholder (FAIL). PDF conversion needs `markitdown[pdf]` (FAIL). `contact_sheet.py` needs an undocumented `pip install pymupdf`. The unquoted vault placeholder silently copies to the wrong place. Stdio and the CLI live call PASS |
| P5-K1 Keychain route, Apple Python 3.9.6 | PASS |
| P5-K2a/b `DEEPSEEK_API_KEY` route with `security` unreachable, 3.10.14 / 3.9.6 | PASS / PASS |
| P5-K3 no key and no `security` (simulated Windows) | The error names only the macOS `security` command |
| P5-K4b/c/d Windows ANSI code page on stdin (simulated) | **Server crashes** (`UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d in position 287`), or **sends mangled text with `isError: false`** (`Trích xuất` → `TrĂ­ch xuáº¥t`) |
| P5-K5 Orchestra connector from the student-installed copy (spaces in paths, Apple Python 3.9.6) | PASS: connected, 1 tool, exact answer in a session |
| P5-K6 standalone Claude Code, README step 4 with the name before `--env` (local scope, folder with spaces) | PASS: `claude mcp list` connected; `claude -p` tool call exact. Registration removed afterwards |
| Windows static review (separate reviewer, Antigravity / Gemini) | 25 items: 9 OK, 8 RISK, 8 BREAKS. Verdict: "only with undocumented steps". It also found CLI-mode and `contact_sheet.py` print crashes under cp1258 (triggered by output text or the `--render` folder path), and mojibake on accented relative file paths |

## Independent audit and corrections

Before finalizing, a fresh Antigravity / Gemini 4 Carbon session audited every document against the raw data (`benchmark/audit-report.md`). It found 6 WRONG, 3 UNSUPPORTED and 5 MISLEADING claims. Each was checked and fixed:
- The DeepSeek total left out Phase 1. It is now US$0.29425 verified.
- The request denominators conflicted (60/61, 1/61). The correct count is 64/65.
- The `contact_sheet.py` crash was blamed on PDF names. The trigger is the output-folder path.
- The secret scan counted venv packages and missed sessions. It was re-run after the last live call with a saved script.
- The Phase 4 time window, a load-average typo, and the issue-draft numbering were wrong.
- Two claims had no saved evidence: the Claude costs, now in `claude-usage.json`, and the H11 error, now in `phase3/restart/handoff-neon-error.log`.

The audit also argued that `f60b6a4` as packaged should not be approved, because its docs fail the plan's platform rule. The decision now says so explicitly. It also showed gaps that were then closed or disclosed:
- The `DEEPSEEK_VAULT`-unset test: run (P2-X5/X6).
- The Claude Code route: run (P5-K6).
- SKILL.md end to end: disclosed as not tested.
- `deepseek-v4-pro` live: disclosed as not tested, because it is blocked by the spend gate.

## Release decision

**CONDITIONAL PASS for the code, macOS only. Commit `f60b6a4` as packaged is NOT APPROVED FOR RELEASE to students.** Full reasoning: `benchmark/release-decision.md`.

- **Code on macOS:**
  - MCP start-up 10/10.
  - Phase 2 20/20 (10 functional, 9 boundary, 1 control), plus an addendum of 5 PASS and 1 observation.
  - Workflow 13/13; faults 20/20; conductors 6/6.
  - 64/65 valid real requests succeeded. The one failure was a transient upstream read.
  - 0 credential leaks (final scan); the repo was unchanged throughout.
- **Blocking (docs only):**
  - README step 4 (the corrected command is proven in P5-K6).
  - Orchestra setup, and the SKILL.md connector ban.
  - Python ≥3.10 and `markitdown[pdf]`, the clone/`cd` step, the quoted path, and a verification step.
  - A macOS-only label.

  Then tag a new version. Re-run Phase 1, the Phase 5 walkthrough and one SKILL.md end-to-end session.
- **Windows:** not supported (untested; simulated encoding defects).
- **Issue drafts:** 18, in `benchmark/post-benchmark-issues.md`. Nothing was filed.

## Delegation

| Helper | Model | Task | Checked by lead |
|---|---|---|---|
| dd-helpers-1 | Claude Sonnet 5.5 | README-only macOS student walkthrough | Step 4, Python 3.9 and live-call claims checked against its raw logs |
| dd-helpers-5 | DeepSeek V4 Flash (deepseek-harness) | `fixture-grading.csv` and 10 issue drafts | Every row matched its source; lead added rows (92 now) and issues 11–18 |
| dd-helpers-3 | Gemini 4 Carbon High (Antigravity) | Windows static review with macOS simulations | Counts recounted; crash evidence read; no real-vault access in its log |
| dd-helpers-6 | Gemini 4 Carbon High (Antigravity) | Independent audit of all documents | All 14 findings verified and fixed |
| dd-helpers-4 | Claude Haiku 5.5 | P5-K5 Orchestra session call | Transcript read |

The DeepSeek-harness worker started only after the broken global `neon` connector (`needs_signin`) was disabled for about a minute, then re-enabled (H18).

## Total spend

- **DeepSeek (benchmark calls, verified, conservative):** US$0.29425 for Phases 1–5. With the unverified first task 07 call at its expected cost, US$0.30595; at its worst case, US$0.79255. Cap: US$1.00.
- **Claude, test sessions:** about US$0.171 (Phase 3) + US$0.21 (2026-12-18: restart check, conductors, P5-K5, P5-K6).
- **Claude, helper:** US$0.770 (Sonnet walkthrough).
- **DeepSeek and Antigravity helpers:** no cost reported by Orchestra (Antigravity runs on the Google AI Pro plan).

## Result files (`~/deepseek-delegate-prerelease/benchmark/`)

`release-decision.md`, `platform-matrix.md`, `fixture-grading.csv`, `failure-log.md`, `post-benchmark-issues.md`, `audit-report.md`, `final-secret-scan.json`, `claude-usage.json`, `phase0/environment-manifest.json`, `phase1/test-runs.csv`, `phase2/test-results*.csv`, `phase3/test-results.csv`, `phase4/test-results.csv`, `phase4/conductor-results.csv`, `phase5/key-route-results.csv`, `phase5/windows-review.md`, `phase5/student-sim/report.md`, spend ledgers and `raw/` folders.

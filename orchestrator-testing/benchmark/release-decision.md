# Release decision: deepseek-delegate on Agent Orchestra

- **Repository:** https://github.com/NghiaChimNgua/deepseek-delegate, commit `f60b6a4ed7ee99c80c817d200130af1a88244144`. It was unmodified throughout: 6/6 file hashes match, and `git status --porcelain --ignored` was empty after every phase and at the end.
- **Test dates:** 2026-12-17 to 2026-12-18 (Asia/Saigon, UTC+7).
- **Tested platform:** macOS 26.0 (25A354) arm64; Python 3.10.14 (pyenv) and 3.9.6 (Apple); Orchestra 0.16.0/0.16.1; Claude Code 2.1.351/2.1.352. This was one machine, the developer's, not a clean student account.
- **Audit:** an independent audit by Antigravity / Gemini 4 Carbon (`audit-report.md`) found 14 problems in the first draft of these documents. All were checked against the raw data and corrected here.

## Decision

**CONDITIONAL PASS for the code, macOS only. Commit `f60b6a4` as packaged is NOT APPROVED FOR RELEASE to students.**

- **Code (`scripts/deepseek_mcp.py`, `scripts/contact_sheet.py`) on macOS:**
  - Meets the bar. MCP start-up and discovery were reliable, and the functional and boundary tests passed.
  - The Orchestra workflow kept outputs separate, failures were classified and recovered from, conductors never mistook a failure for success, and no credential leaked.
  - No source change is needed for macOS.
- **Published instructions (`README.md`, `SKILL.md`): fail the plan's platform rule** ("a platform is supported only if a student can follow the written instructions without editing repository source code").
  - README step 4 fails when typed as written.
  - Plain `markitdown` cannot convert PDFs, and on Apple's Python 3.9 it installs a placeholder.
  - SKILL.md forbids the connector route, which is the only way to use the tool in Orchestra.
  - Read strictly, no platform is supported as published. That is why `f60b6a4` itself is not approved.
- **Windows: not supported.** It was never tested on a device. Simulated checks found high-risk text-encoding defects (F13, F14).

## Evidence (denominators)

| Area | Result | Source |
|---|---|---|
| MCP start-up and discovery in Orchestra | 10/10 sessions, `deepseek_ask` exactly once; rediscovery after a real Orchestra restart 1/1 | phase1/test-runs.csv; phase3/restart/ |
| Functional: 7 text formats; 150 K, 250 K and 1,999,000 characters | 10/10 PASS | phase2/test-results.csv |
| Boundary: absolute outside path, traversal ×2, symlink escape, missing file, bad extension, empty task ×2, over-limit file | 9/9 refused before any request; fixtures unchanged. A network-blocked control also passed (Phase 2 total 20/20) | phase2/test-results.csv |
| Phase 2 addendum: two files in one call, no files, invalid UTF-8 bytes, exactly 2,000,000 characters (mock API), unset `DEEPSEEK_VAULT` ×2 | 5/5 PASS; 1 observation (P2-X6: with `DEEPSEEK_VAULT` unset, a call without files is still sent to the API) | phase2/test-results-addendum.csv |
| Orchestra workflow: 10 sequential + 3 concurrent conductor tasks | 13/13 PASS after one retry of tasks 07–10 (18 runs including 5 failed first runs); 0 source sentences in transcripts; no contamination; no lost, duplicate or unrequested files | phase3/test-results.csv |
| Valid real DeepSeek requests, all phases | **64/65** succeeded. Phase 1: 10; Phase 2: 10; Phase 3: 15 workflow + 1 restart; Phase 4: 20 recovery; Phase 5: 6; addendum: 3. The one failure was a transient upstream read (`IncompleteRead(0 bytes read)`), reported as an error. Three more real requests were deliberately invalid (two 401s, one invalid model) and failed as expected | phase1/test-runs.csv, phase3/test-results.csv, phase2–5 spend ledgers |
| Fault injection: 402, 429, 503, timeout, network ×2, dropped reply ×2, empty ×3, malformed ×2, invalid model ×2, max_tokens ×3, cut-off answer, plus a real 401 | 20/20 classified; process alive after each; next valid request succeeded in the same process (19) or after a restart (invalid env key) | phase4/test-results.csv |
| Conductor behaviour on failure: 402, 401, dropped reply, empty answer, cut-off answer, network drop | 6/6 reported the failure; 0 notes written; 0 invented values | phase4/conductor-results.csv |
| Credential exposure (final scan after the last live call) | 0 matches for the key, its last 8 characters, or `Bearer sk-`. Covered 654 project files, 9,391 third-party package files (venvs) and 43/43 session transcripts. No `Authorization` value was logged | final-secret-scan.json (script `harness/final_checks.py`) |
| macOS key routes | Keychain on Apple 3.9.6 PASS; `DEEPSEEK_API_KEY` with `security` unreachable on 3.10.14 and 3.9.6 PASS; the env var takes precedence over the Keychain (P4-01) | phase5/key-route-results.csv |
| macOS install as written (README-only walkthrough by a separate agent, sandbox home with spaces) | Step 4 **FAIL**. markitdown on Apple Python 3.9 **FAIL** (placeholder package). PDF conversion without `markitdown[pdf]` **FAIL**. `contact_sheet.py` works only after an undocumented `pip install pymupdf`. Clone, stdio and the CLI live call PASS | phase5/student-sim/report.md |
| Corrected step 4 in standalone Claude Code (`claude mcp add` with the name before `--env`, local scope, folder with spaces) | `claude mcp list` connected; one `claude -p` tool call exact (P5-K6) | phase5/key-route-results.csv, phase5/raw/cc-route.log |
| Orchestra connector from the student-installed copy (spaces in paths, Apple Python 3.9.6) | `ao connector test` connected, 1 tool; session call exact (P5-K5) | phase5/key-route-results.csv |
| Windows | Not run. Simulated on macOS: the missing-key message names only the macOS `security` command (P5-K3); a Windows ANSI code page makes the server crash or silently mangle Vietnamese task text (P5-K4b–d). Static review: 25 items, 9 OK, 8 RISK, 8 BREAKS | phase5/, phase5/windows-review.md |

## Rule check (test plan section 7)

| Rule | Status |
|---|---|
| PASS needs every supported platform to pass, including Windows | Not met: Windows not tested |
| CONDITIONAL PASS: core macOS path passes; Windows or an optional dependency not supported; label platforms | Met for the code. Labels: macOS only; markitdown needs Python ≥3.10 and `markitdown[pdf]` |
| FAIL: MCP cannot initialize reliably | Not triggered (10/10 in Orchestra, plus every process in Phases 2, 4 and 5) |
| FAIL: tool calls fail intermittently | Not triggered, but disclosed: 1/65 transient upstream network failure, no automatic retry (F1) |
| FAIL: vault boundary can be escaped | Not triggered (4/4 escape attempts refused: absolute outside path, two traversals, symlink) |
| FAIL: credentials leak | Not triggered (final scan: 0 matches) |
| FAIL: outputs silently corrupted | Not triggered on macOS. **Triggered in simulation for Windows** (F13: mangled task text returned with `isError: false`), so Windows stays unsupported |
| FAIL: failures can be mistaken for success | Not triggered (6/6 conductors; `isError` correct in all 20 fault cases; a cut-off answer is flagged with WARNING) |
| A platform is supported only if a student can follow the written instructions without editing source | **Not met as published** (step 4, markitdown, connector ban). The fixes are docs-only, so the code passes and the commit does not |

## Conditions for a release (docs-only; source unchanged)

1. README step 4: put the server name before `--env`. The corrected command passed end-to-end in Claude Code (P5-K6). Issue draft #2.
2. Add an "Agent Orchestra" setup section (`ao connector add deepseek -p <project> --env DEEPSEEK_VAULT=<vault> -- python3 -B <script>`, one connector per project), and reword the SKILL.md connector ban. Issue draft #11.
3. State Python ≥3.10, `pip install 'markitdown[pdf]' pymupdf`, the clone/`cd` step, a quoted vault placeholder, and a verification step. Issue drafts #3, #5, #8–#10.
4. Label the release "macOS only; Windows not supported".

Per test-plan rule 5, the patched docs need a distinct version identifier. Re-test the new commit before announcing:
- Phase 1 (10 attempts).
- The Phase 5 README walkthrough.
- At least one end-to-end session that **loads SKILL.md** on a ≥200 KB file. That has never been tested (see "Not tested").

## Known limitations (disclose with the release)

- No retry on transient network errors. The error text is raw Python (F1, F2).
- The 1,800 s HTTP timeout can block a session for up to 30 minutes (F3; the timeout path was verified with a 15 s test double, and the full wait was not run).
- An invalid `DEEPSEEK_API_KEY` needs a connector restart after fixing (F5).
- The `max_tokens` fallback message asks for a source edit (F4).
- A cut-off answer returns `isError: false` with a WARNING line (F6). Conductors must read the warning; C5 did.
- With no `files`, the server sends the task alone. It does this even when `DEEPSEEK_VAULT` is unset, so "unset refuses every file" does not mean "unset sends nothing" (P2-X2, P2-X6).
- Concurrent DeepSeek calls were serialised by the test's spend gate. Truly simultaneous calls were not tested.

## Not tested

- **SKILL.md end to end.** No session loaded the skill: its 200 KB check, the markitdown/contact-sheet workflow, spot-check pipeline and filing. Every test prompt gave its own steps.
- **`deepseek-v4-pro` against the real API.** Its worst case (393,216 output tokens) cannot pass the strict US$1.00 spend gate. It was seen only through mocks (C4, C5).
- Real Windows; a clean macOS account; a real HTTP 402 (no zero-credit account was approved, so it was simulated); the full 1,800 s timeout; Intel Macs.

## To support Windows later

The static review by a separate reviewer (Antigravity / Gemini 4 Carbon; `phase5/windows-review.md`, 25 items: 9 OK, 8 RISK, 8 BREAKS) concludes that a Windows student can succeed **only with undocumented steps**. Its findings, all simulated on macOS or reasoned from the code:
- Every README step fails verbatim in PowerShell 5.1 and `cmd.exe`.
- `python3` is not on a stock Windows install.
- stdin is decoded with the ANSI code page on Python ≤3.14 (F13, reproduced in P5-K4b–d).
- CLI-mode `print(text)` and `contact_sheet.py`'s `print(name)` crash with `UnicodeEncodeError` when the text, or the `--render` output folder path, contains characters outside cp1258. A Vietnamese profile folder name is an example. In CLI mode this happens after DeepSeek has been paid (F14).
- Accented relative file paths become mojibake and are reported as missing (F14).
- With long paths disabled, a `\\?\C:` prefix can cause a false "outside DEEPSEEK_VAULT" refusal past 260 characters.

Path handling for drive letters, case and UNC looked OK in a `PureWindowsPath` simulation.

To get there:
1. Read stdin and write stdout as UTF-8 (or, as a docs-only mitigation, launch with `python -X utf8 -B ...`, simulated OK).
2. Fix the missing-key message (F12).
3. Write Windows setup instructions.
4. Run Phases 0–5 on a real Windows device.

## Spend

- **DeepSeek, benchmark calls, verified** (conservative peak cache-miss pricing):
  - US$0.29425 in total. Phase 1: US$0.00153 (2,660 in / 606 out tokens). Phases 2–3 with the restart check: US$0.28824. Phase 4: US$0.00320. Phase 5: US$0.00087. Phase 2 addendum: US$0.00042.
  - The first task 07 call (Phase 3) failed with no usage footer. At its expected cost (US$0.0117) the total is US$0.30595; at its worst case (US$0.4983), US$0.79255. Both are under the US$1.00 cap.
  - The Phase 2 ledger started at 0 and did not carry Phase 1; this total adds Phase 1 back.
- **Claude, test sessions on 2026-12-18:** restart check US$0.017, Phase 4 conductors US$0.063, P5-K5 US$0.017, P5-K6 (`claude -p`) US$0.115. Total about US$0.21. Phase 3 (2026-12-17) was about US$0.171.
- **Helper agents:** Sonnet 5.5 student walkthrough US$0.770. Orchestra reports no cost for the DeepSeek V4 Flash helper or the two Antigravity sessions (Google AI Pro plan). Evidence: claude-usage.json.

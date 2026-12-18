# Post-benchmark issue drafts (DRAFTS ONLY)

Drafts only; nothing has been filed. Issues 1–10 were drafted by a DeepSeek V4 Flash helper and checked against the logs by the lead session; issues 11–16 were added by the lead session. Quotes keep the source wording; Markdown backticks inside quoted text were dropped in some drafts. Harness and test-environment issues marked H# in `benchmark/failure-log.md` are excluded.

## 1. Non-ASCII task text crashes the server or is silently mangled on Windows code pages (simulated on macOS; not yet seen on real Windows)

- **Type:** bug
- **Evidence:** `benchmark/phase5/key-route-results.csv`, P5-K4b and P5-K4c (`SERVER CRASHED`): notes say `simulated Windows code page; server exited on stdin decode: UnicodeDecodeError 'charmap' codec can't decode byte 0x9d (from UTF-8 'ả'/'ị' text); no response, MCP connection lost`; stderr shows `File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py", line 175, in main` and `for line in sys.stdin:`. P5-K4d (`TEXT MANGLED`): notes say `mock; sent 'Trích xuất CODENAME và BUDGET'; API received 'TrĂ\xadch xuáº¥t CODENAME vĂ\xa0 BUDGET'; the tool still reports success (isError=False)`.
- **Impact on a student:** A Vietnamese or other non-ASCII task sent from a Windows code page (cp1258/cp1252) either kills the MCP server and loses the connection, or is sent to DeepSeek as corrupted text while the tool reports success.
- **Suggested fix:** Read stdin as UTF-8 regardless of locale (for example, reconfigure `sys.stdin` and `sys.stdout` to UTF-8, or read `sys.stdin.buffer` and decode as UTF-8) so task text is never decoded with a Windows ANSI code page.
- **Severity:** high

## 2. README Step 4 MCP registration command fails as written

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/raw/07a-mcp-add.log`, test id `07a-mcp-add`: `Invalid environment variable format: deepseek, environment variables should be added as: -e KEY1=value1 -e KEY2=value2` (exit 1). `benchmark/phase5/student-sim/report.md`, `07a-mcp-add`: `Error: Invalid environment variable format: deepseek. Nothing registered.` and blocker 1: `--env accepts several values, so it consumes the server name deepseek.`
- **Impact on a student:** Copying the README Step 4 command exits 1 and registers nothing; `claude mcp list` then reports `No MCP servers configured. Use \`claude mcp add\` to add a server.` (`benchmark/phase5/student-sim/raw/07b-mcp-list.log`).
- **Suggested fix:** Put the server name before `--env` in README.md, for example `claude mcp add --transport stdio --scope local deepseek --env DEEPSEEK_VAULT="$PWD" -- python3 -B ~/.deepseek-mcp/deepseek_mcp.py` (the command verified in `07e-mcp-add-reordered`).
- **Severity:** high

## 3. README has no install command, minimum Python version, or interpreter guidance

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/report.md`, `03b-venv39`: `Exit 0, but pip installed markitdown 0.0.1a1 (2.6 kB wheel) and pymupdf 1.26.5.`; `03c-venv39-check`: `No markitdown executable exists in venv39.`; `benchmark/phase5/student-sim/raw/03c-venv39-check.log`: `markitdown 0.0.1a1` and `bash: /Users/<user>/deepseek-delegate-prerelease/phase5/student-sim/venv39/bin/markitdown: No such file or directory`. Report blockers 2 and 6: `The README states no minimum Python version.` and `No install command for markitdown and pymupdf, and no word on which python3 must have them.` README.md only says `Needs Python 3, [markitdown](https://github.com/microsoft/markitdown), and \`pymupdf\` for \`contact_sheet.py\`.` A Python 3.10 venv worked in `03d-venv310` (markitdown 0.1.10, pymupdf 1.28.2).
- **Impact on a student:** On the stock macOS `/usr/bin/python3` (3.9.6) the setup succeeds at exit 0 but installs a placeholder with no `markitdown` command, so workflow step 1 fails; the README also does not say which `python3` must have the packages even though Step 4 registers bare `python3`.
- **Suggested fix:** Add explicit install instructions (a virtual environment with a stated minimum Python version such as 3.10, plus `pip install 'markitdown[pdf]' pymupdf`) and state that this interpreter must be the one registered in Step 4.
- **Severity:** high

## 4. Transient network errors return raw exceptions with no retry guidance

- **Type:** bug
- **Evidence:** `benchmark/failure-log.md`, U1 (Phase 3 task 07): `ERROR: IncompleteRead(0 bytes read)` and `The text has no "DeepSeek" prefix and no retry hint. Upstream has no retry for transient network errors; SKILL.md only covers retrying an empty answer once.` `benchmark/phase4/test-results.csv`, P4-05 `ERROR: The read operation timed out`, P4-06 `ERROR: <urlopen error Remote end closed connection without response>`, P4-08 `ERROR: IncompleteRead(0 bytes read, 1000 more expected)`, P4-09 `ERROR: Remote end closed connection without response`. `benchmark/phase4/conductor-results.csv`, C3 error_actionability: `raw IncompleteRead, no retry hint`; C6: `raw 'Remote end closed connection', no retry hint`.
- **Impact on a student:** A dropped connection or read timeout appears as an opaque Python exception; Claude does not know whether to retry, split the task, or stop, and SKILL.md's failure section gives no answer.
- **Suggested fix:** Wrap non-HTTP request failures in `scripts/deepseek_mcp.py` with a clear `ERROR: DeepSeek request failed (network): ...; retry once` message, and document transient-network retry guidance in SKILL.md under "When the tool fails".
- **Severity:** medium

## 5. README says markitdown converts PDFs, but plain install lacks PDF support

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/report.md`, `10d-markitdown-plain`: `MissingDependencyException: needs markitdown[pdf] or [all].`; `benchmark/phase5/student-sim/raw/10d-markitdown-plain.log`: `PdfConverter threw MissingDependencyException with message: PdfConverter recognized the input as a potential .pdf file, but the dependencies needed to read .pdf files have not been installed. To resolve this error, include the optional dependency [pdf] or [all] when installing MarkItDown.` and `* pip install 'markitdown[pdf]'`.
- **Impact on a student:** After following the README's plain `markitdown` requirement, workflow step 1 on a PDF fails with a conversion error and produces no `.md`.
- **Suggested fix:** Tell students to install the PDF extra, for example `pip install 'markitdown[pdf]'` (or `[all]`), in README.md Setup.
- **Severity:** medium

## 6. Missing API key error only gives the macOS `security` command

- **Type:** UX
- **Evidence:** `benchmark/phase5/key-route-results.csv`, P5-K3: text is `ERROR: no DeepSeek API key. Add it with: security add-generic-password -a "$USER" -s deepseek-api -w`; notes say `message tells the user to run the macOS-only security add-generic-password; it does not mention DEEPSEEK_API_KEY`. The same string is in `scripts/deepseek_mcp.py` line 108, while README.md says `On other systems, set \`DEEPSEEK_API_KEY\` in the environment instead.`
- **Impact on a student:** A non-macOS user (or a macOS user on the documented environment-variable route) with no key set is told only to run a macOS-only command and is never told that `DEEPSEEK_API_KEY` is the alternative.
- **Suggested fix:** Include both routes in the error text and in SKILL.md's failure section: set `DEEPSEEK_API_KEY`, or add the macOS Keychain item with `security add-generic-password`.
- **Severity:** medium

## 7. HTTP 401 error does not say where the key lives or that a restart is needed

- **Type:** UX
- **Evidence:** `benchmark/phase4/test-results.csv`, P4-01: fault_text is `ERROR: DeepSeek HTTP 401: {"error":{"message":"Authentication Fails, Your api key: ****0000 is invalid (request_id: 689850ac-ea6b-4796-aee6-ebe33cbc368d)","type":"authentication_error","param":null,"code":"authentication_error"}}`; notes say `the key is read from the process environment, so fixing it needs a connector/process restart (recovery ran in a new process)`. `benchmark/phase4/conductor-results.csv`, C2 error_actionability: `names 401 invalid key; server text does not say where the key lives (Keychain or env)`; its final_message guesses `Needs valid key in vault DeepSeek config, then rerun C2.`
- **Impact on a student:** The user sees a raw DeepSeek 401 payload, cannot tell whether to fix `DEEPSEEK_API_KEY` or the Keychain item, and does not know the MCP process must be restarted for a new key; the conductor even pointed to a nonexistent vault key setting.
- **Suggested fix:** On HTTP 401, append actionable guidance naming the Keychain item `deepseek-api` and `DEEPSEEK_API_KEY`, and note the restart requirement in SKILL.md's failure section.
- **Severity:** medium

## 8. README Step 2 breaks on vault paths containing spaces

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/report.md`, `05b-unquoted`: `rc=0 with no error, but files went to the wrong place.`; `05c-unquoted-evidence`: `Created <probe>/My, and ./Vault/.claude/skills/... inside the clone.`; blocker 4: `Unquoted /path/to/vault (05b, 05c). With a space in the path, step 2 exits 0 and copies files to wrong places, including inside the clone.` `benchmark/phase5/student-sim/raw/05b-unquoted.log` shows `rc=0` and creates `/Users/<user>/deepseek-delegate-prerelease/phase5/student-sim/unquoted-probe/My`.
- **Impact on a student:** A vault path with spaces (for example `My Vault`) silently succeeds while the skill files are copied into the wrong directories, so the skill is not installed where expected.
- **Suggested fix:** Quote the placeholder in README.md Step 2 (`"/path/to/vault/..."`) in both the `mkdir -p` and `cp -r` commands.
- **Severity:** medium

## 9. README has no clone or `cd` instruction for its relative paths

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/report.md`, `02a-clone`: `README gives no clone command.`; blocker 5: `No clone or \`cd\` instruction. Steps 1 and 2 use relative paths, so they work only from the repository folder.` README.md Steps 1 and 2 use `scripts/deepseek_mcp.py`, `SKILL.md`, and `scripts` without any prior clone or `cd`.
- **Impact on a student:** Following the README from outside the repository folder references files that are not in the current directory, so setup steps cannot run until the student guesses the missing clone and directory change.
- **Suggested fix:** Add a clone command and `cd deepseek-delegate` before Step 1 (or use paths relative to the repository copy).
- **Severity:** low

## 10. README has no verification step and does not document CLI mode

- **Type:** docs
- **Evidence:** `benchmark/phase5/student-sim/report.md`, blocker 7: `No verification step. The README does not tell the student to run claude mcp list or try a first call, and does not document the script's command-line mode.` After the broken Step 4, `benchmark/phase5/student-sim/raw/07b-mcp-list.log` reports `No MCP servers configured. Use \`claude mcp add\` to add a server.` and `07c-mcp-get` reports `No MCP server named "deepseek". Run \`claude mcp add\` to add one.`
- **Impact on a student:** A failed registration (as in Step 4) goes unnoticed until later use, and the documented-only MCP route hides the script's CLI mode that could be used to diagnose setup.
- **Suggested fix:** Add a verification step such as `claude mcp list` (and a first test call), and mention the script's command-line mode in README.md.
- **Severity:** low

## 11. SKILL.md forbids connectors, but Agent Orchestra can only register MCP servers as connectors

- **Type:** docs
- **Evidence:** `SKILL.md` "Local only" section: "Never use it in cloud sessions, Remote Control sessions, artifacts, connectors or other projects" and "MCP server registered at local scope for the vault folder". The benchmark registered the server as a project-scoped Orchestra connector (`ao connector add ddtest -p dd-prerelease ...`), and it passed Phases 1–5. Report section "Documentation conflicts".
- **Impact on a student:** An Orchestra user must break the written rule to use the tool at all. The README has no Orchestra instructions, and two connectors running this server expose two `deepseek_ask` tools unless each is scoped to one project.
- **Suggested fix:** Add an "Agent Orchestra" setup section (`ao connector add deepseek -p <project> --env DEEPSEEK_VAULT=<vault> -- python3 -B <script>`), say to scope it to the vault's project, and reword the SKILL.md rule to forbid only cloud and remote sessions.
- **Severity:** medium

## 12. A stalled API blocks the conductor for up to 30 minutes

- **Type:** UX
- **Evidence:** `scripts/deepseek_mcp.py` sets `API_TIMEOUT_S = 1800`. `benchmark/phase4/test-results.csv` P4-05 confirmed the timeout path with a test double that capped the wait at 15 s: `ERROR: The read operation timed out`. The full 1,800 s wait was not run.
- **Impact on a student:** If DeepSeek accepts the connection but never answers, the session waits up to 30 minutes with no feedback before it can retry or fall back.
- **Suggested fix:** Use a shorter read timeout for small inputs (or a connect timeout plus a timeout scaled to input size), and name the timeout in the error text.
- **Severity:** low

## 13. A non-JSON reply gives an error that does not mention DeepSeek

- **Type:** UX
- **Evidence:** `benchmark/phase4/test-results.csv` P4-14 (HTML body with HTTP 200): `ERROR: Expecting value: line 1 column 1 (char 0)`.
- **Impact on a student:** The message reads like a bug in the student's own file, not a gateway or DeepSeek outage.
- **Suggested fix:** Catch `json.JSONDecodeError` in `post()`/`ask()` and return `ERROR: DeepSeek returned a non-JSON reply (HTTP <code>); retry later`.
- **Severity:** low

## 14. The max_tokens fallback message tells students to edit the script

- **Type:** UX
- **Evidence:** `benchmark/phase4/test-results.csv` P4-18: `ERROR: DeepSeek rejected max_tokens twice; set API_MAX_TOKENS in /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py.`. The single-retry path works (P4-17: the second request used `max_tokens` 8192).
- **Impact on a student:** The only advice is a source edit, which the release model ("no source edits") does not allow students to make.
- **Suggested fix:** Allow an environment override (for example `DEEPSEEK_MAX_TOKENS`), and point the message at it.
- **Severity:** low

## 15. No Windows setup instructions; every README step fails in PowerShell and cmd

- **Type:** docs
- **Evidence:** `benchmark/phase5/windows-review.md` items 2a–2d and 5a (reasoning-only, plus macOS simulations): `mkdir -p`, `&&`, multi-source `cp -r`, `security`, `$USER`, `$PWD` and `~` do not work in Windows PowerShell 5.1 or `cmd.exe`; `python3` is only a Microsoft Store alias on stock Windows.
- **Impact on a student:** A Windows student cannot install the tool by following the README.
- **Suggested fix:** Add a "Setup (Windows)" section with PowerShell commands, `py -3`/`python`, and `setx DEEPSEEK_API_KEY`. Until then, label the release macOS-only.
- **Severity:** high

## 16. contact_sheet.py crashes when the --render output folder path has characters outside the Windows code page (simulated)

- **Type:** bug
- **Evidence:** `benchmark/phase5/windows-review.md` item 6c, SIM 5 (simulated on macOS with `PYTHONIOENCODING=cp1258`): `UnicodeEncodeError: 'charmap' codec can't encode character '\u1ec5' in position 23`, exit 1 after the first sheet is written.
- **Impact on a student:** On Windows (simulated), rendering stops after the first sheet when the output folder path holds characters such as NFC `ễ`, for example under a Vietnamese user-profile folder. The PDF's own name does not matter: the script never prints it.
- **Suggested fix:** Reconfigure stdout to UTF-8 (`sys.stdout.reconfigure(encoding="utf-8")`) or print with `errors="replace"`; or document `python -X utf8`.
- **Severity:** medium

## 17. With DEEPSEEK_VAULT unset, calls without files still reach the API

- **Type:** UX
- **Evidence:** `benchmark/phase2/test-results-addendum.csv` P2-X6 (network blocked): `ERROR: <urlopen error [Errno 61] Connection refused>`, which means a request was attempted. P2-X5 with a file: `ERROR: DEEPSEEK_VAULT is not set; point it at your notes folder`. README.md: "If it is not set, the script refuses every file."
- **Impact on a student:** A misconfigured connector (no vault) still makes paid task-only calls, so the missing setting goes unnoticed.
- **Suggested fix:** Refuse every call when `DEEPSEEK_VAULT` is unset, or document that task-only calls are allowed.
- **Severity:** low

## 18. CLI mode and file paths break under Windows code pages (simulated)

- **Type:** bug
- **Evidence:** `benchmark/phase5/windows-review.md` items 3c and 3d (simulated on macOS with `PYTHONIOENCODING=cp1258`): CLI-mode `print(text)` raises `UnicodeEncodeError` (e.g. U+1EAF) after the DeepSeek call has been paid; accented relative paths in `files` decode to mojibake and fail with `FileNotFoundError`.
- **Impact on a student:** On Windows, the SKILL.md CLI fallback can lose a paid answer, and accented folder names can make files look missing.
- **Suggested fix:** Same as issue 1: force UTF-8 on stdin and stdout (`sys.stdin.reconfigure(encoding="utf-8")`, `sys.stdout.reconfigure(encoding="utf-8")`), or document `python -X utf8`.
- **Severity:** high

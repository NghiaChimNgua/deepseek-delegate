# Phase 5: student simulation of README "Setup (macOS)"

Commit f60b6a4ed7ee99c80c817d200130af1a88244144. Claude Code 2.1.352, macOS (Darwin 25.0.0). Date 2026-12-18.

**Verdict:** the README does not work as written. Step 4 fails, and the two listed packages do not give a working PDF conversion. The server itself and `contact_sheet.py` work.

`$SB` = `phase5/student-sim`, `$SH` = `$SB/Student Home`, vault = `$SH/My Vault`. Full commands and output are in `raw/<id>.log`.

## Steps

| id | command | exit | seconds | result | note |
|---|---|---|---|---|---|
| 01-sandbox | `mkdir vault folders; cp fixture` | 0 | 0.0 | PASS | Sandbox and vault (path has two spaces) created. |
| 02a-clone | `git clone <upstream> "$SH/Code/deepseek-delegate"` | 0 | 1.4 | PASS | README gives no clone command. |
| 02b-head | `default branch and HEAD` | 0 | 1.0 | PASS | Default branch main. HEAD f60b6a4ed7ee99c80c817d200130af1a88244144, the expected commit. |
| 02c-hashes | `shasum -a 256 -c repo-file-hashes.sha256` | 0 | 0.1 | PASS | 6 of 6 files OK; git ls-files lists the same 6. |
| 03a-python | `which python3; python3 --version` | 0 | 1.2 | FRICTION | Shell python3 is pyenv 3.10.14 (also with HOME=$SH). /usr/bin/python3 is 3.9.6. markitdown and claude already exist in the real user's ~/.local/bin. |
| 03b-venv39 | `venv39; pip install markitdown pymupdf` | 0 | 4.7 | FAIL | Exit 0, but pip installed markitdown 0.0.1a1 (2.6 kB wheel) and pymupdf 1.26.5. |
| 03c-venv39-check | `venv39/bin/markitdown --version` | 127 | 1.6 | FAIL | No markitdown executable exists in venv39. |
| 03d-venv310 | `venv310; pip install markitdown pymupdf` | 0 | 16.7 | PASS | markitdown 0.1.10, pymupdf 1.28.2, magika 1.0.3, onnxruntime 1.23.2. |
| 04-step1 | `README step 1, HOME=$SH` | 0 | 0.0 | PASS | ~/.deepseek-mcp/deepseek_mcp.py created. |
| 05a-step2 | `README step 2, vault path quoted` | 0 | 0.0 | PASS | SKILL.md and both scripts copied into the vault. |
| 05b-unquoted | `step 2 with the spaced path left unquoted (throwaway vault)` | 0 | 0.0 | FRICTION | rc=0 with no error, but files went to the wrong place. |
| 05c-unquoted-evidence | `list what 05b created` | 0 | 0.0 | FRICTION | Created <probe>/My, and ./Vault/.claude/skills/... inside the clone. |
| 05d-unquoted-cleanup | `rm -r ./Vault in the clone` | 0 | 0.0 | PASS | Removed only the untracked folder made by 05b. |
| 06-step3-check | `security find-generic-password -s deepseek-api (no -w)` | 0 | 0.0 | PASS | Step 3 skipped by rule. Exit 0 with real HOME, 44 with HOME=$SH. |
| 07a-mcp-add | `README step 4 verbatim` | 1 | 0.5 | FAIL | Error: Invalid environment variable format: deepseek. Nothing registered. |
| 07b-mcp-list | `claude mcp list` | 0 | 0.5 | FAIL | No MCP servers configured. |
| 07c-mcp-get | `claude mcp get deepseek` | 1 | 0.4 | FAIL | No MCP server named "deepseek". |
| 07d-help | `claude --version; claude mcp add --help` | 0 | 0.1 | PASS | 2.1.352. Help shows -e, --env <env...> (takes several values). |
| 07e-mcp-add-reordered | `NOT README: name moved before --env` | 0 | 0.4 | PASS | Registered in $SH/.claude.json, local scope for the vault. |
| 07f-mcp-list | `claude mcp list (after 07e)` | 0 | 0.7 | PASS | Connected. No login prompt under the fake HOME. |
| 07g-mcp-get | `claude mcp get deepseek (after 07e)` | 0 | 0.6 | PASS | Command is bare python3; DEEPSEEK_VAULT is the full spaced path. |
| 08a-stdio39 | `stdio check, /usr/bin/python3` | 0 | 0.1 | PASS | init ok; tools = [deepseek_ask] (once); ping ok; exit 0 after stdin close; stderr empty. |
| 08b-stdio310 | `stdio check, pyenv 3.10.14` | 0 | 0.1 | PASS | Same as 08a. |
| 08c-nokey-message | `extra: CLI with HOME=$SH (no API request)` | 1 | 0.5 | FRICTION | "no DeepSeek API key" although the item exists in the real login Keychain. Caused by the HOME override. |
| 09-live | `one live CLI call, real HOME, /usr/bin/python3` | 0 | 0.8 | PASS | First line CODENAME=BLUE-HERON-7; BUDGET=48213 (exact). Footer: deepseek-flash, in 266 / out 46 tokens (reasoning 27), finish stop. |
| 10a-mkpdf | `make 3-page synthetic PDF` | 0 | 0.1 | PASS | Text page, 48 vector rectangles, blank page. |
| 10b-report | `contact_sheet.py test3.pdf` | 0 | 0.1 | PASS | Page 2: little or no text, many drawings. Page 3: little or no text. 2 of 3 need eyes. |
| 10c-render | `contact_sheet.py --render sheets` | 0 | 0.1 | PASS | sheets/sheet_p002-p003.png; rectangles visible. |
| 10d-markitdown-plain | `markitdown test3.pdf (plain install, 3.10)` | 1 | 0.3 | FAIL | MissingDependencyException: needs markitdown[pdf] or [all]. |
| 10e-markitdown-pdfextra | `NOT README: pip install 'markitdown[pdf]'; convert` | 0 | 4.5 | PASS | test3.md, 116 bytes, holds page 1 text. |
| 10f-system-python-pymupdf | `/usr/bin/python3 contact_sheet.py` | 0 | 0.2 | PASS | Works here only because pymupdf is already in the real user's site-packages (see 10g). |
| 10g-pymupdf-origin | `where /usr/bin/python3 finds pymupdf` | 0 | 0.1 | PASS | ~/Library/Python/3.9, pre-existing. |
| 11a-clone | `git status --porcelain --ignored; HEAD; hashes` | 0 | 0.1 | PASS | Status empty, HEAD unchanged, 6 of 6 OK. |
| 11b-keyscan | `grep -rIl "sk-" OUT SB` | 0 | 0.0 | PASS | Count 1: the scan's own log, which holds the search pattern. 0 files hold a key-shaped string. |

## Student friction

Blockers:

1. **Step 4 fails as written** (07a). `--env` accepts several values, so it consumes the server name `deepseek`. A command that registered and connected (07e): `claude mcp add --transport stdio --scope local deepseek --env DEEPSEEK_VAULT="$PWD" -- python3 -B ~/.deepseek-mcp/deepseek_mcp.py`
2. **markitdown on the system Python 3.9** (03b, 03c). `pip install` reports success but installs the 0.0.1a1 placeholder, with no `markitdown` command. The README states no minimum Python version.
3. **markitdown cannot read PDFs with a plain install** (10d). The README should say `pip install 'markitdown[pdf]'` (or `[all]`).

Traps and missing knowledge:

4. **Unquoted `/path/to/vault`** (05b, 05c). With a space in the path, step 2 exits 0 and copies files to wrong places, including inside the clone. The README should quote the placeholder. This test ran the substitution through `eval` to reproduce what a student would type.
5. **No clone or `cd` instruction.** Steps 1 and 2 use relative paths, so they work only from the repository folder.
6. **No install command** for `markitdown` and `pymupdf`, and no word on which `python3` must have them. This machine has three or more `python3` installs; step 4 registers bare `python3`, resolved when the server starts.
7. **No verification step.** The README does not tell the student to run `claude mcp list` or try a first call, and does not document the script's command-line mode.
8. **"no DeepSeek API key" can mislead** (08c). It appears when the Keychain lookup fails for another reason (here, an overridden HOME). This is mainly a test-harness condition.

## Changes outside the README

- 07e and 10e are diagnostic fixes, run so that later steps could be checked.
- 05b wrote an untracked `Vault/` folder into the clone. 05d removed it. No tracked file changed.

## Not tested

- README step 3 (saving the key): skipped by rule; only the item's existence was checked.
- Using the skill or the `deepseek_ask` tool inside a Claude Code session. Under the fake HOME this would need a new login.
- A live call through the MCP `tools/call` route. The one live call used CLI mode.
- A clean Mac (no Command Line Tools, Homebrew or pyenv). The real user's packages and tools were partly visible.
- The non-macOS `DEEPSEEK_API_KEY` route, `deepseek-v4-pro`, large files, and real lecture PDFs.

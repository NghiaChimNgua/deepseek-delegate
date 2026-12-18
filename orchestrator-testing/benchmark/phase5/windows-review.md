# Phase 5: Windows compatibility review (`deepseek-delegate` @ `f60b6a4`)

Reviewed upstream commit `f60b6a4ed7ee99c80c817d200130af1a88244144` on macOS (Darwin, Python 3.9.6 and 3.10.14, Claude Code 2.1.352) via static inspection of `README.md`, `SKILL.md`, `scripts/deepseek_mcp.py`, and `scripts/contact_sheet.py` plus network-blocked local simulations (`https_proxy=http://127.0.0.1:9`, `HTTPS_PROXY=http://127.0.0.1:9`, `DEEPSEEK_API_KEY` unset).

## Verdict

**Only with undocumented steps** (no, if a Windows student follows the written instructions as-is). Every step of `README.md` fails verbatim in Windows PowerShell 5.1 and `cmd.exe`: `mkdir -p`, `&&`, multi-source `cp -r`, `$USER`, and `security` either fail outright or create wrong folders; `claude mcp add` rejects `deepseek` after variadic `--env`; neither `cmd.exe` nor PowerShell expands `~` when passing `~/.deepseek-mcp/deepseek_mcp.py` to `claude`, causing CPython to exit immediately with `[Errno 2] No such file or directory`; `python3` on a standard `python.org` Windows install invokes the Microsoft Store App Execution Alias stub (exit code 9009) rather than `python.exe`; plain `pip install markitdown` lacks `[pdf]` support; and on Python 3.10–3.14, Windows pipes default `sys.stdin` and `sys.stdout` to the legacy ANSI code page (`cp1252` or Vietnamese `cp1258`), crashing `deepseek_mcp.py` with an uncaught `UnicodeDecodeError` or silently corrupting non-ASCII tasks and filenames. However, neither `deepseek_mcp.py` nor `contact_sheet.py` imports POSIX-only modules, so **no Python source edits are strictly required** if the student performs undocumented steps: installing Python 3.10+ with `pip install "markitdown[pdf]" pymupdf`, ensuring `python3` resolves to real Python (via Microsoft Store Python or disabling the Store alias and shimming `python3.exe`) so `SKILL.md`'s hardcoded `python3` works, copying files with Windows commands, persisting `DEEPSEEK_API_KEY` and `PYTHONUTF8=1` in Windows User environment variables, registering the MCP server with `deepseek` placed before `--env`, `-X utf8`, and an expanded path (`"$HOME\.deepseek-mcp\deepseek_mcp.py"`), keeping vault paths under 260 characters (or enabling Windows `LongPathsEnabled`), and running Claude Code with Git for Windows so `SKILL.md`'s `/usr/bin/grep`, `wc`, `cut`, `head`, and `sed` exist.

## Review checklist

| Item | Verdict | Lines | Evidence type | Detail |
|---|---|---|---|---|
| **1a.** API key lookup with `DEEPSEEK_API_KEY` set | `OK` | `deepseek_mcp.py:74-77` | `reasoning-only` | `os.environ.get("DEEPSEEK_API_KEY", "").strip()` runs first and returns immediately without spawning `security`. Caveat: `README.md:36` says to set `DEEPSEEK_API_KEY` in the environment without warning that PowerShell `$env:DEEPSEEK_API_KEY=...` is session-only (not inherited by GUI apps or later terminals) or that `cmd.exe` `set DEEPSEEK_API_KEY="..."` embeds literal quotes not stripped by `.strip()`. |
| **1b.** API key lookup without `DEEPSEEK_API_KEY` (missing `security` binary) | `OK` | `deepseek_mcp.py:78-85` | `simulated (simulated on macOS)` | With `/usr/bin` excluded from `PATH` so `security` does not exist, `FileNotFoundError` is caught cleanly by `except Exception: return ""` on both Python 3.9.6 and 3.10.14; the MCP server stays alive and answers subsequent `ping` requests (`SIM 1B`). |
| **1c.** Missing-key error message & `SKILL.md` remediation text | `RISK` | `deepseek_mcp.py:106-108`, `SKILL.md:61,83` | `simulated (simulated on macOS)` | Returns `ERROR: no DeepSeek API key. Add it with: security add-generic-password -a "$USER" -s deepseek-api -w` (`SIM 1A`, `SIM 1B`), and `SKILL.md:83` tells Claude to instruct the user to run that command in the macOS Terminal app, never mentioning `DEEPSEEK_API_KEY`. Misdirects Windows users whenever their env var is unset or not inherited. |
| **2a.** Install Step 1 & Step 2 shell syntax (`mkdir -p`, `&&`, `cp -r`, unquoted vault path) | `BREAKS` | `README.md:13,20,26-27` | `reasoning-only` | No Windows setup section exists (`Setup (macOS)` only). In stock Windows PowerShell 5.1, `&&` is a syntax error, `mkdir -p <dir>` binds `-p` to `-Path` and fails on `<dir>` as an unknown positional parameter, and `cp -r SKILL.md scripts <dest>` fails because `Copy-Item` requires comma-separated multiple sources (`SKILL.md, scripts`). In `cmd.exe`, `cp` does not exist, `mkdir -p` creates a literal `-p` folder, and `~` creates a literal `~` folder. Unquoted `/path/to/vault` also breaks on spaces (`OneDrive`, `My Vault`). |
| **2b.** Install Step 3 (`security`, `$USER`, env persistence) | `BREAKS` | `README.md:33,36`, `SKILL.md:61,83` | `reasoning-only` | `security` does not exist on Windows and `$USER` is unset (`%USERNAME%` in `cmd`, `$env:USERNAME` in PowerShell). `README.md:36` mentions `DEEPSEEK_API_KEY` without giving a persistent Windows command (`[Environment]::SetEnvironmentVariable(..., "User")` or `setx`). |
| **2c.** Install Step 4 (`claude mcp add` `--env` order & CPython literal `~` script argument) | `BREAKS` | `README.md:41` | `simulated (simulated on macOS)` | Variadic `--env` before `deepseek` fails CLI parsing (`Invalid environment variable format: deepseek`, `SIM 2B`). Even after reordering, passing an unexpanded `'~/.deepseek-mcp/deepseek_mcp.py'` directly to CPython fails immediately with exit code 2 (`can't open file '.../~/.deepseek-mcp/deepseek_mcp.py': [Errno 2]`, `SIM 2A`), because CPython does not expand `~` in `argv`. |
| **2d.** Install Step 4 (`$PWD` and `~` non-expansion in `cmd.exe` and PowerShell) | `BREAKS` | `README.md:41` | `reasoning-only` | In `cmd.exe`, `"$PWD"` is passed as literal `$PWD` (instead of `%CD%`), pointing `DEEPSEEK_VAULT` at a nonexistent `$PWD` subfolder. In **both** `cmd.exe` and PowerShell, `~` in `~/.deepseek-mcp/deepseek_mcp.py` is not expanded when passed as an argument to external native executable `claude.exe`, recording literal `~/.deepseek-mcp/deepseek_mcp.py` in `.claude.json` and triggering `2c` on every launch. |
| **2e.** `SKILL.md` "Local only" & workflow shell utilities (`wc -c`, `ls`, `/usr/bin/grep`, `cut`, `head`, `sed`) | `RISK` | `SKILL.md:3,19,41,49,61,72,78` | `reasoning-only` | `SKILL.md:61` hardcodes macOS Keychain and `~/.deepseek-mcp/deepseek_mcp.py`, and `SKILL.md:19,41,78` invoke `wc -c`, `ls`, `/usr/bin/grep`, `cut`, `head`, and `sed`. Works when Claude Code's `Bash` tool runs inside Git for Windows (MSYS2 provides `/usr/bin/grep`, `wc`, `cut`, `head`, `sed`), but fails in any PowerShell- or `cmd.exe`-backed harness. |
| **3a.** Text-mode `stdout` CRLF (`\r\n`) emission on Windows pipes | `RISK` | `deepseek_mcp.py:170-171` | `reasoning-only` | Windows CPython opens `sys.stdout` in text mode (`newline=None`), translating `"\n"` in `sys.stdout.write(... + "\n")` into `"\r\n"` because `newline="\n"` is not configured; strict LF-only MCP transport parsers could reject `\r`. |
| **3b.** JSON-RPC parsing of `\r\n`-delimited `stdout` frames | `OK` | `deepseek_mcp.py:170-171` | `simulated (simulated on macOS)` | Simulated via `io.TextIOWrapper(..., newline="\r\n")` (`SIM 3F`): `json.dumps` escapes internal newlines so no embedded `\n` occurs, and trailing `\r` before `\n` is valid RFC 8259 §2 JSON whitespace, parsing cleanly under `json.loads` / `JSON.parse`. |
| **3c.** `stdin` decoding under Windows ANSI code pages (`cp1252`, `cp1258`) on Python < 3.15 | `BREAKS` | `deepseek_mcp.py:175,180` | `simulated (simulated on macOS)` | Simulated with `PYTHONIOENCODING=cp1252` (`SIM 3A`) and Vietnamese `PYTHONIOENCODING=cp1258` (`SIM 3B`): UTF-8 bytes from MCP clients that are undefined in the code page (`0x90` in `Đ`, `0x81` in `Á`, `0x9d` in `ờ`) trigger an **uncaught `UnicodeDecodeError`** at `for line in sys.stdin:` (line 175), terminating the server (`exit=1`). When all UTF-8 bytes happen to map (`"Tóm tắt & Résumé"`, `.fulltext/Économie/résumé.md`, `SIM 3C`), `stdin` silently corrupts task text into mojibake and makes `load_file()` fail with `FileNotFoundError`. |
| **3d.** `json.dumps` `ensure_ascii=True` on MCP `stdout` vs `print()` in CLI mode | `RISK` | `deepseek_mcp.py:157,170,222` | `simulated (simulated on macOS)` | In MCP mode (`reply()`, line 170) and `post()` (line 157), `json.dumps` defaults to `ensure_ascii=True`, emitting pure 7-bit ASCII `\uXXXX` escapes that succeed on `cp1252`/`cp1258` `stdout` (`SIM 3D`). In CLI fallback mode (`SKILL.md:49`, `deepseek_mcp.py:222`), `print(text)` writes raw Unicode and crashes with `UnicodeEncodeError` on piped `cp1258`/`cp1252` `stdout` (e.g., precomposed NFC Vietnamese `ắ` `\u1eaf` or `α ≤ β`, `SIM 3D`) *after* spending DeepSeek API tokens. |
| **3e.** `-X utf8` / `PYTHONUTF8=1` UTF-8 Mode override on Python < 3.15 | `OK` | `deepseek_mcp.py:170,175,222` | `simulated (simulated on macOS)` | Launching with `-X utf8` (`SIM 3E`) forces `utf8_mode=1` and `stdin.encoding='utf-8'`, cleanly processing Vietnamese and math JSON-RPC streams without editing `deepseek_mcp.py`. |
| **3f.** Python 3.15 default UTF-8 mode (PEP 686) on Windows | `OK` | `deepseek_mcp.py:170,175,222` | `reasoning-only` | Python 3.15 enables PEP 686 UTF-8 Mode by default on Windows pipes, eliminating `3c` and `3d` without extra flags; Python 3.10–3.14 on Windows still defaults to `utf8_mode=0` (ANSI code page) on pipes. |
| **4a.** Drive letters, case-insensitive paths, UNC case-insensitivity, and backslash relative paths | `OK` | `deepseek_mcp.py:25,91-96,102` | `simulated (simulated on macOS)` | `PureWindowsPath` matrix (`SIM 4A`) confirms case-differing drive/folder paths (`c:\...\my vault\...` vs `C:\...\My Vault`), UNC shares (`\\FILESERVER\SHARE\...`), backslash relative paths (`.fulltext\econ 101\ch1.md`), forward-slash relative paths, and same-drive `C:notes.md` all satisfy `VAULT in path.parents` and `.relative_to(VAULT)`; cross-drive paths (`D:\...`, `D:notes.md`) are refused. |
| **4b.** `PureWindowsPath` `\\?\C:` prefix mismatch, MSYS2 `/c/...`, quoted `cmd` paths, spaced paths, symlinks, and WSL backslashes | `RISK` | `deepseek_mcp.py:25,91-99` | `simulated (simulated on macOS)` | `SIM 4A` shows `PureWindowsPath(r"\\?\C:\...\ch1.md")` (`drive='\\\\?\\C:'`) is **not** in `.parents` of `PureWindowsPath(r"C:\...\My Vault")` (`drive='C:'`), and both MSYS2 `/c/Users/...` and `cmd`-quoted `"C:\..."` report `is_absolute() == False`. `SIM 4B` confirms spaced OneDrive-style folders and symlink escape refusal work, whereas POSIX/WSL (`PosixPath`) treats `\` in `.fulltext\...` literally (`FileNotFoundError`). |
| **4c.** Win32 `GetFinalPathNameByHandleW` (`MAX_PATH`, NTFS junctions, mapped drives, OneDrive Files On-Demand) | `RISK` | `deepseek_mcp.py:25,94-99` | `reasoning-only` | On Windows with `LongPathsEnabled=0`, `ntpath.realpath()` retains `\\?\` once a path reaches 260 chars, triggering `4b`'s false refusal when `VAULT < 260` chars and `.fulltext/... >= 260` chars (common in OneDrive university paths). `resolve()` resolves NTFS junctions (`mklink /J`), blocks during OneDrive cloud hydration (or raises `OSError` offline), and can canonicalize mapped drives (`Z:\`) to `\\?\UNC\...` (mismatching unresolvable `Z:\` paths). |
| **5a.** `python3` executable lookup on stock Windows (Microsoft Store alias) | `BREAKS` | `README.md:41`, `SKILL.md:49,72`, `deepseek_mcp.py:1`, `contact_sheet.py:1` | `reasoning-only` | Standard `python.org` Windows installers install `python.exe` and `py.exe`, **not `python3.exe`**. Stock Windows 10/11 places a stub `%LOCALAPPDATA%\Microsoft\WindowsApps\python3.exe` on `PATH` that exits with code `9009` (`Python was not found...`) or opens the Microsoft Store unless Store Python is installed or the alias is disabled and shimmed. Both `claude mcp add` and `SKILL.md` hardcode `python3`. |
| **5b.** `-B` bytecode flag and clean EOF exit on closed `stdin` | `OK` | `README.md:41`, `SKILL.md:49`, `deepseek_mcp.py:175` | `simulated (simulated on macOS)` | `-B` (`sys.dont_write_bytecode`) and clean exit (`exit=0`) when `stdin` closes work identically on Python 3.9.6 and 3.10.14 (`SIM 1B`). |
| **5c.** Windows child process termination during 30-minute `urlopen` | `OK` | `deepseek_mcp.py:35,160` | `reasoning-only` | Windows MCP hosts terminate direct child `python.exe` via `TerminateProcess`, cleanly aborting an in-flight `urlopen(timeout=1800)` request without needing POSIX `SIGTERM`. |
| **6a.** `contact_sheet.py` PDF scanning, PNG sheet rendering on spaced paths, and missing-package check | `OK` | `contact_sheet.py:18,62,78-90` | `simulated (simulated on macOS)` | Renders 2×2 PNG contact sheets accurately on spaced paths when `pymupdf` is installed, and fails predictably with `ModuleNotFoundError` on clean Python 3.9 (`-s`) without `pymupdf` (`SIM 5`). |
| **6b.** `pymupdf` Windows wheel coverage & `SKILL.md` `python3` invocation | `RISK` | `README.md:15`, `SKILL.md:72`, `contact_sheet.py:18` | `reasoning-only` | PyMuPDF publishes prebuilt `win_amd64` wheels, but `SKILL.md:72` invokes `python3` (`5a`), `README.md` omits `pip` and interpreter-matching guidance, and `win_arm64` (Snapdragon Copilot+ PCs) or brand-new Python minors risk missing wheels and failing MSVC source builds. |
| **6c.** `contact_sheet.py` `print(name)` mid-loop crash under Windows ANSI code pages (`cp1258`, `cp1252`) | `BREAKS` | `contact_sheet.py:80-91` | `simulated (simulated on macOS)` | `print(name)` sits inside the 4-page render loop (line 91). Under piped `PYTHONIOENCODING=cp1258` with `--render "/tmp/agy-winreview/Nguyễn Nghĩa/sheets"` on a 6-page PDF (`SIM 5`), sheet 1 (`sheet_p001-p004.png`) is written, then `print(name)` crashes with `UnicodeEncodeError` on NFC `ễ` (`\u1ec5`), **aborting before sheet 2 (`sheet_p005-p006.png`) is rendered**. |
| **7a.** `markitdown` missing `[pdf]` extra, Python >= 3.10 floor, `Scripts\` PATH, and `onnxruntime` VC++ DLLs | `BREAKS` | `README.md:15`, `SKILL.md:71` | `reasoning-only` | `README.md:15` names `markitdown` with no `pip` command or Python floor: plain `pip install markitdown` lacks PDF dependencies (`MissingDependencyException` without `markitdown[pdf]`, corroborated on macOS in `student-sim` `10d`), Python 3.9 gets broken `0.0.1a1` (`student-sim` `03b-03c`), Windows user installs (`%APPDATA%\Python\Python3XX\Scripts`) are not on `PATH` by default, and transitive `onnxruntime` requires Microsoft VC++ 2019/2022 Redistributable DLLs (`msvcp140.dll` / `vcruntime140_1.dll`). |
| **7b.** Hidden Windows Explorer metadata files in `raw/` (`desktop.ini`, `Thumbs.db`) | `RISK` | `SKILL.md:39,71` | `reasoning-only` | `SKILL.md:39` tells Claude when `$ARGUMENTS` is empty to `"Process every file in raw/ (ignore .DS_Store, ~$*)"`. Windows folders often contain `desktop.ini` and `Thumbs.db`; `deepseek_mcp.py:29` refuses `.ini`/`.db`, but Step 1 (`markitdown`) runs first and may attempt unwanted conversions. |

---

## Exact simulations run (all simulated on macOS)

All simulations ran on macOS with `DEEPSEEK_API_KEY` unset, network blocked via `https_proxy=http://127.0.0.1:9` and `HTTPS_PROXY=http://127.0.0.1:9`, `HOME=/tmp/agy-winreview/fakehome`, and scratch files confined to `/tmp/agy-winreview/`. The upstream repository clone was never modified.

### Setup & SIM 1 (simulated on macOS): Missing `security` binary (`PATH` without `/usr/bin`) and Python 3.10.14 vs 3.9.6

**Command:**
```bash
rm -rf /tmp/agy-winreview && mkdir -p /tmp/agy-winreview/bin310 /tmp/agy-winreview/bin39 /tmp/agy-winreview/fakehome/.deepseek-mcp "/tmp/agy-winreview/OneDrive - Test University/My Vault/.fulltext/Économie" "/tmp/agy-winreview/OneDrive - Test University/My Vault/raw"
ln -s /Users/<user>/.pyenv/versions/3.10.14/bin/python3 /tmp/agy-winreview/bin310/python3
ln -s /usr/bin/python3 /tmp/agy-winreview/bin39/python3
cp /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py /tmp/agy-winreview/fakehome/.deepseek-mcp/deepseek_mcp.py
printf "# Sample note\nHello world\n" > "/tmp/agy-winreview/OneDrive - Test University/My Vault/.fulltext/Économie/résumé.md"
printf "# Outside secret\nDO NOT SEND\n" > /tmp/agy-winreview/outside-secret.md
ln -s /tmp/agy-winreview/outside-secret.md "/tmp/agy-winreview/OneDrive - Test University/My Vault/.fulltext/escape.md"

echo "=== SIM 1A: CLI mode without /usr/bin (no security command) and DEEPSEEK_API_KEY unset (Python 3.10.14) ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py --task "Summarise" ".fulltext/Économie/résumé.md"
  echo "exit=$?"
)

echo "=== SIM 1B: MCP stdio mode without /usr/bin on Python 3.10.14 and Python 3.9.6 ==="
for BINDIR in /tmp/agy-winreview/bin310 /tmp/agy-winreview/bin39; do
  echo "--- PATH=$BINDIR ---"
  (
    unset DEEPSEEK_API_KEY
    export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
    export HOME=/tmp/agy-winreview/fakehome
    export PATH="$BINDIR"
    export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
    python3 --version
    printf '%s\n' \
      '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
      '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
      '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"deepseek_ask","arguments":{"task":"Summarise"}}}' \
      '{"jsonrpc":"2.0","id":4,"method":"ping"}' \
      | python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py
    echo "exit=$?"
  )
done
```

**Output:**
```text
=== SIM 1A: CLI mode without /usr/bin (no security command) and DEEPSEEK_API_KEY unset (Python 3.10.14) ===
ERROR: no DeepSeek API key. Add it with: security add-generic-password -a "$USER" -s deepseek-api -w
exit=1
=== SIM 1B: MCP stdio mode without /usr/bin on Python 3.10.14 and Python 3.9.6 ===
--- PATH=/tmp/agy-winreview/bin310 ---
Python 3.10.14
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "deepseek", "version": "1.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "deepseek_ask", "description": "Send a task plus text files from the notes folder (DEEPSEEK_VAULT) to DeepSeek and return only its answer. Use for summarising long .md conversions, drafting notes, translating or locating topics, so the full file text does not enter Claude's context. DeepSeek is text-only: transcribe images/scans into the .md first. Always review the answer before filing it.", "inputSchema": {"type": "object", "properties": {"task": {"type": "string", "description": "What DeepSeek should do with the files."}, "files": {"type": "array", "items": {"type": "string"}, "description": "Text file paths, absolute or relative to the notes folder."}, "model": {"type": "string", "enum": ["deepseek-flash", "deepseek-v4-pro"], "description": "deepseek-flash (cheap, default) or deepseek-v4-pro (stronger)."}}, "required": ["task"]}}]}}
{"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "ERROR: no DeepSeek API key. Add it with: security add-generic-password -a \"$USER\" -s deepseek-api -w"}], "isError": true}}
{"jsonrpc": "2.0", "id": 4, "result": {}}
exit=0
--- PATH=/tmp/agy-winreview/bin39 ---
Python 3.9.6
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "deepseek", "version": "1.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "deepseek_ask", "description": "Send a task plus text files from the notes folder (DEEPSEEK_VAULT) to DeepSeek and return only its answer. Use for summarising long .md conversions, drafting notes, translating or locating topics, so the full file text does not enter Claude's context. DeepSeek is text-only: transcribe images/scans into the .md first. Always review the answer before filing it.", "inputSchema": {"type": "object", "properties": {"task": {"type": "string", "description": "What DeepSeek should do with the files."}, "files": {"type": "array", "items": {"type": "string"}, "description": "Text file paths, absolute or relative to the notes folder."}, "model": {"type": "string", "enum": ["deepseek-flash", "deepseek-v4-pro"], "description": "deepseek-flash (cheap, default) or deepseek-v4-pro (stronger)."}}, "required": ["task"]}}]}}
{"jsonrpc": "2.0", "id": 3, "result": {"content": [{"type": "text", "text": "ERROR: no DeepSeek API key. Add it with: security add-generic-password -a \"$USER\" -s deepseek-api -w"}], "isError": true}}
{"jsonrpc": "2.0", "id": 4, "result": {}}
exit=0
```

---

### SIM 2 & SIM 3A–3D (simulated on macOS): Unexpanded `~`, `claude mcp add` argument order, and `cp1252` / `cp1258` stdio decoding & encoding

**Command:**
```bash
echo "=== SIM 2A: Unexpanded tilde (~) passed literally to CPython (as stored by claude mcp add in cmd/PowerShell) ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  cd "/tmp/agy-winreview/OneDrive - Test University/My Vault"
  python3 -B '~/.deepseek-mcp/deepseek_mcp.py' 2>&1
  echo "exit=$?"
)

echo "=== SIM 2B: README step 4 claude mcp add verbatim in spaced vault folder ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  cd "/tmp/agy-winreview/OneDrive - Test University/My Vault"
  if command -v claude >/dev/null 2>&1; then
    claude mcp add --transport stdio --scope local --env DEEPSEEK_VAULT="$PWD" deepseek -- python3 -B '~/.deepseek-mcp/deepseek_mcp.py' 2>&1
    echo "exit=$?"
  else
    echo "claude CLI not on PATH"
  fi
)

echo "=== SIM 3A: MCP stdin with PYTHONIOENCODING=cp1252 and UTF-8 Vietnamese task text ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  export PYTHONIOENCODING=cp1252
  printf '%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"deepseek_ask","arguments":{"task":"Tóm tắt chương 3: Định lý Bayes — đường thẳng"}}}' \
    '{"jsonrpc":"2.0","id":3,"method":"ping"}' \
    | python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py 2>&1
  echo "exit=$?"
)

echo "=== SIM 3B: MCP stdin with PYTHONIOENCODING=cp1258 (Vietnamese ANSI) and UTF-8 Vietnamese/math task text ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  export PYTHONIOENCODING=cp1258
  printf '%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"deepseek_ask","arguments":{"task":"Áp dụng Định lý 1: trường hợp α ≤ β"}}}' \
    '{"jsonrpc":"2.0","id":3,"method":"ping"}' \
    | python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py 2>&1
  echo "exit=$?"
)

echo "=== SIM 3C: Silent mojibake & FileNotFoundError when UTF-8 bytes all map in cp1258 ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  export PYTHONIOENCODING=cp1258
  export PYTHONPATH=/Users/<user>/deepseek-delegate-prerelease/repo/scripts
  printf '%s\n' '{"task":"Tóm tắt & Résumé","file":".fulltext/Économie/résumé.md"}' \
    | python3 -B -c 'import sys, json, deepseek_mcp
msg = json.loads(sys.stdin.readline())
print("decoded task:", ascii(msg["task"]))
print("decoded file:", ascii(msg["file"]))
try:
    deepseek_mcp.load_file(msg["file"])
except Exception as e:
    print("load_file error:", type(e).__name__, ascii(str(e)))'
)

echo "=== SIM 3D: MCP reply() ensure_ascii=True vs CLI print() on PYTHONIOENCODING=cp1258 ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export PYTHONIOENCODING=cp1258
  export PYTHONPATH=/Users/<user>/deepseek-delegate-prerelease/repo/scripts
  python3 -B -c 'import deepseek_mcp
deepseek_mcp.reply(1, {"text": "Tóm tắt chương 1: α ≤ β"})
print("Tóm tắt chương 1: α ≤ β")' 2>&1
  echo "exit=$?"
)
```

**Output:**
```text
=== SIM 2A: Unexpanded tilde (~) passed literally to CPython (as stored by claude mcp add in cmd/PowerShell) ===
python3: can't open file '/private/tmp/agy-winreview/OneDrive - Test University/My Vault/~/.deepseek-mcp/deepseek_mcp.py': [Errno 2] No such file or directory
exit=2
=== SIM 2B: README step 4 claude mcp add verbatim in spaced vault folder ===
✘ Invalid environment variable format: deepseek, environment variables should be added as: -e KEY1=value1 -e KEY2=value2
exit=1
=== SIM 3A: MCP stdin with PYTHONIOENCODING=cp1252 and UTF-8 Vietnamese task text ===
Traceback (most recent call last):
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py", line 230, in <module>
    main()
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py", line 175, in main
    for line in sys.stdin:
  File "/Users/<user>/.pyenv/versions/3.10.14/lib/python3.10/encodings/cp1252.py", line 23, in decode
    return codecs.charmap_decode(input,self.errors,decoding_table)[0]
UnicodeDecodeError: 'charmap' codec can't decode byte 0x90 in position 212: character maps to <undefined>
exit=1
=== SIM 3B: MCP stdin with PYTHONIOENCODING=cp1258 (Vietnamese ANSI) and UTF-8 Vietnamese/math task text ===
Traceback (most recent call last):
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py", line 230, in <module>
    main()
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py", line 175, in main
    for line in sys.stdin:
  File "/Users/<user>/.pyenv/versions/3.10.14/lib/python3.10/encodings/cp1258.py", line 23, in decode
    return codecs.charmap_decode(input,self.errors,decoding_table)[0]
UnicodeDecodeError: 'charmap' codec can't decode byte 0x81 in position 189: character maps to <undefined>
exit=1
=== SIM 3C: Silent mojibake & FileNotFoundError when UTF-8 bytes all map in cp1258 ===
decoded task: 'T\u0102\xb3m t\xe1\xba\xaft & R\u0102\xa9sum\u0102\xa9'
decoded file: '.fulltext/\u0102\u2030conomie/r\u0102\xa9sum\u0102\xa9.md'
load_file error: FileNotFoundError "[Errno 2] No such file or directory: '/private/tmp/agy-winreview/OneDrive - Test University/My Vault/.fulltext/\u0102\u2030conomie/r\u0102\xa9sum\u0102\xa9.md'"
=== SIM 3D: MCP reply() ensure_ascii=True vs CLI print() on PYTHONIOENCODING=cp1258 ===
{"jsonrpc": "2.0", "id": 1, "result": {"text": "T\u00f3m t\u1eaft ch\u01b0\u01a1ng 1: \u03b1 \u2264 \u03b2"}}
Traceback (most recent call last):
  File "<string>", line 3, in <module>
  File "/Users/<user>/.pyenv/versions/3.10.14/lib/python3.10/encodings/cp1258.py", line 19, in encode
    return codecs.charmap_encode(input,self.errors,encoding_table)[0]
UnicodeEncodeError: 'charmap' codec can't encode character '\u1eaf' in position 5: character maps to <undefined>
exit=1
```

---

### SIM 3E–3F, SIM 4A–4B, and SIM 5 (simulated on macOS): `-X utf8`, `\r\n` JSON framing, `PureWindowsPath` matrix, `load_file()`, and `contact_sheet.py`

**Command:**
```bash
echo "=== SIM 3E: Non-UTF-8 locale (LC_ALL=C) without vs with -X utf8 (PEP 540 / Python 3.15 PEP 686 default) ==="
(
  unset DEEPSEEK_API_KEY PYTHONIOENCODING PYTHONUTF8
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  export LC_ALL=C
  echo "--- Without -X utf8 (POSIX LC_ALL=C; note Python 3.7+ coerces C locale on POSIX via PEP 538 unless PYTHONCOERCECLOCALE=0) ---"
  PYTHONCOERCECLOCALE=0 python3 -B -c 'import sys; print("stdin.encoding=", sys.stdin.encoding, "utf8_mode=", sys.flags.utf8_mode)'
  echo "--- With -X utf8 (and PYTHONCOERCECLOCALE=0) ---"
  PYTHONCOERCECLOCALE=0 python3 -X utf8 -B -c 'import sys; print("stdin.encoding=", sys.stdin.encoding, "utf8_mode=", sys.flags.utf8_mode)'
  printf '%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05"}}' \
    '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"deepseek_ask","arguments":{"task":"Áp dụng Định lý 1: trường hợp α ≤ β"}}}' \
    '{"jsonrpc":"2.0","id":3,"method":"ping"}' \
    | PYTHONCOERCECLOCALE=0 python3 -X utf8 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/deepseek_mcp.py 2>&1
  echo "exit=$?"
)

echo "=== SIM 3F: Windows text-mode stdout CRLF (\r\n) framing parsed by JSON-RPC reader ==="
(
  unset DEEPSEEK_API_KEY
  export PATH=/tmp/agy-winreview/bin310
  python3 -B -c 'import io, json
buf = io.BytesIO()
out = io.TextIOWrapper(buf, encoding="cp1252", newline="\r\n")
msg = {"jsonrpc": "2.0", "id": 1, "result": {"text": "Định lý α ≤ β\nLine 2"}}
out.write(json.dumps(msg) + "\n")
out.flush()
raw = buf.getvalue()
print("ends_with_crlf:", raw.endswith(b"\r\n"), "embedded_newlines:", raw[:-2].count(b"\n"))
line_split_lf = raw.split(b"\n")[0]  # still has trailing \r
parsed = json.loads(line_split_lf.decode("utf-8"))
print("parsed_ok_with_trailing_cr:", parsed["result"]["text"] == "Định lý α ≤ β\nLine 2")'
)

echo "=== SIM 4A: PureWindowsPath static behavior matrix matching deepseek_mcp.py lines 25 & 91-102 ==="
(
  unset DEEPSEEK_API_KEY
  export PATH=/tmp/agy-winreview/bin310
  python3 -B -c 'from pathlib import PureWindowsPath as W
vault = W(r"C:\Users\Alice\OneDrive - Uni\My Vault")
cases = [
    ("case_diff_abs", W(r"c:\users\alice\onedrive - uni\my vault\.fulltext\econ\ch1.md")),
    ("backslash_rel", vault / W(r".fulltext\econ 101\ch1.md")),
    ("slash_rel", vault / W(".fulltext/econ 101/ch1.md")),
    ("diff_drive", W(r"D:\Users\Alice\My Vault\ch1.md")),
    ("drive_rel_same", vault / W("C:notes.md")),
    ("drive_rel_other", vault / W("D:notes.md")),
    ("max_path_ext_prefix_file_only", W(r"\\?\C:\Users\Alice\OneDrive - Uni\My Vault\.fulltext\long\ch1.md")),
]
for label, p in cases:
    in_vault = vault in p.parents
    rel = str(p.relative_to(vault)) if in_vault else "REFUSED"
    print(f"{label}: drive={p.drive!r} vs vault.drive={vault.drive!r} | in_parents={in_vault} | rel={rel}")

unc_vault = W(r"\\fileserver\share\My Vault")
unc_file = W(r"\\FILESERVER\SHARE\My Vault\.fulltext\ch1.md")
print("unc_case_diff:", unc_vault in unc_file.parents, "| rel=", unc_file.relative_to(unc_vault))
print("msys_posix_is_abs:", W("/c/Users/Alice/My Vault").is_absolute())
print("cmd_quoted_is_abs:", W("\"C:\\Users\\Alice\\My Vault\"").is_absolute())'
)

echo "=== SIM 4B: deepseek_mcp.load_file() on macOS with spaces, symlinks, and backslash path ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  export PATH=/tmp/agy-winreview/bin310
  export DEEPSEEK_VAULT="/tmp/agy-winreview/OneDrive - Test University/My Vault"
  export PYTHONPATH=/Users/<user>/deepseek-delegate-prerelease/repo/scripts
  python3 -B -c 'import deepseek_mcp
for p in [".fulltext/Économie/résumé.md", ".fulltext/escape.md", ".", r".fulltext\Économie\résumé.md"]:
    try:
        rel, txt = deepseek_mcp.load_file(p)
        print("OK:", repr(p), "-> rel=", rel, "chars=", len(txt))
    except Exception as e:
        print("ERR:", repr(p), "->", type(e).__name__, e)'
)

echo "=== SIM 5: contact_sheet.py with spaced paths & non-ASCII --render path under cp1258, plus clean Python 3.9 -s check ==="
(
  unset DEEPSEEK_API_KEY
  export https_proxy=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9
  export HOME=/tmp/agy-winreview/fakehome
  echo "--- Clean /usr/bin/python3 -s (Python 3.9.6 without user site-packages) ---"
  /usr/bin/python3 -s -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py --help 2>&1 || true
  echo "--- Generate 6-page flagged PDF with pyenv 3.10.14 (has pymupdf) ---"
  PDF="/tmp/agy-winreview/OneDrive - Test University/My Vault/raw/Lecture 01 (Scans).pdf"
  /Users/<user>/.pyenv/versions/3.10.14/bin/python3 -B -c 'import pymupdf, sys
doc = pymupdf.open()
for i in range(6):
    p = doc.new_page(width=400, height=300)
    p.insert_text((40, 80), f"Slide {i+1}: (cid:12)(cid:34)")
doc.save(sys.argv[1])' "$PDF"
  echo "--- Normal UTF-8 run with spaced paths ---"
  /Users/<user>/.pyenv/versions/3.10.14/bin/python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py "$PDF" --render "/tmp/agy-winreview/OneDrive - Test University/sheets"
  echo "--- Piped cp1258 run with NFC Vietnamese --render folder (Nguyễn Nghĩa) ---"
  PYTHONIOENCODING=cp1258 /Users/<user>/.pyenv/versions/3.10.14/bin/python3 -B /Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py "$PDF" --render "/tmp/agy-winreview/Nguyễn Nghĩa/sheets" 2>&1 || echo "exit=$?"
  ls -1 "/tmp/agy-winreview/Nguyễn Nghĩa/sheets"
)
```

**Output:**
```text
=== SIM 3E: Non-UTF-8 locale (LC_ALL=C) without vs with -X utf8 (PEP 540 / Python 3.15 PEP 686 default) ===
--- Without -X utf8 (POSIX LC_ALL=C; note Python 3.7+ coerces C locale on POSIX via PEP 538 unless PYTHONCOERCECLOCALE=0) ---
stdin.encoding= utf-8 utf8_mode= 1
--- With -X utf8 (and PYTHONCOERCECLOCALE=0) ---
stdin.encoding= utf-8 utf8_mode= 1
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "deepseek", "version": "1.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": "ERROR: no DeepSeek API key. Add it with: security add-generic-password -a \"$USER\" -s deepseek-api -w"}], "isError": true}}
{"jsonrpc": "2.0", "id": 3, "result": {}}
exit=0
=== SIM 3F: Windows text-mode stdout CRLF (\r\n) framing parsed by JSON-RPC reader ===
ends_with_crlf: True embedded_newlines: 0
parsed_ok_with_trailing_cr: True
=== SIM 4A: PureWindowsPath static behavior matrix matching deepseek_mcp.py lines 25 & 91-102 ===
case_diff_abs: drive='c:' vs vault.drive='C:' | in_parents=True | rel=.fulltext\econ\ch1.md
backslash_rel: drive='C:' vs vault.drive='C:' | in_parents=True | rel=.fulltext\econ 101\ch1.md
slash_rel: drive='C:' vs vault.drive='C:' | in_parents=True | rel=.fulltext\econ 101\ch1.md
diff_drive: drive='D:' vs vault.drive='C:' | in_parents=False | rel=REFUSED
drive_rel_same: drive='C:' vs vault.drive='C:' | in_parents=True | rel=notes.md
drive_rel_other: drive='D:' vs vault.drive='C:' | in_parents=False | rel=REFUSED
max_path_ext_prefix_file_only: drive='\\\\?\\C:' vs vault.drive='C:' | in_parents=False | rel=REFUSED
unc_case_diff: True | rel= .fulltext\ch1.md
msys_posix_is_abs: False
cmd_quoted_is_abs: False
=== SIM 4B: deepseek_mcp.load_file() on macOS with spaces, symlinks, and backslash path ===
OK: '.fulltext/Économie/résumé.md' -> rel= .fulltext/Économie/résumé.md chars= 26
ERR: '.fulltext/escape.md' -> ValueError .fulltext/escape.md: outside DEEPSEEK_VAULT, refused
ERR: '.' -> ValueError .: outside DEEPSEEK_VAULT, refused
ERR: '.fulltext\\Économie\\résumé.md' -> FileNotFoundError [Errno 2] No such file or directory: '/private/tmp/agy-winreview/OneDrive - Test University/My Vault/.fulltext\\Économie\\résumé.md'
=== SIM 5: contact_sheet.py with spaced paths & non-ASCII --render path under cp1258, plus clean Python 3.9 -s check ===
--- Clean /usr/bin/python3 -s (Python 3.9.6 without user site-packages) ---
Traceback (most recent call last):
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py", line 18, in <module>
    import pymupdf
ModuleNotFoundError: No module named 'pymupdf'
--- Generate 6-page flagged PDF with pyenv 3.10.14 (has pymupdf) ---
--- Normal UTF-8 run with spaced paths ---
page 1: little or no text
page 2: little or no text
page 3: little or no text
page 4: little or no text
page 5: little or no text
page 6: little or no text
6 of 6 pages need eyes
/tmp/agy-winreview/OneDrive - Test University/sheets/sheet_p001-p004.png
/tmp/agy-winreview/OneDrive - Test University/sheets/sheet_p005-p006.png
--- Piped cp1258 run with NFC Vietnamese --render folder (Nguyễn Nghĩa) ---
page 1: little or no text
page 2: little or no text
page 3: little or no text
page 4: little or no text
page 5: little or no text
page 6: little or no text
6 of 6 pages need eyes
Traceback (most recent call last):
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py", line 95, in <module>
    sys.exit(main())
  File "/Users/<user>/deepseek-delegate-prerelease/repo/scripts/contact_sheet.py", line 91, in main
    print(name)
  File "/Users/<user>/.pyenv/versions/3.10.14/lib/python3.10/encodings/cp1258.py", line 19, in encode
    return codecs.charmap_encode(input,self.errors,encoding_table)[0]
UnicodeEncodeError: 'charmap' codec can't encode character '\u1ec5' in position 23: character maps to <undefined>
exit=1
sheet_p001-p004.png
```

---

## What only a real Windows test can settle

1. **MCP host CRLF tolerance and child spawning in Claude Code & Orchestra on Windows:** Confirm that the exact Windows builds of Claude Code and Orchestra accept `\r\n`-delimited JSON-RPC frames from `deepseek_mcp.py` without custom framer errors, properly inherit User environment variables (`DEEPSEEK_API_KEY`, `PYTHONUTF8`), and cleanly terminate `python.exe` during an in-flight `urlopen(timeout=1800)` request without orphaned processes.
2. **`GetFinalPathNameByHandleW` behavior across OneDrive Files On-Demand, mapped drives, junctions, `subst`, and `MAX_PATH`:** Confirm how `WindowsPath.resolve()` behaves on dehydrated OneDrive cloud reparse points (`IO_REPARSE_TAG_CLOUD*`), whether `ntpath.realpath()` retains `\\?\C:\` on 260+ character `.fulltext` paths when `VAULT` is `< 260` characters (triggering the `\\?\C:` vs `C:` false refusal seen in `SIM 4A` when `LongPathsEnabled` is `0`), and whether mapped network drives (`Z:\`) resolve to `\\?\UNC\...` inconsistently for existing vs missing files.
3. **Claude Code's `Bash` tool shell environment on Windows:** Confirm whether Claude Code on Windows always executes `SKILL.md` commands inside Git for Windows (`bash.exe`) with `/usr/bin/grep`, `wc`, `cut`, `head`, and `sed` available and how MSYS2 path conversion handles `DEEPSEEK_VAULT` and `.fulltext/...` arguments, or whether native PowerShell sessions can occur.
4. **Stock Windows `python3` alias vs `python.org` / Microsoft Store / `winget` installs:** Verify exact failure UX when `claude` or `SKILL.md` invokes `python3` on a clean Windows 11 laptop with `python.org` Python installed (`WindowsApps\python3.exe` exit code `9009` vs Microsoft Store popup), and whether `py -3` or `python` works across both MCP registration and `SKILL.md`'s `contact_sheet.py` step.
5. **Binary wheel and DLL availability for `markitdown[pdf]` and `pymupdf` on clean Windows x64 and Windows on ARM (`win_arm64`):** Verify `pip install "markitdown[pdf]" pymupdf` on a fresh student Windows 11 laptop (both x64 and Snapdragon ARM64, across Python 3.12–3.15) without Visual Studio Build Tools or preinstalled VC++ Redistributables (`onnxruntime` and `pymupdf` `.pyd` DLL load check, plus whether `markitdown.exe` lands on `PATH`).
6. **Windows TLS certificate store & proxy/antivirus interception with `urllib.request`:** Confirm `urllib.request.urlopen("https://api.deepseek.com/chat/completions", timeout=1800)` validates DeepSeek's certificate chain against Windows SChannel/root store via CPython's bundled OpenSSL and survives multi-minute reasoning idle periods (~7 minutes on `deepseek-v4-pro`) through Windows Defender Firewall / NAT / university proxies without premature TCP reset.

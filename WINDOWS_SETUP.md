# Windows setup notes

The commands are in [README.md, "Setup (Windows)"](README.md#setup-windows). This page explains them.

**Status:** see [release/WINDOWS_VALIDATION.md](release/WINDOWS_VALIDATION.md) for what has been tested on a real Windows computer.

## Requirements

- Windows 10 or 11, x64 or ARM64.
- Python 3.13 from python.org. Check it with `py -3.13 --version`. Versions 3.11 and 3.12 also have all packages: put that number in step 2. On ARM64, 3.10 does not work, because `onnxruntime` has no package for it.
- Git for Windows. The skill uses `wc`, `grep`, `sed`, `cut` and `head` from Git Bash.
- Claude Code from the native installer: `irm https://claude.ai/install.ps1 | iex`. Avoid the npm version in PowerShell: its `claude.ps1` wrapper can be blocked by the execution policy, and PowerShell can drop the `--` in step 5.

## Why the commands look like this

- **`py -3.13`, not `python3`.** On Windows, `python3` usually opens the Microsoft Store.
- **`$HOME\...` in full, not `~`.** PowerShell and Python do not expand `~` in program arguments, so the server would not start.
- **PowerShell, not Command Prompt.** Command Prompt does not know `$HOME`, `$PWD` or `Copy-Item`.
- **The key is a user environment variable.** Windows has no Keychain. `Read-Host` keeps the key out of the PowerShell history. See [SECURITY.md](SECURITY.md).

You do not need `PYTHONUTF8`. The scripts use UTF-8 themselves.

## Common problems

| Problem | What to do |
|---|---|
| `No suitable Python runtime found` | Install Python 3.13 from python.org, then open a new window |
| `no DeepSeek API key` after step 4 | Close and reopen Claude Code and its terminal. Programs read user variables when they start |
| `claude` is not recognised | Open a new window. If it still fails, add `%USERPROFILE%\.local\bin` to your `Path` |
| `DLL load failed while importing onnxruntime` | Install the [Microsoft Visual C++ Redistributable](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist) |
| Accents look wrong when PowerShell 5.1 saves CLI output in a variable or file | Run `[Console]::OutputEncoding = [Text.Encoding]::UTF8` first. Claude Code is not affected |
| `outside DEEPSEEK_VAULT, refused` for a file with a very long path (about 260 characters or more) | Shorten the path, or turn on Windows long paths |

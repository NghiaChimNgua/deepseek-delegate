# deepseek-delegate

A Claude Code skill that hands long reading (lecture slides, chapters, papers) to DeepSeek, so Claude does not spend its own context reading it all. DeepSeek reads and drafts; Claude looks at the images DeepSeek cannot see, spot-checks the draft against the source, and files the note.

## Files

| File | What it does |
|---|---|
| `SKILL.md` | The skill: when to delegate, how to call DeepSeek, how Claude checks the result |
| `scripts/deepseek_mcp.py` | Local MCP server and CLI. Reads text files inside your vault and sends them to the DeepSeek API. Standard library only |
| `scripts/contact_sheet.py` | Finds PDF pages DeepSeek cannot read (scans, charts, garbled fonts) and renders them as 2 × 2 contact sheets for Claude |
| `requirements.txt` | Packages for PDF conversion and contact sheets |
| `tests/` | Regression tests and the check that runs the setup commands below |

## Before you start

| | macOS | Windows 10/11 |
|---|---|---|
| Python | 3.13 from [python.org](https://www.python.org/downloads/) or `brew install python@3.13` | 3.13 from [python.org](https://www.python.org/downloads/), including the `py` launcher |
| Git | `xcode-select --install` | [Git for Windows](https://git-scm.com/download/win) (Claude Code also uses its Bash) |
| [Claude Code](https://code.claude.com/docs/en/setup) | native installer | native installer, not npm |
| DeepSeek API key | from [platform.deepseek.com](https://platform.deepseek.com) | same |

Python 3.11, 3.12 and 3.13 have packages for both systems. Do not use 3.9 (the `python3` that comes with macOS) or 3.15: `markitdown` does not support them. The commands below ask for 3.13 by name, so other versions on your computer do not matter.

Set up macOS or Windows, not both. Run the blocks in order, in one terminal window. Change only the vault path.

## Setup (macOS)

1. Download this repository:

   ```bash
   git clone https://github.com/NghiaChimNgua/deepseek-delegate.git
   cd deepseek-delegate
   ```

2. Install the server and its packages outside any cloud-synced folder:

   ```bash
   python3.13 -m venv ~/.deepseek-mcp/venv
   ~/.deepseek-mcp/venv/bin/python -m pip install -r requirements.txt
   cp scripts/deepseek_mcp.py ~/.deepseek-mcp/
   ```

3. Install the skill in your vault. Keep the quotes, because the path may contain spaces:

   ```bash
   VAULT="/path/to/My Vault"
   mkdir -p "$VAULT/.claude/skills/deepseek-delegate"
   cp -R SKILL.md scripts "$VAULT/.claude/skills/deepseek-delegate/"
   ```

4. Save your DeepSeek API key in the Keychain (paste it twice; nothing shows):

   ```bash
   security add-generic-password -a "$USER" -s deepseek-api -w
   ```

5. Register the MCP server for this vault only:

   ```bash
   cd "$VAULT"
   claude mcp add --transport stdio --scope local deepseek --env DEEPSEEK_VAULT="$PWD" -- ~/.deepseek-mcp/venv/bin/python -B ~/.deepseek-mcp/deepseek_mcp.py
   ```

6. Check the registration. The list must show `deepseek` as connected:

   ```bash
   claude mcp list
   ```

7. Check the key with one small paid call (well under one US cent):

   ```bash
   DEEPSEEK_VAULT="$PWD" ~/.deepseek-mcp/venv/bin/python -B ~/.deepseek-mcp/deepseek_mcp.py --task "Reply with exactly: OK"
   ```

## Setup (Windows)

> **Preview.** These steps and the tool calls pass automated tests on Windows 11 (ARM64) and Windows Server 2025 (x64). Full use with Claude on Windows is [not tested yet](release/WINDOWS_VALIDATION.md).

Use PowerShell, not Command Prompt. [WINDOWS_SETUP.md](WINDOWS_SETUP.md) explains the steps and the common errors.

1. Download this repository:

   ```powershell
   git clone https://github.com/NghiaChimNgua/deepseek-delegate.git
   cd deepseek-delegate
   ```

2. Install the server and its packages outside any cloud-synced folder:

   ```powershell
   py -3.13 -m venv "$HOME\.deepseek-mcp\venv"
   & "$HOME\.deepseek-mcp\venv\Scripts\python.exe" -m pip install -r requirements.txt
   Copy-Item scripts\deepseek_mcp.py "$HOME\.deepseek-mcp\"
   ```

3. Install the skill in your vault. Keep the quotes, because the path may contain spaces:

   ```powershell
   $Vault = "C:\path\to\My Vault"
   New-Item -ItemType Directory -Force "$Vault\.claude\skills\deepseek-delegate" | Out-Null
   Copy-Item -Recurse -Force SKILL.md, scripts "$Vault\.claude\skills\deepseek-delegate\"
   ```

4. Save your DeepSeek API key for your Windows user and for this window:

   ```powershell
   $env:DEEPSEEK_API_KEY = (Read-Host "Paste your DeepSeek API key").Trim()
   [Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", $env:DEEPSEEK_API_KEY, "User")
   ```

5. Register the MCP server for this vault only:

   ```powershell
   Set-Location $Vault
   claude mcp add --transport stdio --scope local deepseek --env "DEEPSEEK_VAULT=$PWD" -- "$HOME\.deepseek-mcp\venv\Scripts\python.exe" -B "$HOME\.deepseek-mcp\deepseek_mcp.py"
   ```

6. Check the registration. The list must show `deepseek` as connected:

   ```powershell
   claude mcp list
   ```

7. Check the key with one small paid call (well under one US cent):

   ```powershell
   $env:DEEPSEEK_VAULT = "$PWD"
   & "$HOME\.deepseek-mcp\venv\Scripts\python.exe" -B "$HOME\.deepseek-mcp\deepseek_mcp.py" --task "Reply with exactly: OK"
   ```

## Settings

| Variable | Meaning |
|---|---|
| `DEEPSEEK_VAULT` | The only folder whose files the script will send. If it is not set, the script refuses every file |
| `DEEPSEEK_API_KEY` | The API key. Required on Windows. On macOS it is optional and wins over the Keychain |
| `DEEPSEEK_MODEL` | Optional default model. Without it: `deepseek-flash` |

The MCP server reads them when it starts. After a change, restart Claude Code.

## Update or remove

- **Update:** `git pull`, then repeat steps 2 and 3.
- **Remove:** run `claude mcp remove deepseek` in the vault folder, then delete `.claude/skills/deepseek-delegate` in the vault and `.deepseek-mcp` in your home folder. Also delete the stored key (see [SECURITY.md](SECURITY.md)).

## Troubleshooting

| Message | What to do |
|---|---|
| `python3.13: command not found`, or `py` finds no 3.13 | Install Python 3.13, then open a new terminal |
| `No matching distribution found for markitdown` | The environment uses an unsupported Python. Delete `.deepseek-mcp/venv` in your home folder and repeat step 2 |
| `no DeepSeek API key` | Repeat step 4, then restart Claude Code |
| `DeepSeek HTTP 401` | The key is wrong. Save it again and restart Claude Code. On macOS, first run `security delete-generic-password -s deepseek-api` |
| `DeepSeek HTTP 402` | The DeepSeek account has no credit |
| `outside DEEPSEEK_VAULT, refused` | The file is not in the registered vault. Run `claude mcp get deepseek` in the vault folder to see the registered path |
| `MCP server deepseek already exists` | Run `claude mcp remove deepseek`, then repeat step 5 |

More: [known limitations](release/KNOWN_LIMITATIONS.md).

## Notes

- The API key is never stored in this repository or in the script. It is read at run time from the Keychain or the environment. See [SECURITY.md](SECURITY.md).
- `SKILL.md` assumes a vault with `raw/`, `.fulltext/`, `wiki/` and `output/` folders. Rename them in `SKILL.md` to match yours.
- Model names (`deepseek-flash`, `deepseek-v4-pro`) are set in `MODELS` in the script; update them if DeepSeek renames its models.

## License

MIT

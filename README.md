# deepseek-delegate

A Claude Code skill that hands long reading (lecture slides, chapters, papers) to DeepSeek, so Claude does not spend its own context reading it all. DeepSeek reads and drafts; Claude looks at the images DeepSeek cannot see, spot-checks the draft against the source, and files the note.

## Files

| File | What it does |
|---|---|
| `SKILL.md` | The skill: when to delegate, how to call DeepSeek, how Claude checks the result |
| `scripts/deepseek_mcp.py` | Local MCP server and CLI. Reads text files inside your vault and sends them to the DeepSeek API. Standard library only |
| `scripts/contact_sheet.py` | Finds PDF pages DeepSeek cannot read (scans, charts, garbled fonts) and renders them as 2 × 2 contact sheets for Claude |

## Setup (macOS)

Needs Python 3, [markitdown](https://github.com/microsoft/markitdown), and `pymupdf` for `contact_sheet.py`.

1. Put the server script outside any cloud-synced folder:

   ```bash
   mkdir -p ~/.deepseek-mcp && cp scripts/deepseek_mcp.py ~/.deepseek-mcp/
   ```

2. Install the skill in your vault:

   ```bash
   mkdir -p /path/to/vault/.claude/skills/deepseek-delegate
   cp -r SKILL.md scripts /path/to/vault/.claude/skills/deepseek-delegate/
   ```

3. Save your DeepSeek API key in the Keychain (paste it twice; nothing shows):

   ```bash
   security add-generic-password -a "$USER" -s deepseek-api -w
   ```

   On other systems, set `DEEPSEEK_API_KEY` in the environment instead.

4. Register the MCP server for the vault only, from inside the vault folder:

   ```bash
   claude mcp add --transport stdio --scope local --env DEEPSEEK_VAULT="$PWD" deepseek -- python3 -B ~/.deepseek-mcp/deepseek_mcp.py
   ```

`DEEPSEEK_VAULT` is the only folder whose files the script will send. If it is not set, the script refuses every file.

## Notes

- The API key is never stored in this repository or in the script. It is read at run time from the Keychain or the environment.
- `SKILL.md` assumes a vault with `raw/`, `.fulltext/`, `wiki/` and `output/` folders. Rename them in `SKILL.md` to match yours.
- Model names (`deepseek-flash`, `deepseek-v4-pro`) are set in `MODELS` in the script; update them if DeepSeek renames its models.

## License

MIT

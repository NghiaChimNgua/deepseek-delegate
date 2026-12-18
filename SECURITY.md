# Security

## What leaves your computer

The text of the files you delegate, their paths relative to the vault, and your task go to `https://api.deepseek.com`. Nothing else is sent, and nothing is sent until the tool is called. Do not delegate text that you may not share with DeepSeek.

## What protects you, and how strongly

### Enforced by the script

These hold for every call, whatever the settings say:

- Only files inside `DEEPSEEK_VAULT` can be sent. The script resolves `..`, links and Windows junctions first, and refuses everything outside before any request. Without `DEEPSEEK_VAULT` it refuses every file.
- A drive, your home folder, or a folder above it is refused as the vault.
- Only `.md`, `.txt`, `.csv`, `.tsv`, `.json`, `.tex` and `.html` files can be sent.
- The API address is fixed. Certificates are checked, and redirects are refused, so the key cannot go to another address.
- The script has one tool. It reads files and never writes or deletes them.

### Depends on your settings

| Setting | What it does | Limit |
|---|---|---|
| `claude mcp add --scope local` | Claude Code offers the tool only in the vault folder | Other programs can still run the script |
| An "ask" permission rule for the tool | Claude Code asks before each call | An Agent Orchestra session in bypass mode did not ask (version 0.16.1) |
| A "deny" permission rule for the tool | Claude Code hides the tool, also in bypass mode | Other agents do not read Claude Code settings |
| `allowedMcpServers` | Claude Code loads only the listed servers | The lists from user, project and local settings add up, so any of them can allow more. Only a deny list or managed settings are final |

### Only a rule

`SKILL.md` tells Claude not to use the tool in cloud sessions, artifacts, connectors or other projects, not to handle your key, and to keep graded work away from DeepSeek. Claude normally follows this. Nothing enforces it.

### Not protected

- **Programs that run as your user.** The script has no sandbox. Any program or agent with a shell can start it with another vault, and it will find your key.
- **A vault that is too large.** A folder such as `Documents` is accepted, and every text file in it can be sent, including private notes. Choose the smallest useful folder.
- **Instructions hidden in a file.** DeepSeek's answer goes back to Claude. Treat it as untrusted text and review it.

## Agent Orchestra: not supported

`SKILL.md` forbids connectors, and Agent Orchestra uses connectors. A test with synthetic data on 18 December 2026 (version 0.16.1) showed that the tool works there, but with weaker limits:

- **All agents of the project get the connector**, not only Claude Code, and also an orchestrator agent that Agent Orchestra starts by itself. Agents of other projects did not get it.
- **Without `--project`, all projects get it.**
- **`allowedMcpServers` with the script's command blocks the connector.** Agent Orchestra replaces every command with its own, so the list cannot tell connectors apart by command.
- **Connector values from `--env` are stored in plain text.**

Details: [release/ISS-11-POLICY-PROPOSAL.md](release/ISS-11-POLICY-PROPOSAL.md).

## Your API key

| System | Where it is stored | Who can read it |
|---|---|---|
| macOS | Login Keychain, item `deepseek-api` | Programs you run as your user, through the `security` command |
| Windows | User environment variable `DEEPSEEK_API_KEY`, in plain text in the registry (`HKCU\Environment`) | Every program you run as your user |

On both systems the script uses `DEEPSEEK_API_KEY` first if it is set. Only macOS then looks in the Keychain. On macOS, a new Keychain key works at once. A changed variable needs a restart of Claude Code.

- The script never prints or logs the key. DeepSeek's own 401 message can show its last characters.
- Never paste the key in a chat, in `--env`, or in a project file. `claude mcp add --env` writes values in plain text to a settings file.
- On a shared or managed Windows computer, use a separate DeepSeek key with a low credit balance.

Delete a stored key:

```bash
security delete-generic-password -s deepseek-api
```

```powershell
[Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", $null, "User")
```

If a key was exposed, revoke it first at [platform.deepseek.com](https://platform.deepseek.com).

## Report a problem

Use "Report a vulnerability" on the repository's Security tab if it is available. Otherwise open an issue that asks for a private contact, without details. Never include a key.

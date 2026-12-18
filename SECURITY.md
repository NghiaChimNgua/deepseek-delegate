# Security

## What leaves your computer

The text of the files you delegate, their paths relative to the vault, and your task go to `https://api.deepseek.com`. Nothing else is sent, and nothing is sent until the tool is called. Do not delegate text that you may not share with DeepSeek.

## What limits it

- Only files inside `DEEPSEEK_VAULT` can be sent. The script resolves `..` and links first, and refuses everything outside before any request. Without `DEEPSEEK_VAULT` it refuses every file.
- Only `.md`, `.txt`, `.csv`, `.tsv`, `.json`, `.tex` and `.html` files can be sent.
- The API address is fixed in the script.
- Any file of these types in the vault can be sent, including notes with private data. Point `DEEPSEEK_VAULT` at the smallest useful folder.
- The text of a file can contain instructions aimed at an AI. DeepSeek's answer goes back to Claude, so treat the answer as untrusted text and review it.

## Your API key

| System | Where it is stored | Who can read it |
|---|---|---|
| macOS | Login Keychain, item `deepseek-api` | Programs you run as your user, through the `security` command |
| Windows | User environment variable, in plain text in the registry (`HKCU\Environment`) | Every program you run as your user |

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

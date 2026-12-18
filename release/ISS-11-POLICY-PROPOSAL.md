# ISS-11: connector policy proposal

**Status: approved in principle, not applied.** The full diff is in [ISS-11-proposed.patch](ISS-11-proposed.patch). It needs approval before it is applied, because it changes security boundaries.

## The change

`SKILL.md` forbids all connectors today. The new rule allows one case: **a local connector of one Agent Orchestra project**. Cloud sessions, Remote Control, artifacts, remote or web connectors, and connectors shared by several projects stay forbidden.

## The six conditions

| Condition | How the patch meets it | Checked by |
|---|---|---|
| Explicit allowlist | `allowedMcpServers` in the project settings lists the exact server command | Tried in Claude Code 2.1.352: a server with one different argument was refused |
| Project folder only | `DEEPSEEK_VAULT` is the project folder. **New:** the script refuses a drive, the home folder, or a folder above it. Links, junctions and `..` outside the vault are already refused | `Vault` and `ConnectorPolicy` tests |
| Least privilege | One tool, read-only, text files only, one project, and a question before every call. No key in the connector settings | `ConnectorPolicy` and `Protocol` tests |
| No unrestricted network | Only `https://api.deepseek.com`. **New:** redirects are refused. Today Python would follow one and send the key along | `ConnectorPolicy` test |
| Documented boundaries | New section in `SECURITY.md`, including what the policy does not stop | - |
| Regression tests | Three new tests. They fail without the patch | 20 of 20 tests pass with it |

## What to know before you approve

- **The limits are in the script, not in the operating system.** The script runs as your user. A stricter limit needs a sandbox, which this patch does not add.
- **The allowlist works in Claude Code only.** Other agents in Agent Orchestra do not read it.
- **The allowlist has not been tried inside an Agent Orchestra session.** Agent Orchestra may hand connectors to Claude Code in a way that skips it. Test this in one session before Agent Orchestra is called supported.
- **An "ask" rule may behave differently between versions.** Agent Orchestra 0.16.1 ran an allowed tool without its own approval. The patch uses `ask`, not `allow`. Check this in the same session.

The redirect and vault checks also protect the normal Claude Code setup. They can be approved alone.

## Apply

```bash
git apply release/ISS-11-proposed.patch
```

# ISS-11: connector policy proposal

**Status: not applied. It changes a security boundary, so it needs approval.**

## Problem

`SKILL.md` says never to use the tool in connectors. The rule keeps the key and the vault on this computer. Agent Orchestra can only register a local MCP server as a connector, so the rule also blocks a setup that stays local.

## What matters for security

| Risk | Local connector for one project | Connector for all projects | Remote or web connector |
|---|---|---|---|
| Vault text reaches other projects | No | **Yes**: every project can send vault files | **Yes** |
| Key leaves the computer | No, if it stays in the Keychain | Same | **Yes** |
| Who can call the tool | Agents in that project | All agents | Anyone with access to the account |

One risk remains with a project connector: depending on version and settings, Agent Orchestra can run an allowed tool without asking (seen in 0.16.1). Any agent in the project could then send vault files to DeepSeek.

## Proposal

Allow one case only: **a local stdio connector that belongs to one project**. Keep the ban on cloud sessions, Remote Control, artifacts, remote or web connectors, and connectors shared by several projects. Never put the key in the connector settings.

The exact text is in [ISS-11-proposed.patch](ISS-11-proposed.patch). It changes two lines in `SKILL.md` and adds an Agent Orchestra section to the README. To apply it after approval:

```bash
git apply release/ISS-11-proposed.patch
```

**If you decline,** nothing changes: Agent Orchestra stays unsupported, and the Claude Code release is not affected.

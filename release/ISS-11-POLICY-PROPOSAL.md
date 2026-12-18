# ISS-11: connector policy

**Status: partly applied.** The script checks and their tests are in. The connector ban stays, and Agent Orchestra stays unsupported.

| Part | Status |
|---|---|
| Refuse a drive, the home folder, or a folder above it as the vault | Applied |
| Refuse HTTP redirects | Applied |
| Three regression tests | Applied. The third one now guards the current ban, not the new policy |
| Allow a local connector of one Agent Orchestra project | **Not applied. The first version of this proposal was wrong** (below) |

## Integration test

Agent Orchestra 0.16.1, Claude Code 2.1.352, 18 December 2026. Two synthetic projects, one connector for project A, one synthetic file, real DeepSeek calls. The sessions, the connector and the projects were removed afterwards.

| Question | Result |
|---|---|
| Does the connector work in a real session? | **Yes.** Four of four calls succeeded on the synthetic Vietnamese file (two from Claude Code, two from Antigravity; one DeepSeek reply omitted the trailing `在庫`) |
| Does `-p <project>` limit it to one project? | **Yes, for the tool list.** A session in project B and a session without a project did not get it. The local relay refused requests without a session credential (401) |
| Who gets it inside the project? | **Both agent types tested** (Claude Code and Antigravity), and an orchestrator agent that Agent Orchestra starts by itself |
| What happens without `-p`? | All projects get it, according to the command's help |
| Can two projects use the key `deepseek`? | **No.** Keys are unique on the computer. The second `add` fails, and the tool name follows the key |
| Does an "ask" rule hold? | In the default mode, Claude Code asked. **In bypass mode it did not ask**, although the rule was loaded |
| Does a "deny" rule hold? | Yes, also in bypass mode. Other agents do not read it |
| Are `--env` values protected? | No. They are stored in plain text in a file that only your user can read |

## Why the allowlist does not work as proposed

The proposal listed the script's command in `allowedMcpServers`. Agent Orchestra does not pass that command to Claude Code. It starts its own program, `ao-mcp`, for every local connector.

| `allowedMcpServers` in the project | Local connectors that Claude Code loaded |
|---|---|
| Not set | All |
| The script's command (the proposal) | **None.** It blocked this connector and Agent Orchestra's own tools |
| The `ao-mcp` command | Every connector Agent Orchestra bridges through `ao-mcp` (`ao`, `ddiss`, `node-repl`). It cannot tell them apart |
| The names `ao` and `ddiss` | Only these two. Claude Code's documentation says that a name is not a security control |

The lists also add up. With one server in the user settings and another in the project settings, Claude Code loaded both. A list in `.claude/settings.local.json` did the same. A `deniedMcpServers` entry, in either file, won over an allowlist in the other.

## The real limit

Scoping a connector controls which agents are **offered** the tool. It does not stop an agent that has a shell. Such an agent, in any project, can run the script itself with another vault, or use `ao connector`. Both were tried from a session in another project.

## Recommendation

**Keep the ban for v0.1.0 and list Agent Orchestra as unsupported.** Claude Code is not affected.

If you want to support it later, the policy must say:

1. Always use `-p`, with a different key for each project.
2. Do not use bypass mode in that project.
3. Treat every agent in the project as able to send every text file of the vault.
4. Never put the API key in the connector.

For a hard limit, the script would need its own sandbox or its own user account.

## Not tested

- The DeepSeek, Gemini and other agents in Agent Orchestra.
- Whether a session can use its own credential for a connector of another project.
- Agent Orchestra on Windows.

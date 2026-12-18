# Review: paid end-to-end test and its credentials

**Status: proposal. No paid workflow, secret, variable or environment exists in this repository.**

## What already runs without any secret

`tests/scripted_claude.py` plays the Claude API on the test machine. The real Claude Code program then calls the DeepSeek tool through the registered MCP server and writes a note. With a false key, DeepSeek answers 401, which shows that the network, TLS and the whole tool path work.

Two things stay untested on Windows without credentials: a successful DeepSeek answer, and a real Claude model following `SKILL.md`.

## DEEPSEEK_API_KEY (approved in principle)

Proposed file `.github/workflows/paid-e2e.yml`:

```yaml
name: paid-e2e
on:
  push:
    branches: [release/v0.1.0-cross-platform]
permissions:
  contents: read
jobs:
  deepseek:
    if: vars.RUN_PAID_E2E == 'true'
    environment: paid-e2e
    strategy:
      matrix:
        os: [windows-11-arm, windows-2025]
    runs-on: ${{ matrix.os }}
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09 # v5
        with:
          persist-credentials: false
      - uses: actions/setup-python@ece7cb06caefa5fff74198d8649806c4678c61a1 # v6
        with:
          python-version: "3.13"
      - shell: powershell
        run: |
          irm https://claude.ai/install.ps1 | iex
          "$HOME\.local\bin" | Out-File -Append -Encoding utf8 $env:GITHUB_PATH
      - run: python -B tests/readme_walkthrough.py --live
        env:
          DEEPSEEK_API_KEY: ${{ secrets.DEEPSEEK_API_KEY }}
```

| Protection | Effect |
|---|---|
| Secret in the environment `paid-e2e`, not in the repository | Other workflows cannot read it |
| You as required reviewer | Every run waits for your approval before it gets the secret |
| Environment limited to this branch | No other branch can use it |
| `RUN_PAID_E2E` is not set | The job is skipped |
| Read-only token, no pull request trigger, no artifacts | Nothing to publish with, and no code from others |
| Key given to the last step only, and there only to the two calls that need it | Package installation does not see it |
| Separate key with a low balance | Limits the loss. Delete the key after the test |

Remaining risk: code that runs in the last step, including Claude Code and the installed packages, runs as the same user and could read the key. GitHub hides the exact key in logs, but not parts of it.

## CLAUDE_CODE_OAUTH_TOKEN (not approved)

**How the removed job used it.** One step ran `tests/e2e_claude.py` with the token in its environment. `claude -p` read it to call the Claude API as you. The job had a read-only GitHub token, but no approval step, and it installed an unpinned Claude Code version. That was not good enough.

**What it can do** (from the [Claude Code documentation](https://code.claude.com/docs/en/authentication#generate-a-long-lived-token)):

- It is valid for **one year** and signs in with **your personal Claude subscription**. Use by anyone counts against your plan.
- It cannot start Remote Control sessions or read claude.ai connectors.
- The documentation does not list its exact scopes or a spending limit for it. Treat it as a password.
- It gives no access to GitHub.

**Alternatives, safest first**

| Option | Stored secret | Covers a real model on Windows |
|---|---|---|
| **1. Scripted model in CI, plus one run of `tests/e2e_claude.py` by hand on a Windows computer** | None | Yes, in the run by hand |
| 2. Workload identity federation: GitHub proves its identity, and the Claude Console returns a token that expires in minutes | None | Yes. Needs a Console organisation with API billing, and `id-token: write` for that job |
| 3. API key from a separate Console workspace with a spending limit | Yes, easy to limit and delete | Yes |
| 4. `CLAUDE_CODE_OAUTH_TOKEN` | Yes, one year, personal | Yes |

**Recommendation: option 1.** Do not add the Claude token.

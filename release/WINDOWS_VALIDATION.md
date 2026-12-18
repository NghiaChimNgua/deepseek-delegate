# Windows validation

**Status: NOT RUN. Windows support is not verified.**

## Environment search (18 December 2026)

| Option | Result |
|---|---|
| Virtual machine or hypervisor on the development Mac | None installed |
| Remote Windows computer, cloud command-line tool, self-hosted runner | None configured |
| GitHub-hosted runners | **Available and free for this public repository**, but they need a pushed branch, which is not authorised yet |

The macOS tests also run with Windows code pages 1252 and 1258. That is a simulation. It is not counted as Windows evidence.

## Ready to run

Pushing this branch starts [cross-platform.yml](../.github/workflows/cross-platform.yml):

| Area | Check | Windows 11 ARM64 | Windows Server 2025 x64 |
|---|---|---|---|
| A. Installation and registration | README walkthrough, verbatim | Windows PowerShell | Windows PowerShell and PowerShell 7 |
| B. Unicode, file names | `Unicode` tests with the native code page; contact sheet test | yes | yes |
| C. Spaces, Vietnamese, relative, nested paths | `Vault` tests; walkthrough | yes | yes |
| D. PDF and contact sheet | Walkthrough | yes | yes |
| E. Missing key, HTTP errors, invalid replies, timeout | `Errors` tests with a local server | yes | yes |
| E. Live API, invalid key | Paid job | needs secrets | no |
| F. Claude Code end to end | Paid job, `tests/e2e_claude.py` | needs secrets | no |

Each system also runs the tests against the old scripts and expects them to fail. That would confirm ISS-01, ISS-16 and ISS-18 on real Windows.

The paid job needs the repository variable `RUN_PAID_E2E=true` and the secrets `DEEPSEEK_API_KEY` and `CLAUDE_CODE_OAUTH_TOKEN`. Use a separate DeepSeek key with a low balance.

## Still not covered after that

- Windows 10.
- Windows 11 on x64. Windows Server 2025 x64 is a close relative, not the same product.
- The key prompt (step 4) and paths over 260 characters. Check these by hand.

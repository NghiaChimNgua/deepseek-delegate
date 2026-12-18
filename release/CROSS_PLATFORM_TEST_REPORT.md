# Cross-platform test report: v0.1.0 candidate

- **Branch:** `release/v0.1.0-cross-platform`, based on `main` at `f60b6a4`
- **Date:** 18 December 2026 (Asia/Saigon)
- **Result:** **B. Conditionally ready.** macOS passes every gate. Windows passes every gate except end-to-end delegation, which is only partly tested. Do not release v0.1.0 as a macOS and Windows version yet.

## Gates

| Gate | macOS | Windows |
|---|---|---|
| Installation | PASS | PASS |
| MCP integration | PASS | PASS |
| Unicode | PASS | PASS |
| File paths | PASS | PASS |
| PDF | PASS | PASS |
| End-to-end delegation | PASS | **OPEN.** Passes with a scripted model and a false key. No real DeepSeek answer or Claude model yet |
| Documentation verified | PASS, except `git clone` and the Keychain prompt | PASS, except `git clone` and the last step with a real key |
| Security review | No unresolved critical issue. | Same. Junctions out of the vault are refused. **The newest script checks have not run on Windows yet** ([CI history](CI_HISTORY.md)) |

Windows means Windows 11 ARM64 and Windows Server 2025 x64. macOS means Apple Silicon and Intel.

Details: [MACOS_REGRESSION.md](MACOS_REGRESSION.md), [WINDOWS_VALIDATION.md](WINDOWS_VALIDATION.md), [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md).

## Blockers from the audit

| Issue | Fix | Checked by | Status |
|---|---|---|---|
| ISS-01 non-ASCII input | Server reads bytes and decodes UTF-8 | `Unicode` tests | Fixed on both |
| ISS-02 registration command | Server name before `--env` | README walkthrough | Fixed on both |
| ISS-03 Python version and install command | Python 3.13 by name, one environment, `requirements.txt` | README walkthrough | Fixed on both |
| ISS-05 PDF support | `markitdown[pdf]` in `requirements.txt` | README walkthrough converts a PDF | Fixed on both |
| ISS-06 key message | Names `DEEPSEEK_API_KEY`; Keychain on macOS only | `Errors` tests | Fixed on both |
| ISS-08 spaces in paths | Quoted paths | README walkthrough uses spaces, Vietnamese and Japanese | Fixed on both |
| ISS-11 connector policy | [Proposal](ISS-11-POLICY-PROPOSAL.md) | - | Script checks applied. Connector ban kept; Agent Orchestra not supported |
| ISS-15 Windows setup | PowerShell steps, Git Bash commands in the skill | README walkthrough on Windows | Fixed |
| ISS-16 contact sheet path | UTF-8 output | `test_contact_sheet.py` | Fixed on both |
| ISS-18 command line and file names | UTF-8 output; see ISS-01 | `Unicode` tests | Fixed on both |

ISS-09 and ISS-10 are also fixed in the README. ISS-04, 07, 12, 13, 14 and 17 are not fixed; see [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## New blockers found in this round, both fixed

1. **Python from python.org on macOS could not reach DeepSeek.** It has no CA certificates after installation, so every call failed with `CERTIFICATE_VERIFY_FAILED`. Earlier phases used another Python. The first end-to-end run found it ([log](logs/macos-e2e-claude-first-run-failed.log)).
2. **Intel Macs could not install the packages.** `pymupdf` 2.3 has no Intel wheel, and building it failed.

## Proof that the tests detect the bugs

On the scripts from `f60b6a4`, 17 checks fail on Windows and 9 or 10 on macOS before ISS-11 ([log](logs/before-fixes-tests-failed.log); the Windows logs are in [WINDOWS_VALIDATION.md](WINDOWS_VALIDATION.md)), plus 7 ISS-11 subtests fail on both `f60b6a4` and `69139fd` scripts (14 subtest failures in `test_deepseek_mcp.py` on `f60b6a4`). On commit `69139fd`, all 18 tests pass on every system. On the ISS-11 commits, all 21 tests pass on macOS (Python 3.9, 3.10 and 3.13, plus 20 server tests under Rosetta Intel Python 3.13) and the README walkthrough passes 10 of 10; native Windows and Intel Mac CI have not run yet.

## Package availability

Checked with `uv pip compile`, wheels only, on 18 December 2026. This shows that packages exist, not that they work.

| Python | Windows x64 | Windows ARM64 | macOS Intel | macOS Apple Silicon |
|---|---|---|---|---|
| 3.9 | no | no | no | no |
| 3.10 | yes | **no** | yes | yes |
| 3.11, 3.12, 3.13 | yes | yes | yes | yes |
| 3.14 | yes | yes | no | yes on macOS 26 (installed and tested), no for macOS 13 |
| 3.15 | no | no | no | no |

## Cost

Two end-to-end runs cost $0.44 in Claude usage by Claude Code's own figure. DeepSeek handled one call with 60,773 input and 4,256 output tokens and a few calls with under 400 input tokens each. The hosted runs were free.

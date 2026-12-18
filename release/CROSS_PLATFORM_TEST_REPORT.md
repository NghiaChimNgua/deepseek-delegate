# Cross-platform test report: v0.1.0 candidate

- **Branch:** `release/v0.1.0-cross-platform`, based on `main` at `f60b6a4` (native CI verified at `f89c732`, [run 50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129))
- **Documentation date:** 18 December 2026 (Asia/Saigon)
- **Intended release scope:** macOS release, with Windows as **Preview** and Agent Orchestra integration **unsupported**. No public release has been published yet.
- **Result:** **B. Conditionally ready.** macOS passes every gate and is ready for release once authorised. Windows passes all automated CI gates on hosted Windows 11 ARM64 and Windows Server 2025 x64, but physical Windows 11 x64 has not been tested and real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows remains unverified. Keep Windows labelled as Preview until those gaps are closed.

## Gates

| Gate | macOS | Windows |
|---|---|---|
| Installation | PASS | PASS |
| MCP integration | PASS | PASS |
| Unicode | PASS | PASS |
| File paths | PASS | PASS |
| PDF | PASS | PASS |
| End-to-end delegation | PASS | **OPEN (Preview).** Passes CI with a scripted model and a false key. Real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows remains unverified |
| Documentation verified | PASS, except `git clone` and the Keychain prompt | PASS, except `git clone` and the last step with a real key |
| Security review | No unresolved critical issue. Vault boundary, HTTP redirect refusal and doc-boundary checks pass ([CI run 50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129)) | Same on hosted Windows 11 ARM64 and Windows Server 2025 x64, including NTFS junctions, case-swapped home path and HTTP redirects ([CI history](CI_HISTORY.md)) |

Hosted Windows CI covers Windows 11 ARM64 and Windows Server 2025 x64 only; physical Windows 11 x64 (and Windows 10) has not been tested. macOS means Apple Silicon and Intel. Agent Orchestra integration is unsupported in v0.1.0 ([ISS-11](ISS-11-POLICY-PROPOSAL.md)).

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
| ISS-11 connector policy | [Proposal](ISS-11-POLICY-PROPOSAL.md) | `Boundaries` tests | Script checks applied and verified on both OSes ([CI run 50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129)). Connector ban kept; Agent Orchestra unsupported |
| ISS-15 Windows setup | PowerShell steps, Git Bash commands in the skill | README walkthrough on Windows | Fixed |
| ISS-16 contact sheet path | UTF-8 output | `test_contact_sheet.py` | Fixed on both |
| ISS-18 command line and file names | UTF-8 output; see ISS-01 | `Unicode` tests | Fixed on both |

ISS-09 and ISS-10 are also fixed in the README. ISS-04, 07, 12, 13, 14 and 17 are not fixed; see [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## New blockers found in this round, both fixed

1. **Python from python.org on macOS could not reach DeepSeek.** It has no CA certificates after installation, so every call failed with `CERTIFICATE_VERIFY_FAILED`. Earlier phases used another Python. The first end-to-end run found it ([log](logs/macos-e2e-claude-first-run-failed.log)).
2. **Intel Macs could not install the packages.** `pymupdf` 2.3 has no Intel wheel, and building it failed.

## Proof that the tests detect the bugs

On the scripts from `f60b6a4`, 17 checks fail on Windows and 9 or 10 on macOS before ISS-11 ([log](logs/before-fixes-tests-failed.log); earlier Windows logs are in [WINDOWS_VALIDATION.md](WINDOWS_VALIDATION.md)). With the three ISS-11 tests included, 24 checks fail on Windows and 17 on macOS against `f60b6a4` scripts (and 7 ISS-11 subtests fail locally against `69139fd` scripts). On commit `f89c732` ([CI run 50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129)), all 13 of 13 native CI jobs pass: 21 of 21 tests pass on Windows 11 ARM64, Windows Server 2025 x64, macOS 15 Apple Silicon and macOS 15 Intel (Python 3.11 and 3.13), and the README walkthrough passes 11 of 11 on Windows and 10 of 10 on macOS.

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

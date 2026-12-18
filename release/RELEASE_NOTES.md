# deepseek-delegate 0.1.0 (draft, not released)

A Claude Code skill that hands long reading to DeepSeek and lets Claude check the result.

**Release scope:** v0.1.0 targets **macOS** as its official release platform. **Windows** is included as **Preview** only. **Agent Orchestra** integration is **unsupported**.

## Highlights

- Setup commands that run as written, using a single Python environment with `requirements.txt` for PDF conversion and contact sheets.
  - **Recommended:** Python 3.13 (used by the README setup commands and macOS end-to-end validation).
  - **CI-tested (full install + 21/21 tests):** Python 3.11 and 3.13 across macOS (Apple Silicon and Intel) and hosted Windows Preview runners.
  - **Python 3.12:** binary wheels resolve on all four targets, but 3.12 has not been directly tested in CI.
  - **Not suitable for normal installation:** Python 3.9 and 3.15 fail `requirements.txt` installation on all platforms (`markitdown` requires `>=3.10,<3.15` and `pymupdf>=1.28` requires `>=3.10`, even though the stdlib-only MCP server script itself runs on 3.9). Python 3.10 and 3.14 are not CI-tested and lack binary wheels on at least one platform (Windows ARM64 for 3.10; macOS Intel and macOS 13 for 3.14).
- Text in any language works in tasks, file names and answers, including non-ASCII paths and Windows code pages.
- DeepSeek calls work with Python from python.org on macOS, and binary-only package installs work on Intel Macs.
- Regression tests (21 tests), a scripted README walkthrough, and a macOS end-to-end test.

## Security hardening (ISS-11)

- **Vault boundary check:** refuses a drive root, your home folder, or any folder above it as `DEEPSEEK_VAULT` (including case-insensitive aliases) before any request is sent.
- **HTTP redirect refusal:** refuses HTTP redirects (`301`, `302`, `303`, `307`, `308`) from the API endpoint so the `Authorization` header and API key cannot be forwarded to another address.
- **Clear security boundaries:** [SECURITY.md](../SECURITY.md) and [SKILL.md](../SKILL.md) separate script-enforced restrictions from settings and rule-only conventions, guarded by regression tests.
- **Connector ban kept:** `SKILL.md` continues to forbid connectors, and Agent Orchestra integration remains **unsupported** in v0.1.0 ([ISS-11](ISS-11-POLICY-PROPOSAL.md)).
- **OS-gated Keychain lookup:** the macOS `security` command is never started on non-macOS systems.

## Platform status

| Platform / environment | Status |
|---|---|
| macOS on Apple Silicon | **Official v0.1.0 target.** Full real-model end-to-end delegation verified, alongside native CI regression tests (21/21) and README walkthrough (10/10) |
| macOS on Intel | **Official v0.1.0 target.** Native CI regression tests (21/21), README walkthrough (10/10), and scripted Claude Code MCP calls verified; independent full real-model end-to-end delegation has not been established |
| Windows 11 ARM64 & Windows Server 2025 x64 (hosted CI) | **Preview only.** Automated tests (21/21) and scripted Claude Code walkthrough (11/11) pass on hosted CI; **real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows remains unverified** |
| Physical Windows 11 x64 & Windows 10 | **Preview only (not directly tested).** Only hosted Windows 11 ARM64 and Windows Server 2025 x64 have been run on CI |
| Agent Orchestra | **Unsupported** in v0.1.0 ([SECURITY.md](../SECURITY.md), [ISS-11](ISS-11-POLICY-PROPOSAL.md)) |

## Upgrade

Earlier copies used `python3` directly. Run `claude mcp remove deepseek` in the vault folder, then follow the README from step 2. Your stored key stays valid. If `DEEPSEEK_VAULT` previously pointed at your home folder, register a smaller project or notes folder instead.

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md), [SECURITY.md](../SECURITY.md), and the [changelog](../CHANGELOG.md).

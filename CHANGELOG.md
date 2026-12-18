# Changelog

## 0.1.0 — 19 December 2026

First versioned release. Official target: **macOS** (Apple Silicon fully tested including real-model end-to-end delegation; Intel verified on native CI with regression tests, setup walkthrough, and scripted Claude Code MCP calls — independent full real-model end-to-end delegation not established). **Windows** is listed as **Preview** (automated CI passes on hosted Windows 11 ARM64 and Windows Server 2025 x64; physical Windows 11 x64 testing and real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows remain unverified). **Agent Orchestra** integration is **unsupported** in v0.1.0.

### Fixed

- Windows: non-ASCII tasks and file names no longer crash the server or reach DeepSeek garbled (ISS-01, ISS-18).
- Windows: the command line no longer loses a paid answer that the system code page cannot show (ISS-18).
- Windows: `contact_sheet.py` no longer stops after the first sheet when the output path has characters outside the code page (ISS-16).
- All systems: an answer with an unpaired surrogate no longer crashes the command line, and a message that is not UTF-8 no longer stops the server.
- The missing-key error names `DEEPSEEK_API_KEY`, and the Keychain command only on macOS (ISS-06).
- The `claude mcp add` command in the README works as written (ISS-02).
- macOS: DeepSeek calls work with Python from python.org, which has no CA certificates after installation. They failed with `CERTIFICATE_VERIFY_FAILED`.
- macOS on Intel: the packages install. pip no longer tries to build `pymupdf` from source.

### Changed

- Setup uses a single Python environment and `requirements.txt`, with PDF support included (README commands use Python 3.13; CI tests Python 3.11 and 3.13; ISS-03, ISS-05).
- The README quotes vault paths and has download, check, settings, removal and troubleshooting steps (ISS-08, ISS-09, ISS-10).
- The skill runs its programs from that environment, so they no longer need to be on `PATH`.

### Added

- Windows setup instructions (ISS-15).
- Regression tests, a script that runs the README commands, and a paid end-to-end test.

### Security

- A drive, the home folder, or a folder above it is refused as the vault. **If `DEEPSEEK_VAULT` points at your home folder, choose a smaller folder.**
- HTTP redirects are refused. Python would have sent the API key to the new address.
- `SECURITY.md` and `SKILL.md` separate what the script enforces from settings and rules.
- The connector ban in `SKILL.md` is unchanged; Agent Orchestra integration remains unsupported in v0.1.0.
- The macOS `security` program is no longer started on other systems. On Windows, a file named `security.exe` in the current folder could have run.

# Windows validation

**Status: the automated native tests pass. One gate is open: a full delegation with a real DeepSeek answer and a real Claude model has not run on Windows.**

All results come from real Windows machines hosted by GitHub, not from a simulation. Code page: 1252, Python UTF-8 mode off.

## Systems

| System | Version | Python |
|---|---|---|
| Windows 11 Enterprise, ARM64 | 10.0.26200 | 3.11, 3.13 |
| Windows Server 2025, x64 | 10.0.26100 | 3.11, 3.13 |

The log shows `ProductName: Windows 10 Enterprise` for the first system. Windows 11 keeps that old registry value; build 26200 is Windows 11 25H2.

Claude Code 2.1.352, Windows PowerShell 5.1 and PowerShell 7, `markitdown` 0.1.10, `pymupdf` 2.3.

## Results

| Area | What ran | Windows 11 ARM64 | Server 2025 x64 |
|---|---|---|---|
| A. Installation and registration | README commands, verbatim, in a home folder with spaces and accents | PASS | PASS, both PowerShell versions |
| A. Key step | README step 4 with a typed false key | PASS | PASS |
| B. Unicode and file names | Vietnamese, Japanese, Chinese, emoji, and characters outside the basic plane, in tasks, files and answers | PASS | PASS |
| C. Paths | Spaces, Vietnamese, relative, nested, both slash types; junctions and `..` refused | PASS | PASS |
| D. PDF | Conversion, and a contact sheet in a non-ASCII folder | PASS | PASS |
| E. Errors | Missing key, HTTP 400 to 503, invalid replies, timeout, refused connection (local server) | PASS | PASS |
| E. Real API | TLS connection; DeepSeek refuses a false key | PASS | PASS |
| F. Claude Code through MCP | Real Claude Code, **scripted model**: calls the tool, gets DeepSeek's reply, writes a note | PASS | PASS |
| F. Real DeepSeek answer | Needs a key | **NOT RUN** | **NOT RUN** |
| F. Real Claude model follows `SKILL.md` | Needs a Claude login | **NOT RUN** | **NOT RUN** |

Logs: [Windows 11 tests](logs/ci-tests-windows-11-arm-3.13.log), [Windows 11 README](logs/ci-readme-windows-11-arm-powershell.log), [Server tests](logs/ci-tests-windows-2025-3.13.log), [Server README](logs/ci-readme-windows-2025-powershell.log). All jobs: [run 1](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50324222424), [run 2](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50324987485).

## The old bugs are confirmed on real Windows

The same jobs run the tests on the scripts from `f60b6a4`. There, 17 checks fail, with the system's own code page too. This confirms ISS-01, ISS-16 and ISS-18, which were only simulated before.

## Not covered

- Windows 10, and Windows 11 on x64.
- A normal user account. The hosted machines use an administrator.
- Paths over 260 characters with long paths turned off.
- A computer without the Visual C++ runtime. The hosted machines have it.

How to close the open gate: [PAID_E2E_REVIEW.md](PAID_E2E_REVIEW.md).

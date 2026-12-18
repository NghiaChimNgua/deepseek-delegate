# CI history

Results are added here and never changed. The full logs and checksums of every run are archived outside this repository, because GitHub deletes them after a time.

| Run | Commit | Date (UTC) | Result | What it tested |
|---|---|---|---|---|
| [50324222424](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50324222424) | `b1931d8` | 2026-12-18 | 13 of 13 | First native run |
| [50324987485](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50324987485) | `6b91096` | 2026-12-18 | 13 of 13 | Adds Claude Code with a scripted model, the Windows key step, and junctions. The `ci-*` files in [logs](logs) come from this run |
| [50325625641](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50325625641) | `69139fd` | 2026-12-18 | 13 of 13 | Documents updated |
| [50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129) | `f89c732` | 2026-12-18 | 13 of 13 | Adds the ISS-11 vault boundary check, HTTP redirect refusal, and three regression tests (21 of 21 tests on Windows 11 ARM64, Windows Server 2025 x64, macOS 15 Apple Silicon and Intel; 11 of 11 README checks on Windows, 10 of 10 on macOS) |

Updated 18 December 2026. Hosted Windows CI covers Windows 11 ARM64 and Windows Server 2025 x64 only (not physical Windows 11 x64), and uses a scripted model with a false key; real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows remains unverified.

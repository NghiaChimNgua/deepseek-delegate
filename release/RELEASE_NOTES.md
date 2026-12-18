# deepseek-delegate 0.1.0 (draft, not released)

A Claude Code skill that hands long reading to DeepSeek and lets Claude check the result.

## Highlights

- Setup commands that run as written, with one Python environment for everything.
- Text in any language works in tasks, file names and answers.
- DeepSeek calls work with Python from python.org on macOS, and the packages install on Intel Macs.
- Regression tests and an end-to-end test.

## Supported systems

| System | Status |
|---|---|
| macOS on Apple Silicon | Fully tested |
| macOS on Intel | Setup, tests and tool calls tested |
| Windows 11 on ARM64 | Setup, tests and tool calls tested. **Full use with Claude not tested yet** |
| Windows 11 on x64, Windows 10 | **Not tested.** Windows Server 2025 x64 passes the same tests as Windows 11 ARM64 |

## Upgrade

Earlier copies used `python3` directly. Run `claude mcp remove deepseek` in the vault folder, then follow the README from step 2. Your stored key stays valid.

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and the [changelog](../CHANGELOG.md).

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
| macOS on Apple Silicon | Tested |
| macOS on Intel | Tested under Rosetta only |
| Windows 10 and 11 | **Not tested yet.** Setup steps are included |

## Upgrade

Earlier copies used `python3` directly. Run `claude mcp remove deepseek` in the vault folder, then follow the README from step 2. Your stored key stays valid.

See [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) and the [changelog](../CHANGELOG.md).

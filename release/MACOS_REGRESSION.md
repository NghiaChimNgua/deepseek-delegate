# macOS regression

**Result: PASS on Apple Silicon.** Intel passes under Rosetta only; no Intel Mac was available.

## Environment

macOS 26.0 (25A354), Apple Silicon, Claude Code 2.1.352, Python 3.13.7 from python.org, `markitdown` 0.1.10, `pymupdf` 2.3 (Intel: 1.28.2).

## Results

| Check | Result | Log |
|---|---|---|
| Regression tests, Apple Silicon, Python 3.13 | 18 of 18 | [log](logs/macos-arm64-tests.log) |
| Regression tests, Intel Python 3.13 under Rosetta | 18 of 18 | [log](logs/macos-intel-rosetta.log) |
| Regression tests, Python 3.10 and 3.14 | 18 of 18 each | [log](logs/macos-other-pythons.log) |
| Server tests only, Apple Python 3.9.6 | 17 of 17 | same log |
| README walkthrough | 7 of 7 | [log](logs/macos-readme-walkthrough.log) |
| PDF conversion, Intel | Same output as Apple Silicon | [log](logs/macos-intel-rosetta.log) |
| Live call, `deepseek-flash`, both architectures | PASS | Intel: same log |
| Live call, `deepseek-v4-pro`, non-ASCII path | PASS | [log](logs/macos-live-calls.log) |
| Invalid key; file outside the vault | Refused with a clear error | same log |
| Full skill through Claude Code | 11 of 11 | [log](logs/macos-e2e-claude.log) |

The full skill run used a synthetic 82-page PDF: conversion (234 KB), contact sheet, DeepSeek through MCP, spot-check, note, index, and the unchanged PDF moved to `output/`.

## What this does not cover

- **Two README steps were not run as written:** `git clone` (the branch is not published) and the Keychain prompt (it needs a person). The live calls did read the key from the Keychain.
- **The live check (step 7)** ran with the same Python and script, but not through the README walkthrough.
- **The end-to-end run** used a temporary MCP configuration and a copy of `SKILL.md` that points at the test Python, to leave the computer's own installation alone. The walkthrough checks the registration command separately.
- **The account was not new.** The walkthrough used an empty home folder, not a new macOS user.
- **Compound shell commands** were refused by Claude Code's permission rules in the test. Claude then used single commands.

# Release checklist: v0.1.0

## Done

- [x] Release branch from `f60b6a4`; `main` and `orchestrator-testing` unchanged
- [x] Fixes for ISS-01, 02, 03, 05, 06, 08, 15, 16 and 18, with checks
- [x] Two new macOS blockers found and fixed
- [x] macOS on Apple Silicon: installation, MCP, Unicode, paths, PDF, end to end
- [x] No key or personal path in the branch

## Needed for a macOS and Windows release

- [ ] Authorise a push of `release/v0.1.0-cross-platform`
- [ ] Windows jobs pass: tests and README walkthrough
- [ ] Add the two secrets and pass the paid end-to-end job on Windows
- [ ] Check the key prompt and a long path by hand on Windows 10 or 11
- [ ] Update the Windows status in README, `WINDOWS_VALIDATION.md`, `KNOWN_LIMITATIONS.md` and `RELEASE_NOTES.md`

## Needed for any release

- [ ] Decide ISS-11, or keep Agent Orchestra listed as unsupported
- [ ] Run README steps 1 and 4 once by hand on macOS after the merge
- [ ] Set the release date in `CHANGELOG.md`
- [ ] Authorise merge, tag and publication

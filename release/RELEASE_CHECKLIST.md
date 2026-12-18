# Release checklist: v0.1.0

## Done

- [x] Release branch from `f60b6a4`; `main` and `orchestrator-testing` unchanged
- [x] Fixes for ISS-01, 02, 03, 05, 06, 08, 15, 16 and 18, with checks
- [x] Two new macOS blockers found and fixed
- [x] Workflow review: one branch, read-only, no secrets, no artifacts, pinned actions
- [x] Native tests on Windows 11 ARM64, Windows Server 2025 x64, and macOS on Apple Silicon and Intel
- [x] Full skill run with a real model on macOS
- [x] No key or personal path in the branch

## Needed for a macOS and Windows release

- [ ] Real DeepSeek answer on Windows: approve and set up the job in [PAID_E2E_REVIEW.md](PAID_E2E_REVIEW.md)
- [ ] Real Claude model on Windows: run `tests/e2e_claude.py` by hand on a Windows 10 or 11 computer
- [ ] Update the Windows status in README, `WINDOWS_SETUP.md`, `WINDOWS_VALIDATION.md`, `KNOWN_LIMITATIONS.md` and `RELEASE_NOTES.md`

## Needed for any release

- [ ] Native CI on the commit with the ISS-11 script checks (needs a push)
- [ ] Confirm that Agent Orchestra stays unsupported in v0.1.0 ([ISS-11](ISS-11-POLICY-PROPOSAL.md))
- [ ] Set the release date in `CHANGELOG.md`
- [ ] Authorise merge, tag and publication
- [ ] After the merge: run README steps 1 and 4 once by hand on macOS

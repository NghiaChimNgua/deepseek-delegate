# Release checklist: v0.1.0

- **Documentation date:** 18 December 2026 (Asia/Saigon)
- **Intended release scope:** macOS release, with Windows as **Preview** and Agent Orchestra integration **unsupported**. No public release has been published yet.

## Done

- [x] Release branch from `f60b6a4`; `main` and `orchestrator-testing` unchanged
- [x] Fixes for ISS-01, 02, 03, 05, 06, 08, 15, 16 and 18, with checks
- [x] Two new macOS blockers found and fixed
- [x] Partial ISS-11 remediation applied: vault boundary check, HTTP redirect refusal, enforced vs rule-only documentation, and three regression tests
- [x] Connector ban kept and Agent Orchestra integration confirmed unsupported for v0.1.0 ([ISS-11](ISS-11-POLICY-PROPOSAL.md))
- [x] Workflow review: one branch, read-only, no secrets, no artifacts, pinned actions
- [x] Native CI on `f89c732` ([run 50336980129](https://github.com/NghiaChimNgua/deepseek-delegate/actions/runs/50336980129)): 13 of 13 passed on hosted Windows 11 ARM64, Windows Server 2025 x64, and macOS 15 on Apple Silicon and Intel (21 of 21 tests each; prior CI runs preserved in [CI history](CI_HISTORY.md))
- [x] Full skill run with a real model on macOS
- [x] No key or personal path in the branch

## Open for a full macOS and Windows release (not required while Windows stays Preview)

- [ ] Real DeepSeek answer on Windows: approve and set up the job in [PAID_E2E_REVIEW.md](PAID_E2E_REVIEW.md)
- [ ] Real Claude → MCP → DeepSeek → Claude end-to-end delegation on Windows (remains unverified; run `tests/e2e_claude.py` by hand on a physical Windows 11 x64 or Windows 10 computer — hosted CI covers Windows 11 ARM64 and Windows Server 2025 x64 only)
- [ ] Update the Windows status in README, `WINDOWS_SETUP.md`, `WINDOWS_VALIDATION.md`, `KNOWN_LIMITATIONS.md` and `RELEASE_NOTES.md`

## Needed before publishing v0.1.0 (macOS release, Windows Preview)

- [ ] Review final documentation diff on `release/v0.1.0-cross-platform`
- [ ] Authorise merge, tag, release date, and GitHub publication (no public release has happened yet)
- [ ] After the merge: run README steps 1 and 4 once by hand on macOS

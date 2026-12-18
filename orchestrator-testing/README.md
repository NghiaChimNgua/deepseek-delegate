# Agent Orchestra Pre-Release Testing (`orchestrator-testing`)

This branch archives the Agent Orchestra pre-release compatibility benchmark for `NghiaChimNgua/deepseek-delegate` tested against unmodified commit `f60b6a4ed7ee99c80c817d200130af1a88244144` on **2026-12-17 – 2026-12-18 (Asia/Saigon, UTC+7)**.

All 6 upstream repository files (`README.md`, `SKILL.md`, `LICENSE`, `.gitignore`, `scripts/deepseek_mcp.py`, `scripts/contact_sheet.py`) remain **100% unmodified** on this branch (`main` is untouched at `f60b6a4`).

## Release Decision

**CONDITIONAL PASS for the code (macOS only). Commit `f60b6a4` as packaged is NOT APPROVED FOR RELEASE to students until the documentation blockers are fixed and re-tested.**

- **Code on macOS (`scripts/deepseek_mcp.py`, `scripts/contact_sheet.py`):** Passed MCP initialization, functional/boundary checks, Orchestra workflows, fault injection & recovery, and credential hygiene with zero source edits.
- **Blocking issues (docs only):**
  1. `README.md` Step 4 fails verbatim (`--env` consumes the server name `deepseek`; putting `deepseek` before `--env` passed end-to-end in `P5-K6`).
  2. No Agent Orchestra connector setup section, and `SKILL.md` forbids connectors (Orchestra's only local MCP registration route).
  3. Missing Python ≥ 3.10 requirement, `pip install 'markitdown[pdf]' pymupdf`, clone/`cd` instructions, quoted vault placeholder, and verification step.
  4. Needs an explicit **macOS-only** label (Windows was not tested on a device, and simulated Windows checks uncovered high-risk code-page encoding bugs).

## Summary of Results

| Phase | Scope | Result | Key Evidence |
|---|---|---|---|
| **Phase 0** | Baseline & provenance | Recorded | [benchmark/phase0/environment-manifest.json](benchmark/phase0/environment-manifest.json) |
| **Phase 1** | Orchestra MCP start-up & discovery | **10/10 PASS** | [benchmark/phase1/test-runs.csv](benchmark/phase1/test-runs.csv) |
| **Phase 2** | Functional (7 formats, sizes) & security boundaries | **20/20 PASS** (+ addendum: 5 PASS, 1 observation) | [benchmark/phase2/test-results.csv](benchmark/phase2/test-results.csv), [test-results-addendum.csv](benchmark/phase2/test-results-addendum.csv) |
| **Phase 3** | Orchestra conductor workflows (10 sequential + 3 concurrent + real restart) | **13/13 PASS** (after 1 retry of tasks 07–10) + **Restart PASS** | [benchmark/phase3/test-results.csv](benchmark/phase3/test-results.csv), [benchmark/phase3/restart/validation-2026-12-18.md](benchmark/phase3/restart/validation-2026-12-18.md) |
| **Phase 4** | Fault injection (20 cases) & conductor error handling (6 sessions) | **20/20 PASS**, **6/6 PASS** | [benchmark/phase4/test-results.csv](benchmark/phase4/test-results.csv), [conductor-results.csv](benchmark/phase4/conductor-results.csv) |
| **Phase 5** | Reproducibility (macOS student walkthrough, key routes, Claude Code & Orchestra routes, Windows static review) | macOS code/key routes **PASS**; README as written **FAIL**; Windows **untested / unsupported** | [benchmark/platform-matrix.md](benchmark/platform-matrix.md), [benchmark/phase5/student-sim/report.md](benchmark/phase5/student-sim/report.md), [benchmark/phase5/windows-review.md](benchmark/phase5/windows-review.md) |
| **Audit** | Independent audit against raw logs | 14 findings verified & corrected | [benchmark/audit-report.md](benchmark/audit-report.md) |

- **Valid real DeepSeek calls:** 64/65 succeeded (1 transient `IncompleteRead(0 bytes read)` in Phase 3 task 07).
- **Verified DeepSeek spend:** US$0.29425 across Phases 1–5 (conservative peak cache-miss pricing; under US$1.00 cap even including task 07 worst-case estimate).
- **Secret & privacy scan:** 0 credential matches across all files and session transcripts ([benchmark/final-secret-scan.json](benchmark/final-secret-scan.json)).

## Directory Layout

- [deepseek-delegate-prerelease-report.md](deepseek-delegate-prerelease-report.md) — Consolidated Phase 0–5 report.
- [benchmark/release-decision.md](benchmark/release-decision.md) — Formal release decision, rule checks, spend, and release conditions.
- [benchmark/platform-matrix.md](benchmark/platform-matrix.md) — macOS vs. Windows compatibility matrix.
- [benchmark/post-benchmark-issues.md](benchmark/post-benchmark-issues.md) — 18 post-benchmark issue drafts (bugs, UX, and docs).
- [benchmark/failure-log.md](benchmark/failure-log.md) — Upstream failures (`U#`), findings (`F#`), and harness notes (`H#`).
- [benchmark/fixture-grading.csv](benchmark/fixture-grading.csv) — Deterministic grading across all 92 test rows.
- [benchmark/audit-report.md](benchmark/audit-report.md) — Independent audit of the first draft.
- `benchmark/phase0/` – `benchmark/phase5/` — Phase CSVs, spend ledgers, summaries, and raw logs.
- `harness/` — Reproducible test harness and synthetic fixture generators (`phase0.py`, `p1_*`, `p2*`, `p3_*`, `p4_*`, `p5_keyroutes.py`, `final_checks.py`). Throwaway TLS certificates (`p4tls/`) are excluded.
- `sample-outputs/phase3-wiki/` — The 13 synthetic wiki notes produced by Phase 3 Orchestra conductor sessions.

## Sanitization Notes

- All local home paths were scrubbed to `/Users/<user>` before publishing.
- Real vault paths were never accessed and are redacted as `<real-vault-path-redacted>` in the Phase 0 connector inventory.
- Large generated synthetic fixtures (`vault/fixtures/`, ~9 MB) are omitted; run `harness/phase0.py`, `harness/p2_fixtures.py`, and `harness/p3_fixtures.py` to regenerate them deterministically.

#!/usr/bin/env python3
"""Final checks, run after the last live call:
  1. Secret scan: the DeepSeek key (read from the Keychain into memory, never printed), its last 8 characters, and
     "Bearer sk-" in every file under the benchmark roots, and in the Orchestra transcripts of every test/helper session.
     Third-party packages (venv*/ folders, Library/Caches) are counted separately.
  2. Claude usage archive: the usage block Orchestra reports for every session, saved as evidence for the cost figures.
Writes benchmark/final-secret-scan.json and benchmark/claude-usage.json.
"""
import datetime, json, subprocess
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
ROOTS = [ROOT / d for d in ("benchmark", "harness", "helper-project", "phase5", "orchestra-project", "vault", "outside")] + \
        [Path("/Users/<user>/.ao/data/artifacts/school-60")]
SESSIONS = [f"dd-prerelease-{i}" for i in range(1, 38)] + [f"dd-helpers-{i}" for i in range(1, 7)]


def third_party(p):
    return any(part.startswith("venv") for part in p.parts) or "Caches" in p.parts


def main():
    key = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "deepseek-api", "-w"],
                         capture_output=True, text=True).stdout.strip()
    assert key
    needles = {"full_key": key.encode(), "key_last8": key[-8:].encode(), "bearer_sk": b"Bearer sk-"}
    counts = {"project_files": 0, "third_party_files": 0}
    hits = []
    for r in ROOTS:
        for p in r.rglob("*"):
            if not p.is_file() or p.is_symlink():
                continue
            counts["third_party_files" if third_party(p) else "project_files"] += 1
            b = p.read_bytes()
            hits += [f"{n}:{p}" for n, v in needles.items() if v in b and p.name not in ("final_checks.py",)]
    usage, tr_ok, tr_hits = {}, 0, []
    for s in SESSIONS:
        r = subprocess.run(["ao", "call", "session.conversation", "--input", json.dumps({"sessionId": s, "limit": 500})],
                           capture_output=True, text=True, cwd="/tmp")
        if r.returncode != 0:
            usage[s] = {"error": r.stderr.strip()[:200]}
            continue
        tr_ok += 1
        if key in r.stdout or key[-8:] in r.stdout:
            tr_hits.append(s)
        c = json.loads(r.stdout)
        usage[s] = {"harness": c.get("harness"), "title": c.get("title"), "usage": c.get("usage")}
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    scan = {"ran_utc": now, "roots": [str(r) for r in ROOTS], **counts, "file_hits": hits,
            "sessions_requested": len(SESSIONS), "transcripts_read": tr_ok, "transcript_hits": tr_hits,
            "needles": list(needles), "script": "harness/final_checks.py"}
    (ROOT / "benchmark/final-secret-scan.json").write_text(json.dumps(scan, indent=1))
    (ROOT / "benchmark/claude-usage.json").write_text(json.dumps({"ran_utc": now, "sessions": usage}, indent=1))
    print(json.dumps({k: v for k, v in scan.items() if k != "roots"}))


if __name__ == "__main__":
    main()

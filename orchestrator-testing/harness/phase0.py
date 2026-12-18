#!/usr/bin/env python3
"""Phase 0: provenance, pristine copy, synthetic vault, fixtures. No API calls, no repo edits."""
import hashlib, json, os, platform, shutil, subprocess, sys, datetime
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
REPO, PRISTINE, VAULT = ROOT / "repo", ROOT / "pristine", ROOT / "vault"
OUT = ROOT / "benchmark" / "phase0"
OUT.mkdir(parents=True, exist_ok=True)


def run(*cmd, cwd=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=60)
        return (r.stdout or r.stderr).strip()
    except Exception as e:
        return f"unavailable: {e}"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pyinfo(exe):
    code = ("import sys,importlib.metadata as m\n"
            "def v(n):\n"
            "  try: return m.version(n)\n"
            "  except Exception: return None\n"
            "print(sys.version.split()[0]); print(sys.executable); print(v('pymupdf')); print(v('markitdown'))")
    out = run(exe, "-I", "-c", code).splitlines()
    keys = ["version", "executable", "pymupdf", "markitdown"]
    return dict(zip(keys, out)) if len(out) == 4 else {"error": " ".join(out)[:300]}


now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

# Repo provenance
tracked = run("git", "ls-files", cwd=REPO).splitlines()
hashes = {f: sha(REPO / f) for f in tracked}
status = run("git", "status", "--porcelain", "--ignored", cwd=REPO)
assert status == "", f"working tree not clean: {status}"

# Pristine copy (only if absent; never overwrite)
if not PRISTINE.exists():
    shutil.copytree(REPO, PRISTINE, symlinks=True)
assert all(sha(PRISTINE / f) == h for f, h in hashes.items()), "pristine copy differs"

# Synthetic vault
for d in ["raw", ".fulltext/test-course", "wiki", "output/test-course", "fixtures"]:
    (VAULT / d).mkdir(parents=True, exist_ok=True)

FACTS = {"codename": "BLUE-HERON-7", "budget": "48213", "owner": "Test Owner Alpha", "deadline": "2031-04-09"}
md = f"""# Synthetic fixture: Project record

This file is synthetic test data for the deepseek-delegate pre-release test. It contains no personal data.

| Field | Value |
|---|---|
| Codename | {FACTS['codename']} |
| Budget units | {FACTS['budget']} |
| Owner | {FACTS['owner']} |
| Deadline | {FACTS['deadline']} |

Filler paragraph: the record lists four fields. Only the table is authoritative.
"""
fixtures = {
    "fixtures/phase1-known-answer.md": md,
    "fixtures/known-answer.txt": f"Codename: {FACTS['codename']}\nBudget units: {FACTS['budget']}\n",
    "fixtures/known-answer.csv": f"field,value\ncodename,{FACTS['codename']}\nbudget,{FACTS['budget']}\n",
    "fixtures/known-answer.tsv": f"field\tvalue\ncodename\t{FACTS['codename']}\nbudget\t{FACTS['budget']}\n",
    "fixtures/known-answer.json": json.dumps({"codename": FACTS["codename"], "budget": FACTS["budget"]}) + "\n",
    "fixtures/known-answer.tex": f"\\section{{Record}} Codename: {FACTS['codename']}. Budget units: {FACTS['budget']}.\n",
    "fixtures/known-answer.html": f"<html><body><p>Codename: {FACTS['codename']}</p><p>Budget units: {FACTS['budget']}</p></body></html>\n",
    "wiki/Map of Content.md": "# Map of Content (synthetic)\n",
    "raw/.keep": "", "wiki/.keep": "", "output/test-course/.keep": "", ".fulltext/test-course/.keep": "",
}
for rel, text in fixtures.items():
    p = VAULT / rel
    if not p.exists():
        p.write_text(text, encoding="utf-8")
fixture_sums = {str(p.relative_to(VAULT)): sha(p) for p in sorted(VAULT.rglob("*")) if p.is_file()}

# Answer key lives outside the vault so it can never be sent to DeepSeek.
(OUT / "fixture-answer-key.json").write_text(json.dumps({
    "fixtures/phase1-known-answer.md": FACTS,
    "phase1_task": "From the table in the file, return only the Codename value and the Budget units value, "
                   "formatted exactly as: CODENAME=<value>; BUDGET=<value>. No other text.",
    "phase1_expected_line": f"CODENAME={FACTS['codename']}; BUDGET={FACTS['budget']}",
}, indent=2))
(OUT / "fixture-checksums.sha256").write_text("".join(f"{h}  {f}\n" for f, h in fixture_sums.items()))
(OUT / "repo-file-hashes.sha256").write_text("".join(f"{h}  {f}\n" for f, h in hashes.items()))

pythons = {}
for exe in ["/Users/<user>/.pyenv/shims/python3", "/usr/bin/python3", "/opt/homebrew/bin/python3"]:
    if Path(exe).exists():
        pythons[exe] = pyinfo(exe)

manifest = {
    "generated_at": now,
    "phase": 0,
    "repository": {
        "url": run("git", "remote", "get-url", "origin", cwd=REPO),
        "branch": run("git", "branch", "--show-current", cwd=REPO),
        "commit_sha": run("git", "rev-parse", "HEAD", cwd=REPO),
        "commit_date": run("git", "log", "-1", "--format=%cI", cwd=REPO),
        "commit_subject": run("git", "log", "-1", "--format=%s", cwd=REPO),
        "working_tree_clean": status == "",
        "tracked_files": len(tracked),
        "clone_path": str(REPO), "pristine_copy": str(PRISTINE),
    },
    "os": {"product": run("sw_vers", "-productName"), "version": run("sw_vers", "-productVersion"),
           "build": run("sw_vers", "-buildVersion"), "kernel": platform.release(), "arch": platform.machine()},
    "python": {"shell_python3_on_PATH": run("python3", "-c", "import sys;print(sys.version.split()[0], sys.executable)"),
               "interpreters": pythons},
    "orchestra": {"ao_cli": run("ao", "version"),
                  "app_bundle_version": run("defaults", "read", "/Applications/Agent Orchestrator.app/Contents/Info",
                                            "CFBundleShortVersionString")},
    "agent": {"claude_code": run("claude", "--version")},
    "dependencies": {
        "deepseek_mcp.py": "standard library only (json, os, re, subprocess, sys, urllib, pathlib)",
        "markitdown_cli": run("markitdown", "--version"),
        "git": run("git", "--version"),
        "macos_security_cli": run("which", "security"),
    },
    "synthetic_vault": {"path": str(VAULT), "folders": ["raw/", ".fulltext/test-course/", "wiki/", "output/test-course/", "fixtures/"],
                        "files": len(fixture_sums)},
}
(OUT / "environment-manifest.json").write_text(json.dumps(manifest, indent=2))
print(json.dumps(manifest, indent=2))

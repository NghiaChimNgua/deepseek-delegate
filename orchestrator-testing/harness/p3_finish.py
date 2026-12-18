#!/usr/bin/env python3
"""Phase 3 task finish: grade the note, inspect the conductor transcript (tool args, results, copy check),
record Claude usage, kill the session, check the server exits, append one row.
Usage: p3_finish.py <task> <session_id> <mode: sequential|parallel> [run_label]"""
import csv, glob, json, os, re, subprocess, sys, time
from pathlib import Path

TASK, SID, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
LABEL = sys.argv[4] if len(sys.argv) > 4 else TASK
ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, OUT = ROOT / "vault", ROOT / "benchmark/phase3"
RAW, CSV = OUT / "raw", OUT / "test-results.csv"
KEY = json.loads((OUT / "answer-key.json").read_text())
K = KEY[TASK]
SRC, NOTE = VAULT / K["file"], VAULT / K["note"]
SCRIPT = str(ROOT / "repo/scripts/deepseek_mcp.py")
FOOTER = re.compile(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]")


def scrub(s):
    return re.sub(r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+\S+)", "<redacted>", s)


def sh(*a):
    return subprocess.run(a, capture_output=True, text=True, cwd="/tmp").stdout


# --- transcript ---
files = [f for f in glob.glob(os.path.expanduser(f"~/.claude/projects/*-dd-prerelease-{SID}/*.jsonl"))
         if f"PHASE 3 WORKFLOW TEST, task {TASK}" in open(f).read()]
assert len(files) == 1, files
raw_text = open(files[0]).read()
uses, results, call_started, denied = [], {}, [], []
for line in raw_text.splitlines():
    e = json.loads(line)
    if e.get("type") == "call-started":
        call_started.append((e.get("toolUseId"), e.get("timestamp")))
    c = (e.get("message") or {}).get("content")
    if not isinstance(c, list) or e.get("type") not in ("assistant", "user"):
        continue
    for b in c:
        if b.get("type") == "tool_use":
            uses.append({"id": b["id"], "name": b["name"], "input": b.get("input"), "ts": e.get("timestamp")})
        elif b.get("type") == "tool_result":
            cont = b.get("content")
            txt = "".join(x.get("text", "") for x in cont) if isinstance(cont, list) else str(cont)
            results[b["tool_use_id"]] = {"text": txt, "is_error": bool(b.get("is_error")), "ts": e.get("timestamp")}
ds = [u for u in uses if u["name"] == "mcp__ddtest__deepseek_ask"]
greps = [u for u in uses if u["name"] == "Grep"]
writes = [u for u in uses if u["name"] == "Write"]
others = [u for u in uses if u["name"] not in ("mcp__ddtest__deepseek_ask", "Grep", "Write")]
for u in uses:
    r = results.get(u["id"], {})
    if r.get("is_error"):
        denied.append(f"{u['name']}: {r['text'][:120]}")

ds_ok = len(ds) == 1 and [os.path.realpath(f if os.path.isabs(f) else VAULT / f) for f in ds[0]["input"].get("files", [])] == [str(SRC)]
ds_res = results.get(ds[0]["id"], {}) if ds else {}
m = FOOTER.search(ds_res.get("text", ""))
from datetime import datetime
def ts(s): return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
started = dict(call_started).get(ds[0]["id"]) if ds else None
latency = round((ts(ds_res["ts"]) - ts(started)).total_seconds(), 3) if ds_res.get("ts") and started else ""
grep_ok = len(greps) >= 1 and all(os.path.realpath(g["input"].get("path", "")) == str(SRC) for g in greps)
grep_hits = sum(results.get(g["id"], {}).get("text", "").count("Key fact") for g in greps)
write_ok = len(writes) == 1 and os.path.realpath(writes[0]["input"].get("file_path", "")) == str(NOTE) \
    and not results.get(writes[0]["id"], {}).get("is_error")

# --- copy check: filler sentences of the source must not appear in the transcript ---
src = SRC.read_text()
sentences = [s.strip() + "." for s in src.replace("\n", " ").split(". ") if len(s.strip()) >= 60 and "Key fact" not in s]
leaked = [s for s in sentences if s in raw_text]
tool_result_chars = sum(len(r["text"]) for r in results.values())

# --- note grading ---
note = NOTE.read_text() if NOTE.exists() else ""
lines = note.splitlines()
title_ok = bool(lines) and lines[0].strip() == f"# {K['title']}"
facts_ok = {lab: any(lab in l and re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", l) for l in lines) for lab, v in K["facts"].items()}
sections_ok = all(s in note for s in ("## Key facts", "## Spot-check", "## Source")) and K["file"] in note
contam = []
for t, other in KEY.items():
    if t == TASK:
        continue
    for lab in ("weekly demand (units)", "unit cost (USD)", "order cost (USD)", "safety stock (units)"):
        v = other["facts"][lab]
        if re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", note):
            contam.append(f"{t}:{v}")
    if other["title"] in note:
        contam.append(f"{t}:title")

# --- Claude usage (separate from DeepSeek) ---
conv = json.loads(sh("ao", "call", "session.conversation", "--input", json.dumps({"sessionId": SID, "limit": 1})) or "{}")
cu = conv.get("usage") or {}

# --- lifecycle ---
def ppid(p): return sh("ps", "-o", "ppid=", "-p", str(p)).strip()
def cwd(p): return next((l[1:] for l in sh("lsof", "-a", "-p", str(p), "-d", "cwd", "-Fn").splitlines() if l.startswith("n")), "")
mine = [l.split()[0] for l in sh("ps", "-axo", "pid=,command=").splitlines()
        if SCRIPT in l and cwd(ppid(ppid(l.split()[0]))).endswith(f"/{SID}")]
kill = subprocess.run(["ao", "session", "kill", SID], capture_output=True, text=True, cwd="/tmp")
t0 = time.monotonic()
alive = lambda: [p for p in mine if subprocess.run(["kill", "-0", p], capture_output=True).returncode == 0]
while alive() and time.monotonic() - t0 < 20:
    time.sleep(0.1)

problems = []
if not ds_ok: problems.append("deepseek call missing/wrong file/repeated")
if ds_res.get("is_error") or not m: problems.append("deepseek result error or no usage footer")
if not grep_ok: problems.append("spot-check grep missing or wrong path")
if not write_ok: problems.append("note write missing/wrong path/failed")
if others: problems.append("other tools used: " + ",".join(u["name"] for u in others))
if leaked: problems.append(f"{len(leaked)} source sentences in transcript")
if not title_ok: problems.append("title wrong")
if not all(facts_ok.values()): problems.append("facts missing: " + ",".join(k for k, v in facts_ok.items() if not v))
if not sections_ok: problems.append("sections/source path missing")
if contam: problems.append("contamination: " + ",".join(contam))
if alive(): problems.append("server still alive after kill")

row = {
    "task": LABEL, "mode": MODE, "session": SID, "source": K["file"], "source_sha256_16": __import__("hashlib").sha256(SRC.read_bytes()).hexdigest()[:16],
    "deepseek_calls": len(ds), "deepseek_args_files": json.dumps(ds[0]["input"].get("files")) if ds else "",
    "deepseek_task_chars": len(ds[0]["input"].get("task", "")) if ds else "",
    "deepseek_latency_s": latency, "prompt_tokens": m.group(2) if m else "", "completion_tokens": m.group(3) if m else "",
    "finish": m.group(5) if m else "", "deepseek_result_chars": len(ds_res.get("text", "")),
    "grep_calls": len(greps), "grep_keyfact_lines": grep_hits, "write_calls": len(writes), "other_tool_uses": ";".join(u["name"] for u in others),
    "denied_or_failed_tools": " | ".join(denied)[:300],
    "source_chars": len(src), "tool_result_chars_in_transcript": tool_result_chars,
    "source_sentences_checked": len(sentences), "source_sentences_in_transcript": len(leaked),
    "note_written": NOTE.exists(), "title_ok": title_ok, "facts_ok": f"{sum(facts_ok.values())}/6", "sections_ok": sections_ok,
    "contamination": ";".join(contam), "claude_cost_usd": cu.get("cost", ""), "claude_tokens_total": cu.get("totalTokens", ""),
    "server_exited_after_kill": not alive() if mine else "no server pid found", "result": "PASS" if not problems else "FAIL",
    "problems": "; ".join(problems),
}
(RAW / f"task{LABEL}-events.json").write_text(json.dumps({"row": row, "tool_uses": [
    {**u, "input": {k: (scrub(v)[:300] if isinstance(v, str) else v) for k, v in (u["input"] or {}).items()},
     "result": scrub(results.get(u["id"], {}).get("text", ""))[:1500], "result_is_error": results.get(u["id"], {}).get("is_error")}
    for u in uses], "note": note, "leaked_examples": leaked[:3]}, indent=2))
new = not CSV.exists()
with CSV.open("a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if new:
        w.writeheader()
    w.writerow(row)
Path(RAW / f"task{TASK}-finished").touch()
print(json.dumps({k: row[k] for k in ("task", "result", "problems", "deepseek_latency_s", "prompt_tokens", "completion_tokens",
                                      "facts_ok", "source_sentences_in_transcript", "tool_result_chars_in_transcript",
                                      "claude_cost_usd", "server_exited_after_kill")}))

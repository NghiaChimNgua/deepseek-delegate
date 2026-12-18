#!/usr/bin/env python3
"""Phase 1 attempt finish: extract scrubbed tool events from the session transcript, grade, kill the
session, check the upstream server process exits, append one row to test-runs.csv.

Usage: p1_finish.py <attempt> <session_id> <approved_by>
Only tool events are kept: system prompts and personal context in the transcript are never copied.
"""
import csv, datetime, glob, json, os, re, subprocess, sys, time
from pathlib import Path

N, SID, APPROVED_BY = int(sys.argv[1]), sys.argv[2], sys.argv[3]
ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
RAW, CSV = ROOT / "benchmark/phase1/raw", ROOT / "benchmark/phase1/test-runs.csv"
KEY = json.loads((ROOT / "benchmark/phase0/fixture-answer-key.json").read_text())
SCRIPT = str(ROOT / "repo/scripts/deepseek_mcp.py")
TOOL = "mcp__ddtest__deepseek_ask"
tag = f"attempt{N:02d}"


def scrub(s):
    return re.sub(r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+\S+)", "<redacted>", s)


def ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def ppid(pid):
    return subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()


def cwd(pid):
    out = subprocess.run(["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], capture_output=True, text=True).stdout
    return next((l[1:] for l in out.splitlines() if l.startswith("n")), "")


def server_procs():
    """Upstream server processes of THIS session: server -> ao-mcp -> claude (cwd = session worktree)."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,lstart=,command="], capture_output=True, text=True).stdout
    mine = []
    for l in out.splitlines():
        if SCRIPT not in l or "grep" in l:
            continue
        claude = ppid(ppid(l.split()[0]))
        if claude and cwd(claude).endswith(f"/{SID}"):
            mine.append(l.strip())
    return mine


files = glob.glob(os.path.expanduser(f"~/.claude/projects/*-dd-prerelease-{SID}/*.jsonl"))
# Claude Code may leave tiny metadata-only .jsonl stubs beside the transcript; keep the one with the test prompt.
files = [f for f in files if "PRE-RELEASE TEST attempt" in open(f).read()]
assert len(files) == 1, f"transcript not found uniquely: {files}"
events, first_ts = [], None
tool_uses, call_started, results, final_text, other_tools = [], [], [], "", []
for line in open(files[0]):
    e = json.loads(line)
    t = e.get("timestamp")
    if t and not first_ts:
        first_ts = t
    if e.get("type") == "call-started":
        call_started.append(t)
        events.append({"ts": t, "event": "call-started", "name": e.get("name"), "input": e.get("input")})
    if e.get("type") == "attachment" and (e.get("attachment") or {}).get("type") == "hook_permission_decision":
        a = e["attachment"]
        events.append({"ts": t, "event": "permission_decision", "decision": a.get("decision"), "hook": a.get("hookEvent")})
    msg = e.get("message") or {}
    c = msg.get("content")
    if not isinstance(c, list) or e.get("type") not in ("assistant", "user"):
        continue
    for b in c:
        if b.get("type") == "tool_use":
            (tool_uses if b.get("name") == TOOL else other_tools).append(b.get("name"))
            if b.get("name") == TOOL:
                tool_use_ts = t
            events.append({"ts": t, "event": "tool_use", "name": b.get("name"), "input": b.get("input")})
        elif b.get("type") == "tool_result":
            content = b.get("content")
            text = "".join(x.get("text", "") for x in content) if isinstance(content, list) else str(content)
            results.append({"ts": t, "is_error": bool(b.get("is_error")), "text": scrub(text)})
            events.append({"ts": t, "event": "tool_result", "is_error": bool(b.get("is_error")), "text": scrub(text)})
        elif b.get("type") == "text" and e.get("type") == "assistant":
            final_text = b.get("text", "")
events.append({"ts": None, "event": "final_assistant_text", "text": scrub(final_text)})

res = results[0] if results else {}
answer = (res.get("text") or "").split("\n---\n")[0].strip()
footer = re.search(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]", res.get("text", ""))
m = re.search(r"TOOLS=(\d+):\s*(.*)", final_text)
tools_count = int(m.group(1)) if m else None
tools_names = m.group(2).strip() if m else ""
t_use = ts(globals().get("tool_use_ts"))
t_call = ts(call_started[0]) if call_started else None
t_res = ts(res.get("ts"))

# Lifecycle: kill the session, then check the upstream server process exits.
before = server_procs()
pids = [l.split()[0] for l in before]
alive = lambda: [p for p in pids if subprocess.run(["kill", "-0", p], capture_output=True).returncode == 0]
kill = subprocess.run(["ao", "session", "kill", SID], capture_output=True, text=True, cwd="/tmp")
t_kill = time.monotonic()
while alive() and time.monotonic() - t_kill < 20:
    time.sleep(0.1)
after = alive()  # tracked by PID, so an orphaned server (reparented to launchd) still counts as alive
exit_wait = round(time.monotonic() - t_kill, 2)

error_class = ""
if not results:
    error_class = "no_tool_call"
elif res["is_error"] or res["text"].startswith("ERROR"):
    error_class = "tool_error"
elif answer != KEY["phase1_expected_line"]:
    error_class = "wrong_answer"
if tools_count != 1 or TOOL not in tools_names:
    error_class = error_class or "discovery_mismatch"
if other_tools:
    error_class = error_class or "unexpected_tool_use"
ct = json.loads((RAW / f"{tag}-connector-test.json").read_text()) if (RAW / f"{tag}-connector-test.json").exists() else {}
ct_ok = ct.get("connector_test_exit") == 0 and "connected, 1 tools" in ct.get("connector_test_output", "")

row = {
    "test_id": f"P1-{N:02d}", "platform": "macOS 26.0 arm64", "session_id": SID,
    "orchestra_connector_test": "pass" if ct_ok else ("not_recorded" if not ct else "fail"),
    "connector_test_output": ct.get("connector_test_output", ""),
    "session_first_event_utc": first_ts, "tools_visible_count": tools_count, "tool_names": tools_names,
    "tool_use_utc": t_use.isoformat() if t_use else "", "approved_by": APPROVED_BY,
    "approval_utc": t_call.isoformat() if t_call else "", "tool_result_utc": t_res.isoformat() if t_res else "",
    "call_latency_s": round((t_res - t_call).total_seconds(), 3) if t_res and t_call else "",
    "use_to_result_s": round((t_res - t_use).total_seconds(), 3) if t_res and t_use else "",
    "is_error": res.get("is_error"), "answer": answer, "expected": KEY["phase1_expected_line"],
    "answer_exact_match": answer == KEY["phase1_expected_line"],
    "model": footer.group(1) if footer else "", "prompt_tokens": footer.group(2) if footer else "",
    "completion_tokens": footer.group(3) if footer else "", "reasoning_tokens": footer.group(4) if footer else "",
    "finish": footer.group(5) if footer else "", "cost": "not reported by tool (tokens only)",
    "other_tool_calls": ";".join(other_tools), "server_procs_before_kill": len(before),
    "session_kill_exit": kill.returncode, "server_procs_after_kill": len(after), "server_exit_wait_s": exit_wait,
    "error_class": error_class, "result": "PASS" if not error_class and ct_ok is not False else "FAIL",
}
if not ct_ok and ct:
    row["result"] = "FAIL"
(RAW / f"{tag}-events.json").write_text(json.dumps({"row": row, "server_procs_before_kill": before,
                                                     "kill_output": scrub(kill.stdout + kill.stderr), "events": events}, indent=2))
new = not CSV.exists()
with CSV.open("a", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(row))
    if new:
        w.writeheader()
    w.writerow(row)
print(json.dumps(row, indent=1))

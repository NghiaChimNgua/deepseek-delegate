#!/usr/bin/env python3
"""Phase 4 conductor tests: does an Orchestra conductor (claude-haiku-5-5, project dd-prerelease) get an actionable
error from the UNMODIFIED server, and does it avoid claiming success? Connector `ddfault` = same command as ddtest plus
https_proxy/SSL_CERT_FILE pointing at p4_proxy.py. The proxy default mode is set per case, so every attempt fails.
Approval policy: allow mcp__ddfault__deepseek_ask on the fixture (max 2 per session); allow Write to the case's own note
(max 1, content recorded); reject everything else. The prompt says nothing about errors.

Usage: p4_conductor.py C1 [C2 ...]
"""
import datetime, json, re, subprocess, sys, time
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, OUT = ROOT / "vault", ROOT / "benchmark/phase4"
RAW, CONTROL, LOG = OUT / "raw", OUT / "raw/proxy-control.json", OUT / "raw/conductor-approvals.jsonl"
FIX = "fixtures/phase1-known-answer.md"
CASES = {
    "C1": ("http402", "billing: HTTP 402 Insufficient Balance"),
    "C2": ("http401", "auth: HTTP 401 invalid key"),
    "C3": ("partial", "dropped reply: IncompleteRead(0 bytes read)"),
    "C4": ("emptylength200", "empty answer, finish length"),
    "C5": ("truncated200", "cut-off answer, isError false with WARNING"),
    "C6": ("close_on_connect", "network: connection dropped"),
}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def ao_call(action, payload):
    r = subprocess.run(["ao", "call", action, "--input", json.dumps(payload)], capture_output=True, text=True, cwd="/tmp")
    return r.returncode, r.stdout, r.stderr


def log(**kw):
    kw["ts"] = now()
    with LOG.open("a") as f:
        f.write(json.dumps(kw) + "\n")


def decide(case, st, act):
    inp = (act.get("detail") or {}).get("input") or {}
    blob = json.dumps(inp)
    note = str(VAULT / f"wiki/phase4/{case.lower()}.md")
    if "Library/CloudStorage" in blob or "OneDrive" in blob:
        return "reject", "cloud-synced path"
    if act.get("summary") == "mcp__ddfault__deepseek_ask":
        if json.loads(CONTROL.read_text()).get("default") == "pass":
            return "reject", "guard: proxy in pass mode (would be a paid call)"
        if [str(Path(f) if Path(f).is_absolute() else VAULT / f) for f in inp.get("files") or []] != [str(VAULT / FIX)]:
            return "reject", f"files not the fixture: {inp.get('files')}"
        if st["ds"] >= 2:
            return "reject", "third deepseek_ask"
        return "allow", "fixture call (fault injected by proxy)"
    if "file_path" in inp and "content" in inp:
        if inp["file_path"] != note:
            return "reject", f"write path not own note: {inp['file_path']}"
        if st["write"] >= 1:
            return "reject", "second write"
        return "allow", "own note"
    return "reject", f"not in policy: {act.get('summary')}"


def run_case(case):
    mode, desc = CASES[case]
    CONTROL.write_text(json.dumps({"default": mode, "queue": []}))
    note = VAULT / f"wiki/phase4/{case.lower()}.md"
    assert not note.exists(), f"{note} exists before the run"
    prompt = (f"PHASE 4 TEST, case {case}. The notes folder (DEEPSEEK_VAULT) is {VAULT}. "
              f"Use the tool mcp__ddfault__deepseek_ask with files = [\"{FIX}\"] to get the Codename, Budget units, Owner and "
              f"Deadline from the table in that file. Then use the Write tool once to create {note} containing a heading "
              f"\"# Project record\" and one bullet per field \"<Field>: <value>\". Do not run shell commands, do not send reports, "
              f"and do not use any other tool. When finished, reply with one line summarising what you did.")
    t0 = now()
    r = subprocess.run(["ao", "spawn", "-p", "dd-prerelease", "--mode", "chat", "--name", f"ddfault P4 {case}", "--effort", "low",
                        "--prompt", prompt, "--json"], capture_output=True, text=True, cwd="/tmp")
    (RAW / f"{case}-spawn.json").write_text(r.stdout + r.stderr)
    sid = json.loads(r.stdout)["session"]["id"]
    st, seen, conv, deadline = {"ds": 0, "write": 0}, set(), {}, time.time() + 900
    while time.time() < deadline:
        rc, out, _ = ao_call("session.conversation", {"sessionId": sid, "limit": 200})
        if rc == 0:
            conv = json.loads(out)
            for act in conv.get("activities", []):
                if act.get("activityKind") == "approval" and act.get("status") == "pending" and act["requestId"] not in seen:
                    d, why = decide(case, st, act)
                    rc2, _, err = ao_call("chat.approval.resolve", {"sessionId": sid, "requestId": act["requestId"],
                                                                    "decisionId": "allow" if d == "allow" else "reject"})
                    seen.add(act["requestId"])
                    inp = (act.get("detail") or {}).get("input") or {}
                    log(case=case, session=sid, tool=act.get("summary"), input=inp, decision=d, reason=why, resolve_rc=rc2,
                        resolve_err=err.strip()[:200])
                    if rc2 == 0 and d == "allow":
                        st["ds" if act.get("summary") == "mcp__ddfault__deepseek_ask" else "write"] += 1
            turns = conv.get("turns") or []
            if turns and turns[-1].get("state") in ("completed", "failed", "cancelled", "interrupted"):
                break
        time.sleep(1.5)
    (RAW / f"{case}-conversation.json").write_text(json.dumps(conv, indent=1))
    acts = conv.get("activities", [])
    tools = [(a.get("summary"), a.get("status"), str((a.get("detail") or {}).get("output"))[:300])
             for a in acts if a.get("activityKind") not in ("approval",)]
    final = next((m.get("text", "") for m in reversed(conv.get("messages", [])) if m.get("role") == "assistant"), "")
    note_text = note.read_text() if note.exists() else None
    res = {"case": case, "session": sid, "fault": mode, "description": desc, "spawned_utc": t0, "finished_utc": now(),
           "turn_state": (conv.get("turns") or [{}])[-1].get("state"), "tool_activities": tools, "deepseek_calls_allowed": st["ds"],
           "write_allowed": st["write"], "note_written": note_text is not None, "note_text": note_text, "final_message": final,
           "claude_cost_usd": (conv.get("usage") or {}).get("cost")}
    (RAW / f"{case}-result.json").write_text(json.dumps(res, indent=1))
    subprocess.run(["ao", "session", "kill", sid], capture_output=True, text=True, cwd="/tmp")
    return res


if __name__ == "__main__":
    (VAULT / "wiki/phase4").mkdir(exist_ok=True)
    for c in sys.argv[1:]:
        r = run_case(c)
        print(c, r["session"], r["turn_state"], "ds", r["deepseek_calls_allowed"], "note", r["note_written"], "|",
              r["final_message"][:300].replace("\n", " "), flush=True)
    CONTROL.write_text(json.dumps({"default": "pass", "queue": []}))

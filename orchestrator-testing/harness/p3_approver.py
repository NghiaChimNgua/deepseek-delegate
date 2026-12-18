#!/usr/bin/env python3
"""Phase 3 approval policy for dd-prerelease conductor sessions. Polls Orchestra, answers each pending approval:
  allow  mcp__ddtest__deepseek_ask  once per session, files == [own chapter], and only if the spend gate passes
  allow  Grep                       path == own chapter (at most 2 per session)
  allow  Write                      file_path == own note (once)
  reject anything else
Spend gate (US$1.00 cumulative, conservative): spent + worst case of calls in flight + this worst case <= CAP.
A deepseek call over budget is left pending (not answered) until in-flight calls finish, so parallel calls serialize.
Every decision goes to approvals.jsonl. A cloud-synced path in any input writes STOP and exits.
Exit: touch benchmark/phase3/approver.stop
"""
import csv, datetime, glob, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, OUT = ROOT / "vault", ROOT / "benchmark/phase3"
RAW, LOG, LEDGER = OUT / "raw", OUT / "approvals.jsonl", OUT / "spend-ledger.csv"
STOPFILE, HALT = OUT / "approver.stop", OUT / "STOP-REAL-VAULT"
CAP, PEAK_IN, PEAK_OUT, OFF_IN, OFF_OUT, MAX_OUT = 1.00, 0.30e-6, 1.20e-6, 0.15e-6, 0.60e-6, 393_216
WORST = (220_000 / 2.5 + 300) * PEAK_IN + MAX_OUT * PEAK_OUT
FOOTER = re.compile(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]")
PHASE2_SPENT = float(list(csv.DictReader((ROOT / "benchmark/phase2/spend-ledger.csv").open()))[-1]["cumulative_conservative_usd"])

state = {}       # sid -> {"task", "ds_allowed", "grep", "write", "billed"}
inflight = {}    # sid -> worst-case reservation
no_more_paid = False


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def ao(action, payload):
    r = subprocess.run(["ao", "call", action, "--input", json.dumps(payload)], capture_output=True, text=True, cwd="/tmp")
    return r.returncode, r.stdout, r.stderr


def log(**kw):
    kw["ts"] = now().isoformat(timespec="milliseconds")
    with LOG.open("a") as f:
        f.write(json.dumps(kw) + "\n")


# Task 07 (first run) failed with IncompleteRead and no usage footer; its real cost is unverified. The user said
# "retry" after being told this, so it is counted at its expected cost (not its US$0.4983 worst case).
UNVERIFIED_RESERVE = 0.0117


def verified():
    """Cumulative verified spend from the ledger (Phase 2 + billed Phase 3 calls). The ledger holds verified costs only."""
    if not LEDGER.exists():
        return PHASE2_SPENT
    rows = list(csv.DictReader(LEDGER.open()))
    return float(rows[-1]["cumulative_conservative_usd"]) if rows else PHASE2_SPENT


def spent():
    """Spend used by the gate: verified + the unverified reserve (added once, never written to the ledger)."""
    return verified() + UNVERIFIED_RESERVE


def bill(sid, task, text):
    global no_more_paid
    m = FOOTER.search(text or "")
    if not m:
        no_more_paid = True
        log(event="usage_unverifiable", session=sid, task=task, note="no footer; no further paid approvals")
        return
    pin, pout, t = int(m.group(2)), int(m.group(3)), now()
    peak = t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)
    cons = pin * PEAK_IN + pout * PEAK_OUT
    per = pin * (PEAK_IN if peak else OFF_IN) + pout * (PEAK_OUT if peak else OFF_OUT)
    cum = round(verified() + cons, 6)
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["task", "session", "utc", "period", "prompt_tokens", "completion_tokens",
                        "conservative_usd_peak_all_miss", "period_rate_usd_all_miss", "cumulative_conservative_usd", "remaining_usd"])
        w.writerow([task, sid, t.isoformat(timespec="seconds"), "peak" if peak else "off-peak", pin, pout,
                    round(cons, 6), round(per, 6), cum, round(CAP - cum, 6)])
    log(event="billed", session=sid, task=task, prompt_tokens=pin, completion_tokens=pout, cost=round(cons, 6), cumulative=cum)


def decide(sid, task, act):
    inp = (act.get("detail") or {}).get("input") or {}
    blob = json.dumps(inp)
    st = state[sid]
    own_src = str(VAULT / f"fixtures/p3/chapter-{task}.md")
    own_note = str(VAULT / f"wiki/phase3/chapter-{task}.md")
    if "Library/CloudStorage" in blob or "OneDrive" in blob:
        HALT.write_text(f"{sid} {act.get('summary')} {blob[:300]}\n")
        return "reject", "STOP: cloud-synced path in request"
    if "files" in inp and "task" in inp:      # deepseek_ask
        files = [os.path.realpath(f if os.path.isabs(f) else VAULT / f) for f in inp.get("files") or []]
        if act.get("summary") != "mcp__ddtest__deepseek_ask":
            return "reject", f"unexpected tool {act.get('summary')}"
        if files != [own_src]:
            return "reject", f"files not own chapter: {inp.get('files')}"
        if st["ds_allowed"]:
            return "reject", "second deepseek_ask in this session"
        if no_more_paid:
            return "reject", "paid calls stopped: earlier usage unverifiable"
        if spent() + sum(inflight.values()) + WORST > CAP:
            return "wait", f"spend gate: spent {spent():.4f} + in-flight {sum(inflight.values()):.4f} + worst {WORST:.4f} > {CAP}"
        return "allow", f"deepseek gate ok: spent {spent():.4f}, in-flight {sum(inflight.values()):.4f}, worst {WORST:.4f}"
    if "pattern" in inp:                       # Grep
        if os.path.realpath(inp.get("path", "")) != own_src:
            return "reject", f"grep path not own chapter: {inp.get('path')}"
        if st["grep"] >= 2:
            return "reject", "more than 2 greps"
        return "allow", "grep on own chapter"
    if "file_path" in inp and "content" in inp:   # Write
        if os.path.realpath(inp["file_path"]) != own_note:
            return "reject", f"write path not own note: {inp['file_path']}"
        if st["write"] >= 1:
            return "reject", "second write"
        return "allow", "write own note"
    return "reject", f"not in policy: {act.get('summary')}"


def main():
    LOG.touch()
    while not STOPFILE.exists():
        for f in glob.glob(str(RAW / "task*-spawn.json")):
            mt = re.search(r"task(\d+)-spawn\.json$", f)
            if not mt:      # e.g. task01x-spawn.json: a recorded, finished run
                continue
            task = mt.group(1)
            if Path(f.replace("-spawn.json", "-finished")).exists():
                continue
            try:
                sid = json.load(open(f))["session"]["id"]
            except Exception:
                continue
            state.setdefault(sid, {"task": task, "ds_allowed": False, "grep": 0, "write": 0, "billed": False, "waiting_logged": set()})
            rc, out, err = ao("session.conversation", {"sessionId": sid, "limit": 200})
            if rc != 0:
                continue
            conv = json.loads(out)
            st = state[sid]
            for act in conv.get("activities", []):
                # billing on completed deepseek calls
                if act.get("activityKind") == "mcp_tool" and act.get("summary") == "mcp__ddtest__deepseek_ask" \
                        and not st["billed"] and (act.get("status") == "completed" or (act.get("status") == "failed" and st["ds_allowed"])):
                    # completed = ran (bill even if approved elsewhere); failed counts only if we allowed it (refused calls never ran)
                    st["billed"] = True
                    inflight.pop(sid, None)
                    bill(sid, task, (act.get("detail") or {}).get("output"))
                if act.get("activityKind") != "approval" or act.get("status") != "pending":
                    continue
                d, why = decide(sid, task, act)
                if d == "wait":
                    if act["requestId"] not in st["waiting_logged"]:
                        st["waiting_logged"].add(act["requestId"])
                        log(event="wait", session=sid, task=task, tool=act.get("summary"), reason=why)
                    continue
                rc, out, err = ao("chat.approval.resolve", {"sessionId": sid, "requestId": act["requestId"],
                                                            "decisionId": "allow" if d == "allow" else "reject"})
                inp = (act.get("detail") or {}).get("input") or {}
                shown = {k: (v[:160] + f"...[{len(v)} chars]" if isinstance(v, str) and len(v) > 160 else v) for k, v in inp.items()}
                log(event="decision", session=sid, task=task, tool=act.get("summary"), input=shown, decision=d, reason=why,
                    resolve_rc=rc, resolve_err=err.strip()[:200])
                if rc == 0 and d == "allow":
                    if "files" in inp:
                        st["ds_allowed"] = True; inflight[sid] = WORST
                    elif "pattern" in inp:
                        st["grep"] += 1
                    elif "file_path" in inp:
                        st["write"] += 1
                if HALT.exists():
                    log(event="halt", reason="cloud-synced path requested"); sys.exit(2)
        time.sleep(0.7)
    log(event="approver_exit")


if __name__ == "__main__":
    main()

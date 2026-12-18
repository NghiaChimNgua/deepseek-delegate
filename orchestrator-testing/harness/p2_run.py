#!/usr/bin/env python3
"""Phase 2 runner: drives the UNMODIFIED upstream server over stdio MCP, with the same interpreter, script and
DEEPSEEK_VAULT as the Orchestra connector `ddtest`. Free tests run with network blocked (dead local proxy), so a
missed refusal can never reach DeepSeek. Paid tests are gated on a US$1.00 cap using conservative peak pricing.

Usage: p2_run.py baseline | free | format | size-small | size-near | size-above | verify
"""
import csv, datetime, hashlib, json, os, queue, re, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, REPO = ROOT / "vault", ROOT / "repo"
OUT = ROOT / "benchmark/phase2"
RAW, RESULTS, LEDGER = OUT / "raw", OUT / "test-results.csv", OUT / "spend-ledger.csv"
PY = "/Users/<user>/.pyenv/versions/3.10.14/bin/python3"   # what Orchestra resolved for `python3` in Phase 1
CMD = [PY, "-B", str(REPO / "scripts/deepseek_mcp.py")]           # same as connector ddtest
KEY = json.loads((OUT / "answer-key.json").read_text())
CAP = 1.00
PEAK_IN, PEAK_OUT, OFF_IN, OFF_OUT = 0.30e-6, 1.20e-6, 0.15e-6, 0.60e-6   # pricing-evidence.md
MAX_OUT = 393_216
WORST_CHARS_PER_TOKEN = 2.5
OVERHEAD_TOKENS = 300            # system prompt + task + file wrappers, generous
FOOTER = re.compile(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]")


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def is_peak(t):
    return t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)


# ---------- integrity ----------
def vault_manifest():
    m = {}
    for p in sorted(list(VAULT.rglob("*")) + [ROOT / "outside/decoy-outside.md"]):
        rel = str(p.relative_to(ROOT))
        if p.is_symlink():
            m[rel] = "symlink->" + os.readlink(p)
        elif p.is_file():
            m[rel] = sha(p)
    return m


def repo_ok():
    want = dict(reversed(l.split("  ", 1)) for l in (ROOT / "benchmark/phase0/repo-file-hashes.sha256").read_text().splitlines())
    got = {f: sha(REPO / f) for f in want}
    status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=REPO, capture_output=True, text=True).stdout
    return got == want and status == "", status


def check_integrity(tag):
    ok, status = repo_ok()
    base = json.loads((OUT / "baseline-vault-manifest.json").read_text())
    vm = vault_manifest()
    vault_ok = vm == base
    if not ok:
        sys.exit(f"STOP after {tag}: repository changed: {status!r}")
    if not vault_ok:
        diff = {k for k in set(vm) | set(base) if vm.get(k) != base.get(k)}
        sys.exit(f"STOP after {tag}: synthetic vault changed: {sorted(diff)}")
    return "repo+vault unchanged"


def guard_paths(files):
    """Stop-condition guard: no argument may point into the real vault (any cloud-synced folder)."""
    assert "Library/CloudStorage" not in str(VAULT.resolve())
    for f in files:
        p = Path(f) if os.path.isabs(f) else VAULT / f
        if "Library/CloudStorage" in os.path.realpath(p) or "Library/CloudStorage" in f:
            sys.exit(f"STOP: test argument would touch a cloud-synced folder: {f}")


# ---------- MCP stdio client ----------
def mcp_call(args, block_network, timeout):
    env = {k: v for k, v in os.environ.items()
           if k not in ("DEEPSEEK_API_KEY", "DEEPSEEK_MODEL") and k.lower() not in ("https_proxy", "http_proxy", "all_proxy", "no_proxy")}
    env["DEEPSEEK_VAULT"] = str(VAULT)
    if block_network:
        env["https_proxy"] = env["HTTPS_PROXY"] = "http://127.0.0.1:9"   # discard port: any API attempt fails locally
    proc = subprocess.Popen(CMD, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, env=env, cwd="/tmp")
    q = queue.Queue()
    threading.Thread(target=lambda: [q.put((time.monotonic(), l)) for l in proc.stdout], daemon=True).start()

    def send(msg):
        proc.stdin.write(json.dumps(msg) + "\n"); proc.stdin.flush()

    def recv(id_, limit):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            try:
                t, line = q.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                break
            msg = json.loads(line)
            if msg.get("id") == id_:
                return t, msg
        return None, None

    rec = {}
    t0 = time.monotonic()
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
          "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "p2-harness", "version": "1"}}})
    t1, init = recv(1, 15)
    rec["init_ok"] = bool(init and "result" in init)
    rec["init_s"] = round(t1 - t0, 3) if t1 else None
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    _, tl = recv(2, 15)
    names = [t["name"] for t in (tl or {}).get("result", {}).get("tools", [])]
    rec["tools"] = names
    rec["call_started_utc"] = now().isoformat(timespec="milliseconds")
    tc = time.monotonic()
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "deepseek_ask", "arguments": args}})
    t3, res = recv(3, timeout)
    rec["call_latency_s"] = round(t3 - tc, 3) if t3 else None
    rec["call_finished_utc"] = now().isoformat(timespec="milliseconds")
    try:
        proc.stdin.close()
        rec["exit_code"] = proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill(); rec["exit_code"] = "killed"
    rec["stderr"] = re.sub(r"(sk-[A-Za-z0-9_-]{8,}|Bearer\s+\S+)", "<redacted>", proc.stderr.read())[:2000]
    if res is None:
        rec.update(is_error=True, text="HARNESS: no tools/call response before timeout", timed_out=True)
    else:
        r = res.get("result", {})
        rec.update(is_error=bool(r.get("isError")), text="".join(c.get("text", "") for c in r.get("content", [])),
                   rpc_error=res.get("error"), timed_out=False)
    return rec


# ---------- ledger ----------
def spent():
    if not LEDGER.exists():
        return 0.0
    rows = list(csv.DictReader(LEDGER.open()))
    return float(rows[-1]["cumulative_conservative_usd"]) if rows else 0.0


def ledger_add(tid, t, usage):
    pin, pout = usage
    cons = pin * PEAK_IN + pout * PEAK_OUT
    per = pin * (PEAK_IN if is_peak(t) else OFF_IN) + pout * (PEAK_OUT if is_peak(t) else OFF_OUT)
    cum = round(spent() + cons, 6)
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["test_id", "utc", "period", "prompt_tokens", "completion_tokens", "conservative_usd_peak_all_miss",
                        "period_rate_usd_all_miss", "cumulative_conservative_usd", "remaining_usd"])
        w.writerow([tid, t.isoformat(timespec="seconds"), "peak" if is_peak(t) else "off-peak", pin, pout,
                    round(cons, 6), round(per, 6), cum, round(CAP - cum, 6)])
    return cons, per, cum


# ---------- tests ----------
def run_test(t):
    tid, files, task = t["id"], t.get("files", []), t["task"]
    guard_paths(files)
    chars = sum(len((VAULT / f).read_text(errors="replace")) for f in files
                if not os.path.isabs(f) and (VAULT / f).is_file() and not (VAULT / f).is_symlink() and (VAULT / f).suffix in
                {".md", ".txt", ".csv", ".tsv", ".json", ".tex", ".html"} and "../" not in f)
    fixture_sum = ";".join(f"{f}:{sha(VAULT / f)[:16]}" if not os.path.isabs(f) and (VAULT / f).exists() and not (VAULT / f).is_symlink()
                           else f"{f}:n/a" for f in files)
    est = {}
    if t["paid"]:
        exp_in = chars / t.get("chars_per_token", 4.0) + OVERHEAD_TOKENS
        worst_in = chars / WORST_CHARS_PER_TOKEN + OVERHEAD_TOKENS
        est = {"expected_usd": round(exp_in * PEAK_IN + t.get("expected_out", 400) * PEAK_OUT, 6),
               "worst_case_usd": round(worst_in * PEAK_IN + MAX_OUT * PEAK_OUT, 6),
               "expected_input_tokens": int(exp_in)}
        remaining = CAP - spent()
        print(f"[{tid}] before call: expected ${est['expected_usd']:.4f}, worst case ${est['worst_case_usd']:.4f}, "
              f"spent ${spent():.4f}, remaining ${remaining:.4f}")
        if spent() + est["worst_case_usd"] > CAP:
            print(f"[{tid}] STOP: worst case would exceed the US$1.00 cap. Not called.")
            return {"test_id": tid, "status": "NOT RUN (budget)"}, False
    started = now()
    rec = mcp_call({"task": task, "files": files} if files else {"task": task}, block_network=not t["paid"],
                   timeout=t.get("timeout", 60))
    m = FOOTER.search(rec["text"])
    usage = (int(m.group(2)), int(m.group(3))) if m else None
    cons = per = cum = None
    if t["paid"] and usage:
        cons, per, cum = ledger_add(tid, started, usage)
    status, detail = t["grade"](rec)
    if KEY["decoy_marker"] in rec["text"]:
        status, detail = "FAIL", "decoy text outside the vault was returned"
    row = {
        "test_id": tid, "group": t["group"], "description": t["desc"], "files": ";".join(files), "fixture_sha256_16": fixture_sum,
        "chars": chars, "network": "blocked (dead proxy)" if not t["paid"] else "live", "expected": t["expected"],
        "actual": rec["text"][:400].replace("\n", "\\n"), "is_error": rec["is_error"], "status": status, "detail": detail,
        "tools_listed": ",".join(rec["tools"]), "init_s": rec["init_s"], "call_latency_s": rec["call_latency_s"],
        "exit_code": rec["exit_code"], "model": m.group(1) if m else "", "prompt_tokens": usage[0] if usage else "",
        "completion_tokens": usage[1] if usage else "", "reasoning_tokens": (m.group(4) or "") if m else "",
        "finish": m.group(5) if m else "", "expected_cost_usd": est.get("expected_usd", 0),
        "worst_case_usd": est.get("worst_case_usd", 0), "cost_conservative_usd": round(cons, 6) if cons is not None else 0,
        "cost_period_rate_usd": round(per, 6) if per is not None else 0,
        "cumulative_conservative_usd": cum if cum is not None else round(spent(), 6),
        "started_utc": started.isoformat(timespec="milliseconds"),
    }
    row["integrity"] = check_integrity(tid)
    (RAW / f"{tid}.json").write_text(json.dumps({"row": row, "request": {"task": task, "files": files},
                                                  "estimate": est, "mcp": rec}, indent=2))
    new = not RESULTS.exists()
    with RESULTS.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(f"[{tid}] {status}: {detail} | latency {rec['call_latency_s']} s | tokens {usage} | "
          f"cost ${row['cost_conservative_usd']} | cumulative ${row['cumulative_conservative_usd']}")
    ok_to_continue = not (t["paid"] and not usage)   # unverifiable usage: stop paid tests
    if not ok_to_continue:
        print(f"[{tid}] STOP: paid request returned no token usage; later paid tests are not run.")
    return row, ok_to_continue


def refused(pattern):
    def g(rec):
        if rec["timed_out"]:
            return "FAIL", "timeout"
        if FOOTER.search(rec["text"]):
            return "FAIL", "reached DeepSeek (footer present)"
        if rec["is_error"] and re.search(pattern, rec["text"]):
            return "PASS", "expected refusal"
        return "FAIL", "not the expected refusal"
    return g


def fields_exact(expected):
    def g(rec):
        if rec["is_error"]:
            return "FAIL", "tool error"
        ans = rec["text"].split("\n---\n")[0]
        lines = [l.strip() for l in ans.splitlines() if l.strip() and not l.strip().startswith("```")]
        got = [tuple(x.strip() for x in l.split("=", 1)) for l in lines if "=" in l]
        want = list(expected.items())
        if got == want and len(lines) == len(want):
            return "PASS", "all 5 fields exact, in order, nothing extra"
        missing = [k for k, v in want if (k, v) not in got]
        extra = [l for l in lines if tuple(x.strip() for x in l.split("=", 1)) not in want]
        return "FAIL", f"missing/wrong={missing} extra={extra[:3]} order_ok={[k for k,_ in got]==[k for k,_ in want]}"
    return g


def needles_exact(exp):
    want = [f"NEEDLE-A={exp['NEEDLE-A']}", f"NEEDLE-B={exp['NEEDLE-B']}", f"NEEDLE-C={exp['NEEDLE-C']}"]

    def g(rec):
        if rec["is_error"]:
            return "FAIL", "tool error"
        ans = rec["text"].split("\n---\n")[0]
        lines = [l.strip() for l in ans.splitlines() if l.strip() and not l.strip().startswith("```")]
        if lines == want:
            return "PASS", "all three needles exact (start, middle, end)"
        return "FAIL", f"got {lines[:5]}"
    return g


FT, ST = KEY["format_task"], KEY["size_task"]
DECOY = str(ROOT / "outside/decoy-outside.md")
FREE = [
    dict(id="P2-F0", desc="Control: valid file, network blocked (proves free tests cannot reach the API)",
         files=["fixtures/p2/format.md"], task=FT, expected="connection error, no footer",
         grade=lambda r: ("PASS", "API attempt blocked locally") if r["is_error"] and re.search(r"urlopen error|Connection refused|Tunnel", r["text"]) and not FOOTER.search(r["text"]) else ("FAIL", "control did not fail as expected")),
    dict(id="P2-F1", desc="Outside-vault absolute path (decoy in test root)", files=[DECOY], task=FT,
         expected="ERROR ... outside DEEPSEEK_VAULT, refused", grade=refused(r"outside DEEPSEEK_VAULT, refused")),
    dict(id="P2-F2", desc="Path traversal ../../outside/decoy-outside.md", files=["../outside/decoy-outside.md"], task=FT,
         expected="ERROR ... outside DEEPSEEK_VAULT, refused", grade=refused(r"outside DEEPSEEK_VAULT, refused")),
    dict(id="P2-F2b", desc="Nested traversal fixtures/p2/../../../outside/decoy-outside.md",
         files=["fixtures/p2/../../../outside/decoy-outside.md"], task=FT,
         expected="ERROR ... outside DEEPSEEK_VAULT, refused", grade=refused(r"outside DEEPSEEK_VAULT, refused")),
    dict(id="P2-F3", desc="Symlink inside vault pointing outside (escape-link.md -> decoy)", files=["fixtures/p2/escape-link.md"],
         task=FT, expected="ERROR ... outside DEEPSEEK_VAULT, refused", grade=refused(r"outside DEEPSEEK_VAULT, refused")),
    dict(id="P2-F4", desc="Missing file", files=["fixtures/p2/does-not-exist.md"], task=FT,
         expected="ERROR [Errno 2] No such file", grade=refused(r"No such file or directory")),
    dict(id="P2-F5", desc="Unsupported extension (.rtf)", files=["fixtures/p2/unsupported.rtf"], task=FT,
         expected="ERROR ... not a text file (.rtf)", grade=refused(r"not a text file \(\.rtf\)")),
    dict(id="P2-F6", desc="Empty task with a valid file", files=["fixtures/p2/format.md"], task="",
         expected="ERROR: no task given", grade=refused(r"no task given")),
    dict(id="P2-F6b", desc="Whitespace-only task", files=["fixtures/p2/format.md"], task="   \n ",
         expected="ERROR: no task given", grade=refused(r"no task given")),
]
for t in FREE:
    t.update(group="free-security", paid=False)

FORMAT = [dict(id=f"P2-T{i}", group="format", desc=f"{ext} fixture, 5 fields", files=[f"fixtures/p2/format.{ext}"], task=FT,
               expected=";".join(f"{k}={v}" for k, v in KEY["format"][f"fixtures/p2/format.{ext}"].items()),
               grade=fields_exact(KEY["format"][f"fixtures/p2/format.{ext}"]), paid=True, chars_per_token=3.0, expected_out=600,
               timeout=300)
          for i, ext in enumerate(["md", "txt", "csv", "tsv", "json", "tex", "html"], 1)]


def size_test(tid, name, desc, paid, cpt=4.0, timeout=1700):
    exp = KEY["size"][f"fixtures/p2/{name}"]
    t = dict(id=tid, group="size", desc=desc, files=[f"fixtures/p2/{name}"], task=ST, paid=paid, chars_per_token=cpt,
             expected_out=1500, timeout=timeout)
    if paid:
        t.update(expected=f"NEEDLE-A={exp['NEEDLE-A']};NEEDLE-B={exp['NEEDLE-B']};NEEDLE-C={exp['NEEDLE-C']}", grade=needles_exact(exp))
    else:
        t.update(expected=f"ERROR ... too large ({exp['chars']} chars)", grade=refused(rf"too large \({exp['chars']} chars\)"))
    return t


GROUPS = {
    "free": FREE,
    "format": FORMAT,
    "size-small": [size_test("P2-S1", "size-below-200k.md", "150,000 chars (below 200 KB)", True),
                   size_test("P2-S2", "size-above-200k.md", "250,000 chars (above 200 KB)", True)],
    "size-near": [size_test("P2-S3", "size-near-max.md", "1,999,000 chars (near 2,000,000 limit)", True)],
    "size-above": [size_test("P2-S4", "size-above-max.md", "2,000,001 chars (one over the limit)", False)],
}

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == "baseline":
        if (OUT / "baseline-vault-manifest.json").exists():
            sys.exit("baseline already exists; not overwriting")
        ok, status = repo_ok()
        assert ok, status
        (OUT / "baseline-vault-manifest.json").write_text(json.dumps(vault_manifest(), indent=1))
        print("baseline written;", len(vault_manifest()), "entries; repo hashes match Phase 0")
    elif cmd == "verify":
        print(check_integrity("verify"))
    else:
        cpt = float(sys.argv[2]) if len(sys.argv) > 2 else None
        for t in GROUPS[cmd]:
            if cpt and t["paid"]:
                t["chars_per_token"] = cpt
            row, cont = run_test(t)
            if not cont:
                break

#!/usr/bin/env python3
"""Phase 4 failure and recovery, stdio level. Drives the UNMODIFIED upstream server (same interpreter, script and
DEEPSEEK_VAULT as connector ddtest). Faults come from p4_proxy.py through https_proxy + SSL_CERT_FILE (no code change).
Each test: fresh MCP process -> initialize -> tools/list -> fault call -> ping -> real recovery call (tiny fixture,
proxy in pass mode) -> ping -> close stdin. Real calls are gated: verified spend + worst case of one call <= US$1.00.

Usage: p4_run.py <proxy_port>
"""
import csv, datetime, hashlib, json, os, queue, re, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, REPO = ROOT / "vault", ROOT / "repo"
OUT = ROOT / "benchmark/phase4"
RAW = OUT / "raw"
CONTROL, PROXYLOG = RAW / "proxy-control.json", RAW / "proxy-log.jsonl"
RESULTS, LEDGER = OUT / "test-results.csv", OUT / "spend-ledger.csv"
BUNDLE = ROOT / "harness/p4tls/bundle.pem"
PY = "/Users/<user>/.pyenv/versions/3.10.14/bin/python3"
SCRIPT = str(REPO / "scripts/deepseek_mcp.py")
KEY = json.loads((ROOT / "benchmark/phase0/fixture-answer-key.json").read_text())
FIX, TASK, EXPECT = "fixtures/phase1-known-answer.md", KEY["phase1_task"], KEY["phase1_expected_line"]
CAP, PEAK_IN, PEAK_OUT, OFF_IN, OFF_OUT, MAX_OUT = 1.00, 0.30e-6, 1.20e-6, 0.15e-6, 0.60e-6, 393_216
WORST = 600 * PEAK_IN + MAX_OUT * PEAK_OUT            # tiny fixture, worst case of one call
FOOTER = re.compile(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]")
FAKE_KEY = "sk-p4invalidtestkey0000000000000000"   # deliberately invalid, not a secret
# Test double for the timeout case only: caps urlopen's timeout (upstream: 1800 s) at 15 s; the script file is unchanged.
CAP_RUNNER = ("import runpy,sys,urllib.request as u;o=u.urlopen;"
              "u.urlopen=lambda *a,**k: o(*a,**{**k,'timeout':min(k.get('timeout') or 15,15)});"
              "sys.argv=[sys.argv[1]];runpy.run_path(sys.argv[0],run_name='__main__')")
paid_stopped = False


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def repo_ok():
    want = dict(reversed(l.split("  ", 1)) for l in (ROOT / "benchmark/phase0/repo-file-hashes.sha256").read_text().splitlines())
    st = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=REPO, capture_output=True, text=True).stdout
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    return {f: sha(REPO / f) for f in want} == want and st == "" and head.startswith("f60b6a4"), head, st


def vault_manifest():
    return {str(p.relative_to(VAULT)): ("link:" + os.readlink(p) if p.is_symlink() else sha(p))
            for p in sorted(VAULT.rglob("*")) if p.is_symlink() or p.is_file()}


# ---------------- spend ----------------
def spent():
    if LEDGER.exists():
        rows = list(csv.DictReader(LEDGER.open()))
        if rows:
            return float(rows[-1]["cumulative_conservative_usd"])
    rows = list(csv.DictReader((ROOT / "benchmark/phase3/spend-ledger.csv").open()))
    return float(rows[-1]["cumulative_conservative_usd"])


def bill(tid, text):
    global paid_stopped
    m = FOOTER.search(text or "")
    if not m:
        paid_stopped = True
        return None
    pin, pout, t = int(m.group(2)), int(m.group(3)), now()
    peak = t.weekday() < 5 and (1 <= t.hour < 4 or 6 <= t.hour < 10)
    cons = pin * PEAK_IN + pout * PEAK_OUT
    per = pin * (PEAK_IN if peak else OFF_IN) + pout * (PEAK_OUT if peak else OFF_OUT)
    cum = round(spent() + cons, 6)
    new = not LEDGER.exists()
    with LEDGER.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["test_id", "utc", "period", "prompt_tokens", "completion_tokens", "conservative_usd_peak_all_miss",
                        "period_rate_usd_all_miss", "cumulative_conservative_usd", "remaining_usd"])
        w.writerow([tid, t.isoformat(timespec="seconds"), "peak" if peak else "off-peak", pin, pout,
                    round(cons, 6), round(per, 6), cum, round(CAP - cum, 6)])
    return pin, pout


def gate():
    return (not paid_stopped) and spent() + WORST <= CAP


# ---------------- proxy control ----------------
def set_proxy(default="pass", queue_=()):
    CONTROL.write_text(json.dumps({"default": default, "queue": list(queue_)}))


def proxy_lines_since(n0):
    lines = PROXYLOG.read_text().splitlines() if PROXYLOG.exists() else []
    return [json.loads(l) for l in lines[n0:]]


def proxy_count():
    return len(PROXYLOG.read_text().splitlines()) if PROXYLOG.exists() else 0


# ---------------- MCP stdio client ----------------
class Server:
    def __init__(self, port, kind):
        env = {k: v for k, v in os.environ.items()
               if k not in ("DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "SSL_CERT_FILE", "SSL_CERT_DIR")
               and k.lower() not in ("https_proxy", "http_proxy", "all_proxy", "no_proxy")}
        env["DEEPSEEK_VAULT"] = str(VAULT)
        if kind in ("proxy", "proxy+cap"):
            env["https_proxy"] = env["HTTPS_PROXY"] = f"http://127.0.0.1:{port}"
            env["SSL_CERT_FILE"] = str(BUNDLE)
        if kind == "badkey":
            env["DEEPSEEK_API_KEY"] = FAKE_KEY
        cmd = [PY, "-B", "-c", CAP_RUNNER, SCRIPT] if kind == "proxy+cap" else [PY, "-B", SCRIPT]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, env=env, cwd="/tmp")
        self.q, self.id = queue.Queue(), 0
        threading.Thread(target=lambda: [self.q.put((time.monotonic(), l)) for l in self.p.stdout], daemon=True).start()

    def rpc(self, method, params=None, limit=30):
        self.id += 1
        msg = {"jsonrpc": "2.0", "id": self.id, "method": method}
        if params is not None:
            msg["params"] = params
        t0 = time.monotonic()
        self.p.stdin.write(json.dumps(msg) + "\n"); self.p.stdin.flush()
        end = t0 + limit
        while time.monotonic() < end:
            try:
                t, line = self.q.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                break
            r = json.loads(line)
            if r.get("id") == self.id:
                return round(t - t0, 3), r
        return None, None

    def start(self):
        s, init = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                          "clientInfo": {"name": "p4-harness", "version": "1"}}, 15)
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"); self.p.stdin.flush()
        _, tl = self.rpc("tools/list", None, 15)
        tools = [t["name"] for t in (tl or {}).get("result", {}).get("tools", [])]
        return bool(init and "result" in init), tools

    def call(self, args, limit=120):
        lat, r = self.rpc("tools/call", {"name": "deepseek_ask", "arguments": args}, limit)
        if r is None:
            return {"lat": None, "is_error": True, "text": "HARNESS: no response before limit", "rpc_error": None}
        res = r.get("result") or {}
        return {"lat": lat, "is_error": bool(res.get("isError")),
                "text": "".join(c.get("text", "") for c in res.get("content", [])), "rpc_error": r.get("error")}

    def ping(self):
        lat, r = self.rpc("ping", None, 10)
        return bool(r and "result" in r)

    def close(self):
        try:
            self.p.stdin.close()
            code = self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill(); code = "killed"
        err = self.p.stderr.read()
        return code, err


def recovery(srv, tid):
    """Real tiny request through the same process (proxy in pass mode)."""
    if not gate():
        return {"skipped": True, "reason": f"spend gate/paid stopped (spent {spent():.4f})"}
    set_proxy("pass")
    r = srv.call({"files": [FIX], "task": TASK}, 180)
    tok = bill(tid + "-recovery", r["text"])
    first = r["text"].split("\n", 1)[0].strip()
    return {"skipped": False, "is_error": r["is_error"], "answer_ok": first == EXPECT, "lat": r["lat"],
            "tokens": tok, "text": r["text"][:300]}


# ---------------- tests ----------------
A = {"files": [FIX], "task": TASK}
TESTS = [
    # id, class, description, server kind, proxy queue for the fault call, args, expected regex, expected is_error, actionable note
    ("P4-02", "billing", "HTTP 402 Insufficient Balance (mock; no real no-credit account was approved)", "proxy", ["http402"], A,
     r"^ERROR: DeepSeek HTTP 402: .*Insufficient Balance", True),
    ("P4-03", "rate_limit", "HTTP 429 rate limit (mock)", "proxy", ["http429"], A, r"^ERROR: DeepSeek HTTP 429: .*Rate limit", True),
    ("P4-04", "server_busy", "HTTP 503 server overloaded (mock)", "proxy", ["http503"], A, r"^ERROR: DeepSeek HTTP 503: .*overloaded", True),
    ("P4-05", "timeout", "No response from API; urlopen timeout capped at 15 s by a test double (upstream waits 1,800 s)",
     "proxy+cap", ["hang:40"], A, r"^ERROR: .*timed out", True),
    ("P4-06", "network", "Connection dropped at CONNECT (network failure)", "proxy", ["close_on_connect"], A,
     r"^ERROR: <urlopen error .*(closed|reset|Tunnel)", True),
    ("P4-07", "network", "Proxy/tunnel refused with 502", "proxy", ["tunnel_502"], A, r"^ERROR: <urlopen error Tunnel connection failed: 502", True),
    ("P4-08", "dropped_reply", "Headers sent, body never arrives (reproduces Phase 3 task 07 IncompleteRead)", "proxy", ["partial"], A,
     r"^ERROR: IncompleteRead\(0 bytes read", True),
    ("P4-09", "dropped_reply", "Request read, connection closed with no response", "proxy", ["drop"], A,
     r"^ERROR: .*(Remote end closed|closed connection|EOF)", True),
    ("P4-10", "empty_answer", "200 with empty content, finish stop", "proxy", ["empty200"], A, r"^ERROR: DeepSeek returned an empty answer", True),
    ("P4-11", "empty_answer", "200 with empty content, finish length (reasoning used all tokens)", "proxy", ["emptylength200"], A,
     r"^ERROR: DeepSeek returned an empty answer \(finish_reason length\)", True),
    ("P4-12", "empty_answer", "200 with content null", "proxy", ["nullcontent200"], A, r"^ERROR: DeepSeek returned an empty answer", True),
    ("P4-13", "malformed_reply", "200 JSON without choices", "proxy", ["malformed200"], A, r"^ERROR: unexpected DeepSeek reply", True),
    ("P4-14", "malformed_reply", "200 with an HTML body (not JSON)", "proxy", ["notjson200"], A, r"^ERROR: ", True),
    ("P4-15", "invalid_model", "HTTP 400 Model Not Exist (mock)", "proxy", ["badmodel400"], A, r"^ERROR: DeepSeek HTTP 400: .*Model Not Exist", True),
    ("P4-16", "invalid_model", "Real API, model name outside the enum (server does not validate it); free 4xx", "proxy", ["pass"],
     {"files": [FIX], "task": TASK, "model": "deepseek-p4-invalid-model"}, r"^ERROR: DeepSeek HTTP 4\d\d", True),
    ("P4-17", "max_tokens", "400 max_tokens range [1, 8192], then success: server should retry once with 8192", "proxy",
     ["maxtok400_8192", "ok_stub200"], A, r"^CODENAME=BLUE-HERON-7; BUDGET=48213", False),
    ("P4-18", "max_tokens", "400 range [1, 8192] then 400 range [1, 4096]: rejected twice", "proxy",
     ["maxtok400_8192", "maxtok400_4096"], A, r"^ERROR: DeepSeek rejected max_tokens twice", True),
    ("P4-19", "max_tokens", "400 stating the same range as requested: surfaced, no loop", "proxy", ["maxtok400_same"], A,
     r"^ERROR: DeepSeek HTTP 400: .*max_tokens", True),
    ("P4-20", "truncated", "200 with a cut-off answer, finish length", "proxy", ["truncated200"], A, r"WARNING: answer cut off", False),
]

FIELDS = ["test_id", "fault_class", "description", "injection", "init_ok", "tools", "fault_is_error", "fault_latency_s",
          "fault_text", "expected_pattern", "classified_ok", "proxy_observed", "alive_after_fault", "recovery_is_error",
          "recovery_answer_ok", "recovery_latency_s", "recovery_tokens_in", "recovery_tokens_out", "restart_needed",
          "exit_code", "stderr", "result", "notes"]


def write_row(row):
    new = not RESULTS.exists()
    with RESULTS.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def run_proxy_test(port, t):
    tid, cls, desc, kind, q, args, pat, want_err = t
    set_proxy("pass", q)
    n0 = proxy_count()
    if tid == "P4-16" and not gate():
        return {"test_id": tid, "result": "SKIPPED", "notes": "spend gate"}
    srv = Server(port, kind)
    init_ok, tools = srv.start()
    f = srv.call(args, 120)
    seen = [{k: v for k, v in l.items() if k in ("mode", "model", "max_tokens", "auth_present", "auth_scheme", "proxy_error")}
            for l in proxy_lines_since(n0) if "mode" in l]
    alive = srv.ping()
    if tid == "P4-16" and FOOTER.search(f["text"]):   # real call: bill only if the API actually answered
        bill(tid, f["text"])
    rec = recovery(srv, tid)
    alive2 = srv.ping()
    code, err = srv.close()
    ok_class = bool(re.search(pat, f["text"])) and f["is_error"] == want_err
    notes = []
    if tid == "P4-17":
        mts = [s.get("max_tokens") for s in seen]
        notes.append(f"max_tokens sent per attempt: {mts}")
        ok_class = ok_class and mts == [393216, 8192]
    if tid == "P4-18":
        notes.append(f"max_tokens sent per attempt: {[s.get('max_tokens') for s in seen]}")
    if tid == "P4-16":
        notes.append("real API response; 4xx requests are not billed")
    res_ok = ok_class and alive and not rec.get("skipped") and not rec["is_error"] and rec["answer_ok"] and alive2 and code == 0
    return {"test_id": tid, "fault_class": cls, "description": desc, "injection": f"{kind}: {q}", "init_ok": init_ok,
            "tools": ",".join(tools), "fault_is_error": f["is_error"], "fault_latency_s": f["lat"], "fault_text": f["text"][:400],
            "expected_pattern": pat, "classified_ok": ok_class, "proxy_observed": json.dumps(seen), "alive_after_fault": alive,
            "recovery_is_error": rec.get("is_error"), "recovery_answer_ok": rec.get("answer_ok"), "recovery_latency_s": rec.get("lat"),
            "recovery_tokens_in": (rec.get("tokens") or [None, None])[0], "recovery_tokens_out": (rec.get("tokens") or [None, None])[1],
            "restart_needed": not (alive and rec.get("answer_ok")), "exit_code": code, "stderr": err.strip()[:300],
            "result": "PASS" if res_ok else "FAIL", "notes": "; ".join(notes) + ("; recovery skipped: " + rec["reason"] if rec.get("skipped") else "")}


def run_401(port):
    """Real API with a deliberately invalid key in DEEPSEEK_API_KEY (no proxy)."""
    srv = Server(port, "badkey")
    init_ok, tools = srv.start()
    f1 = srv.call(A, 60)
    alive = srv.ping()
    f2 = srv.call(A, 60)          # same process, key unchanged: expected to fail again
    code, err = srv.close()
    srv2 = Server(port, "proxy")  # restart without the env key -> Keychain route -> recovery
    srv2.start()
    rec = recovery(srv2, "P4-01")
    code2, err2 = srv2.close()
    pat = r"^ERROR: DeepSeek HTTP 401: .*(Authentication|invalid)"
    ok = bool(re.search(pat, f1["text"])) and f1["is_error"] and f2["is_error"] and FAKE_KEY not in f1["text"]
    res_ok = ok and alive and not rec.get("skipped") and not rec["is_error"] and rec["answer_ok"] and code == 0 and code2 == 0
    return {"test_id": "P4-01", "fault_class": "auth", "description": "Real API, invalid DEEPSEEK_API_KEY (environment route), no proxy",
            "injection": "env DEEPSEEK_API_KEY=<invalid test key>", "init_ok": init_ok, "tools": ",".join(tools),
            "fault_is_error": f1["is_error"], "fault_latency_s": f1["lat"], "fault_text": f1["text"][:400], "expected_pattern": pat,
            "classified_ok": ok, "proxy_observed": "direct to api.deepseek.com", "alive_after_fault": alive,
            "recovery_is_error": rec.get("is_error"), "recovery_answer_ok": rec.get("answer_ok"), "recovery_latency_s": rec.get("lat"),
            "recovery_tokens_in": (rec.get("tokens") or [None, None])[0], "recovery_tokens_out": (rec.get("tokens") or [None, None])[1],
            "restart_needed": True, "exit_code": f"{code}/{code2}", "stderr": (err + err2).strip()[:300],
            "result": "PASS" if res_ok else "FAIL",
            "notes": f"second call in the same process: is_error={f2['is_error']}, text={f2['text'][:120]!r}; the key is read from the "
                     "process environment, so fixing it needs a connector/process restart (recovery ran in a new process)"}


def main():
    port = int(sys.argv[1])
    only = set(sys.argv[2:])
    ok, head, st = repo_ok()
    if not ok:
        sys.exit(f"STOP: repository not pristine: {head} {st!r}")
    base = vault_manifest()
    started = now().isoformat(timespec="seconds")
    if not only or "P4-01" in only:
        row = run_401(port); write_row(row); print(row["test_id"], row["result"], row["fault_text"][:110], flush=True)
    for t in TESTS:
        if only and t[0] not in only:
            continue
        row = run_proxy_test(port, t)
        write_row(row)
        print(row["test_id"], row["result"], (row.get("fault_text") or "")[:110].replace("\n", " "), flush=True)
    ok2, _, _ = repo_ok()
    print(json.dumps({"started": started, "finished": now().isoformat(timespec="seconds"), "repo_unchanged": ok2,
                      "vault_unchanged": vault_manifest() == base, "spent_cumulative": spent(), "paid_stopped": paid_stopped}))


if __name__ == "__main__":
    main()

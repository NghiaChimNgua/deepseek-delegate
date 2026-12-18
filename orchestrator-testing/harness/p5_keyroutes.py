#!/usr/bin/env python3
"""Phase 5 key routes and simulated Windows conditions on macOS, against the UNMODIFIED upstream server (stdio MCP).
  K1  Keychain route, Apple /usr/bin/python3 3.9.6 (real call)
  K2  DEEPSEEK_API_KEY route with `security` unreachable (PATH without /usr/bin), pyenv 3.10.14 and Apple 3.9.6 (real calls)
  K3  no env key and no `security` command (what a Windows user without the env var sees; free, network blocked)
  K4  stdin decoded with a Windows ANSI code page (PYTHONIOENCODING=cp1258 / cp1252) vs UTF-8, non-ASCII task text;
      the proxy (mock ok_stub200) records the task text the server actually sent (free)
The real key is read from the Keychain into this process only and passed in the child environment; it is never printed
or written. Usage: p5_keyroutes.py <proxy_port>
"""
import csv, datetime, json, os, queue, re, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, OUT = ROOT / "vault", ROOT / "benchmark/phase5"
SCRIPT = str(ROOT / "repo/scripts/deepseek_mcp.py")
PY310, PY39 = "/Users/<user>/.pyenv/versions/3.10.14/bin/python3", "/usr/bin/python3"
BUNDLE, CONTROL, PROXYLOG = ROOT / "harness/p4tls/bundle.pem", ROOT / "benchmark/phase4/raw/proxy-control.json", ROOT / "benchmark/phase4/raw/proxy-log.jsonl"
KEYJ = json.loads((ROOT / "benchmark/phase0/fixture-answer-key.json").read_text())
FIX, TASK, EXPECT = "fixtures/phase1-known-answer.md", KEYJ["phase1_task"], KEYJ["phase1_expected_line"]
LEDGER = OUT / "spend-ledger.csv"
FOOTER = re.compile(r"\[deepseek (\S+) \| in (\d+) / out (\d+) tokens(?: \(reasoning (\d+)\))? \| finish (\S+)\]")
CAP, PEAK_IN, PEAK_OUT, OFF_IN, OFF_OUT = 1.00, 0.30e-6, 1.20e-6, 0.15e-6, 0.60e-6
WORST = 600 * PEAK_IN + 393_216 * PEAK_OUT
VI_TASK = "Trích xuất mã dự án và ngân sách từ bảng. Trả lời: CODENAME=<giá trị>; BUDGET=<giá trị>."


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def spent():
    for p in (LEDGER, ROOT / "benchmark/phase4/spend-ledger.csv"):
        if p.exists():
            rows = list(csv.DictReader(p.open()))
            if rows:
                return float(rows[-1]["cumulative_conservative_usd"])


def bill(tid, text):
    m = FOOTER.search(text or "")
    if not m:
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
        w.writerow([tid, t.isoformat(timespec="seconds"), "peak" if peak else "off-peak", pin, pout, round(cons, 6),
                    round(per, 6), cum, round(CAP - cum, 6)])
    return pin, pout


def base_env():
    env = {k: v for k, v in os.environ.items()
           if k not in ("DEEPSEEK_API_KEY", "DEEPSEEK_MODEL", "SSL_CERT_FILE", "SSL_CERT_DIR", "PYTHONIOENCODING", "PYTHONUTF8")
           and k.lower() not in ("https_proxy", "http_proxy", "all_proxy", "no_proxy")}
    env["DEEPSEEK_VAULT"] = str(VAULT)
    return env


def mcp(py, env, args, limit=120):
    p = subprocess.Popen([py, "-B", SCRIPT], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=env, cwd="/tmp")   # bytes mode: the harness itself always speaks UTF-8
    q = queue.Queue()
    threading.Thread(target=lambda: [q.put(l) for l in p.stdout], daemon=True).start()

    def send(m):
        p.stdin.write((json.dumps(m, ensure_ascii=False) + "\n").encode("utf-8")); p.stdin.flush()

    def recv(i, lim):
        end = time.monotonic() + lim
        while time.monotonic() < end:
            try:
                line = q.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                break
            m = json.loads(line.decode("utf-8"))
            if m.get("id") == i:
                return m
    send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                                                         "clientInfo": {"name": "p5", "version": "1"}}})
    init = recv(1, 15)
    send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    tl = recv(2, 15)
    t0 = time.monotonic()
    send({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "deepseek_ask", "arguments": args}})
    r = recv(3, limit)
    lat = round(time.monotonic() - t0, 3)
    p.stdin.close()
    try:
        code = p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill(); code = "killed"
    res = (r or {}).get("result") or {}
    return {"init_ok": bool(init and "result" in init), "tools": [t["name"] for t in (tl or {}).get("result", {}).get("tools", [])],
            "is_error": bool(res.get("isError")) if r else True, "text": "".join(c.get("text", "") for c in res.get("content", [])) if r else "no response",
            "lat": lat, "exit": code, "stderr": p.stderr.read().decode("utf-8", "replace").strip()[:300]}


def main():
    port = sys.argv[1]
    key = subprocess.run(["/usr/bin/security", "find-generic-password", "-s", "deepseek-api", "-w"],
                         capture_output=True, text=True).stdout.strip()
    assert key, "Keychain key not readable"
    rows = []

    def add(tid, desc, py, route, r, ok, note=""):
        tok = bill(tid, r["text"]) if FOOTER.search(r["text"]) and "mock" not in note else None
        leaked = key in json.dumps(r)
        rows.append({"test_id": tid, "description": desc, "python": py, "key_route": route, "init_ok": r["init_ok"],
                     "tools": ",".join(r["tools"]), "is_error": r["is_error"], "text": r["text"][:300].replace("\n", " | "),
                     "latency_s": r["lat"], "exit": r["exit"], "stderr": r["stderr"], "tokens_in": tok[0] if tok else "",
                     "tokens_out": tok[1] if tok else "", "key_in_output": leaked, "result": ("FAIL" if leaked else ok) if isinstance(ok, str) else ("PASS" if ok and not leaked else "FAIL"), "notes": note})
        print(tid, rows[-1]["result"], rows[-1]["text"][:120], flush=True)

    A = {"files": [FIX], "task": TASK}
    # K1 Keychain route on Apple Python 3.9.6 (stdio tools/call)
    assert spent() + WORST <= CAP
    r = mcp(PY39, base_env(), A)
    add("P5-K1", "Keychain route, stdio tools/call", "Apple 3.9.6", "Keychain (security)", r,
        not r["is_error"] and r["text"].split("\n")[0].strip() == EXPECT)
    # K2 env route with security unreachable
    for tid, py, name in (("P5-K2a", PY310, "pyenv 3.10.14"), ("P5-K2b", PY39, "Apple 3.9.6")):
        assert spent() + WORST <= CAP
        env = base_env(); env["DEEPSEEK_API_KEY"] = key; env["PATH"] = "/nonexistent-bin"
        r = mcp(py, env, A)
        add(tid, "DEEPSEEK_API_KEY route; PATH has no `security`, so only the env var can supply the key", name, "env DEEPSEEK_API_KEY", r,
            not r["is_error"] and r["text"].split("\n")[0].strip() == EXPECT)
    # K3 no key, no security (Windows-like), network blocked
    env = base_env(); env["PATH"] = "/nonexistent-bin"; env["https_proxy"] = env["HTTPS_PROXY"] = "http://127.0.0.1:9"
    r = mcp(PY310, env, A, 30)
    add("P5-K3", "No env key and no `security` command (simulated Windows without DEEPSEEK_API_KEY); network blocked",
        "pyenv 3.10.14", "none", r, r["is_error"] and "no DeepSeek API key" in r["text"],
        "message tells the user to run the macOS-only `security add-generic-password`; it does not mention DEEPSEEK_API_KEY")
    # K4 stdin code page simulation via proxy mock (free)
    for tid, enc in (("P5-K4a", None), ("P5-K4b", "cp1258"), ("P5-K4c", "cp1252")):
        CONTROL.write_text(json.dumps({"default": "ok_stub200", "queue": []}))
        n0 = len(PROXYLOG.read_text().splitlines())
        env = base_env(); env["https_proxy"] = env["HTTPS_PROXY"] = f"http://127.0.0.1:{port}"; env["SSL_CERT_FILE"] = str(BUNDLE)
        if enc:
            env["PYTHONIOENCODING"] = enc
        r = mcp(PY310, env, {"files": [FIX], "task": VI_TASK})
        sent = [json.loads(l) for l in PROXYLOG.read_text().splitlines()[n0:]]
        got = next((s.get("task") for s in sent if "task" in s), None)
        same = got == VI_TASK
        add(tid, f"Non-ASCII (Vietnamese) task, server stdin decoded as {enc or 'UTF-8 (macOS default)'}; mock API records the task it receives",
            "pyenv 3.10.14", "Keychain (mock API, no spend)", r, (same if not enc else ("TEXT INTACT" if same else "TEXT MANGLED")),
            f"mock; task received by API == task sent by client: {same}; received: {got!r}")
    CONTROL.write_text(json.dumps({"default": "pass", "queue": []}))
    with (OUT / "key-route-results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("spent_cumulative", spent())


if __name__ == "__main__":
    main()

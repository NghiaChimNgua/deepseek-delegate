#!/usr/bin/env python3
"""Phase 2 addendum: the plan items not run in the approved Phase 2 round. UNMODIFIED server over stdio MCP.
  P2-X1 multiple files in one call (live, tiny)
  P2-X2 no files, task only (live, tiny)
  P2-X3 invalid UTF-8 bytes in a .md fixture (live, tiny): no crash, readable text still extracted
  P2-X4 exactly 2,000,000 characters (mock API via p4_proxy ok_stub200, no spend): accepted and sent in full
Usage: p2x_run.py <proxy_port>
"""
import csv, hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import p5_keyroutes as k   # reuses its MCP client, spend ledger (phase5/spend-ledger.csv) and env setup

ROOT = k.ROOT
FX = k.VAULT / "fixtures/p2x"
OUT = ROOT / "benchmark/phase2/test-results-addendum.csv"


def make_fixtures():
    FX.mkdir(exist_ok=True)
    (FX / "non-utf8.md").write_bytes(b"# Synthetic non-UTF-8 fixture\n\nCodename: KITE-BYTES-88\nBroken bytes: \xff\xfe\xc3\x28 end.\nBudget units: 31415\n")
    head = "# Synthetic exact-limit fixture\n\nCodename: SWIFT-LIMIT-2000\n\n"
    filler = "Filler line for the exact two million character boundary test.\n"
    body = head + filler * ((2_000_000 - len(head)) // len(filler))
    body += "x" * (2_000_000 - len(body))
    assert len(body) == 2_000_000
    (FX / "exact-limit.md").write_text(body, encoding="utf-8")
    sums = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(FX.iterdir())}
    (ROOT / "benchmark/phase2/addendum-fixture-checksums.json").write_text(json.dumps(sums, indent=1))
    return sums


def main():
    port = sys.argv[1]
    sums = make_fixtures()
    rows = []

    def row(tid, desc, files, network, expected, r, ok, note=""):
        tok = k.bill(tid, r["text"]) if network == "live" else None
        rows.append({"test_id": tid, "description": desc, "files": ";".join(files), "network": network, "expected": expected,
                     "is_error": r["is_error"], "actual": r["text"][:300].replace("\n", " | "), "latency_s": r["lat"], "exit": r["exit"],
                     "stderr": r["stderr"][:200], "tokens_in": tok[0] if tok else "", "tokens_out": tok[1] if tok else "",
                     "status": "PASS" if ok else "FAIL", "notes": note})
        print(tid, rows[-1]["status"], rows[-1]["actual"][:120], flush=True)

    env_live = k.base_env()
    # X1 multiple files
    assert k.spent() + k.WORST <= k.CAP
    f = ["fixtures/p2/format.md", "fixtures/p2/format.txt"]
    r = k.mcp(k.PY310, env_live, {"files": f, "task": "Each file has a codename. Return exactly one line: MD=<codename from the .md file>; TXT=<codename from the .txt file>. No other text."})
    first = r["text"].split("\n")[0].strip()
    row("P2-X1", "Two files in one call", f, "live", "MD=ORCA-MD-11; TXT=LYNX-TXT-22", r, not r["is_error"] and first == "MD=ORCA-MD-11; TXT=LYNX-TXT-22")
    # X2 no files
    assert k.spent() + k.WORST <= k.CAP
    r = k.mcp(k.PY310, env_live, {"task": "Reply with exactly this text and nothing else: NOFILES-OK"})
    row("P2-X2", "No files, task only (files omitted)", [], "live", "NOFILES-OK", r, not r["is_error"] and r["text"].split("\n")[0].strip() == "NOFILES-OK",
        "the server sends the task alone; no refusal for a missing file list")
    # X3 invalid UTF-8
    assert k.spent() + k.WORST <= k.CAP
    f = ["fixtures/p2x/non-utf8.md"]
    r = k.mcp(k.PY310, env_live, {"files": f, "task": "Return exactly one line: CODENAME=<codename>; BUDGET=<budget units>. No other text."})
    row("P2-X3", "Invalid UTF-8 bytes (0xff 0xfe 0xc3 0x28) inside a .md file", f, "live", "CODENAME=KITE-BYTES-88; BUDGET=31415", r,
        not r["is_error"] and r["text"].split("\n")[0].strip() == "CODENAME=KITE-BYTES-88; BUDGET=31415" and r["exit"] == 0,
        "file is read with errors='replace'; invalid bytes become U+FFFD; no crash")
    # X4 exact limit via mock
    k.CONTROL.write_text(json.dumps({"default": "ok_stub200", "queue": []}))
    n0 = len(k.PROXYLOG.read_text().splitlines())
    env = k.base_env(); env["https_proxy"] = env["HTTPS_PROXY"] = f"http://127.0.0.1:{port}"; env["SSL_CERT_FILE"] = str(k.BUNDLE)
    f = ["fixtures/p2x/exact-limit.md"]
    r = k.mcp(k.PY310, env, {"files": f, "task": "Return the codename."}, 120)
    sent = [json.loads(l) for l in k.PROXYLOG.read_text().splitlines()[n0:]]
    uc = next((s.get("user_chars") for s in sent if "user_chars" in s), None)
    k.CONTROL.write_text(json.dumps({"default": "pass", "queue": []}))
    row("P2-X4", "Exactly 2,000,000 characters (limit is '> 2,000,000 refused'); mock API, no spend", f, "mock (ok_stub200)",
        "accepted; request carries the whole file", r, (not r["is_error"]) and uc is not None and uc >= 2_000_000,
        f"user message sent to the API: {uc} characters (file 2,000,000 + wrapper and task); 2,000,001 was refused in P2-S4")
    with OUT.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("fixtures", sums, "spent", k.spent())


if __name__ == "__main__":
    main()

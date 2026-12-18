#!/usr/bin/env python3
"""Phase 4 fault proxy. The upstream server's API_URL is hard-coded, so faults are injected without a code change:
the test process gets https_proxy=http://127.0.0.1:<port> and SSL_CERT_FILE=<bundle with a throwaway test CA>.

Per CONNECT, the mode comes from the control file (JSON {"default": mode, "queue": [mode, ...]}; queue entries are
used first, one per connection):
  pass                tunnel raw bytes to the real api.deepseek.com:443 (end-to-end TLS, real certificate)
  close_on_connect    close the client socket before answering CONNECT (network drop)
  tunnel_502          answer CONNECT with 502 Bad Gateway
  drop                TLS-terminate, read the request, close without any response
  partial             TLS-terminate, send 200 headers with Content-Length 1000 and no body, close
  hang:<s>            TLS-terminate, read the request, send nothing for <s> seconds, close
  <canned name>       TLS-terminate, read the request, send the canned response below
The Authorization header is never logged: only whether it was present and its scheme.

Usage: p4_proxy.py <port> <control.json> <log.jsonl>
"""
import json, socket, ssl, sys, threading, time, datetime
from pathlib import Path

TLS = Path(__file__).with_name("p4tls")
UPSTREAM = ("api.deepseek.com", 443)


def err(msg, typ="invalid_request_error"):
    return {"error": {"message": msg, "type": typ, "param": None, "code": "invalid_request_error"}}


def completion(content, finish="stop", pin=266, pout=20, reasoning=None):
    usage = {"prompt_tokens": pin, "completion_tokens": pout, "total_tokens": pin + pout}
    if reasoning is not None:
        usage["completion_tokens_details"] = {"reasoning_tokens": reasoning}
    return {"id": "mock-p4", "object": "chat.completion", "model": "deepseek-flash",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": finish}],
            "usage": usage}


CANNED = {  # name: (status, reason, body: dict or str, content-type)
    "http401": (401, "Unauthorized", err("Authentication Fails, Your api key: ****0000 is invalid", "authentication_error"), "application/json"),
    "http402": (402, "Payment Required", err("Insufficient Balance", "unknown_error"), "application/json"),
    "http429": (429, "Too Many Requests", err("Rate limit reached for requests", "rate_limit_error"), "application/json"),
    "http503": (503, "Service Unavailable", err("Server overloaded, please try again later", "service_unavailable_error"), "application/json"),
    "badmodel400": (400, "Bad Request", err("Model Not Exist"), "application/json"),
    "maxtok400_8192": (400, "Bad Request", err("Invalid max_tokens value, the valid range of max_tokens is [1, 8192]"), "application/json"),
    "maxtok400_4096": (400, "Bad Request", err("Invalid max_tokens value, the valid range of max_tokens is [1, 4096]"), "application/json"),
    "maxtok400_same": (400, "Bad Request", err("Invalid max_tokens value, the valid range of max_tokens is [1, 393216]"), "application/json"),
    "empty200": (200, "OK", completion("", "stop", pout=0), "application/json"),
    "emptylength200": (200, "OK", completion("", "length", pout=393216, reasoning=393216), "application/json"),
    "nullcontent200": (200, "OK", completion(None, "stop", pout=0), "application/json"),
    "truncated200": (200, "OK", completion("CODENAME=BLUE-HERON-7; BUD", "length", pout=8192, reasoning=8180), "application/json"),
    "malformed200": (200, "OK", {"id": "mock-p4", "object": "chat.completion"}, "application/json"),
    "notjson200": (200, "OK", "<html><body><h1>502 Bad Gateway</h1></body></html>", "text/html"),
    "ok_stub200": (200, "OK", completion("CODENAME=BLUE-HERON-7; BUDGET=48213", "stop", pout=20), "application/json"),
}

lock = threading.Lock()
counter = [0]


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds")


def next_mode(control):
    with lock:
        c = json.loads(control.read_text())
        if c.get("queue"):
            mode = c["queue"].pop(0)
            control.write_text(json.dumps(c))
        else:
            mode = c.get("default", "pass")
        counter[0] += 1
        return mode, counter[0]


def log(path, **kw):
    kw["ts"] = now()
    with lock, open(path, "a") as f:
        f.write(json.dumps(kw) + "\n")


def read_head(sock):
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = sock.recv(65536)
        if not chunk:
            break
        buf += chunk
    return buf


def read_request(tls):
    buf = read_head(tls)
    head, _, body = buf.partition(b"\r\n\r\n")
    lines = head.decode("latin-1").split("\r\n")
    headers = {k.strip().lower(): v.strip() for k, v in (l.split(":", 1) for l in lines[1:] if ":" in l)}
    n = int(headers.get("content-length", "0"))
    while len(body) < n:
        chunk = tls.recv(65536)
        if not chunk:
            break
        body += chunk
    info = {"request_line": lines[0] if lines else "", "auth_present": "authorization" in headers,
            "auth_scheme": headers.get("authorization", "").split(" ")[0] if "authorization" in headers else None,
            "body_bytes": len(body)}
    try:
        j = json.loads(body.decode("utf-8"))
        user = next((m["content"] for m in j.get("messages", []) if m.get("role") == "user"), "")
        info.update(model=j.get("model"), max_tokens=j.get("max_tokens"), stream=j.get("stream"),
                    task=user.rsplit("TASK:\n", 1)[-1][:300], user_chars=len(user))
    except Exception as e:
        info["body_parse_error"] = repr(e)[:200]
    return info


def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def handle(client, control, logpath, ctx):
    mode, n = next_mode(control)
    rec = {"conn": n, "mode": mode}
    try:
        head = read_head(client).decode("latin-1")
        rec["connect"] = head.split("\r\n", 1)[0]
        if mode == "close_on_connect":
            client.close(); log(logpath, **rec); return
        if mode == "tunnel_502":
            client.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n"); client.close(); log(logpath, **rec); return
        if mode == "pass":
            up = socket.create_connection(UPSTREAM, timeout=30)
            up.settimeout(None)
            client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            t = threading.Thread(target=pipe, args=(up, client), daemon=True); t.start()
            pipe(client, up); t.join(timeout=5)
            log(logpath, **rec); return
        client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        tls = ctx.wrap_socket(client, server_side=True)
        rec.update(read_request(tls))
        if mode == "drop":
            tls.close()
        elif mode == "partial":
            tls.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 1000\r\n\r\n"); tls.close()
        elif mode.startswith("hang:"):
            time.sleep(float(mode.split(":", 1)[1])); tls.close()
        else:
            status, reason, body, ctype = CANNED[mode]
            data = (json.dumps(body) if isinstance(body, dict) else body).encode()
            tls.sendall(f"HTTP/1.1 {status} {reason}\r\nContent-Type: {ctype}\r\nContent-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
            tls.close()
    except Exception as e:
        rec["proxy_error"] = repr(e)[:300]
    log(logpath, **rec)


def main():
    port, control, logpath = int(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    if not control.exists():
        control.write_text(json.dumps({"default": "pass", "queue": []}))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(TLS / "leaf.pem", TLS / "leaf.key")
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port)); srv.listen(32)
    log(logpath, event="proxy_start", port=port)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c, control, logpath, ctx), daemon=True).start()


if __name__ == "__main__":
    main()

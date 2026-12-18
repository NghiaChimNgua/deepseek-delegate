"""A local stand-in for the Claude API, so that Claude Code can run without any Claude credential.

It always asks Claude Code for the same two tool calls: deepseek_ask, then Write with the result.
Claude Code, the MCP connection, the server, and the file tools are real. Only the model is scripted,
so this does not test whether Claude follows SKILL.md. tests/e2e_claude.py does that.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def start(ask_input, note_path):
    """Returns (base URL, list of tool results that Claude Code sent back)."""
    results = []

    def block(body):
        last = body["messages"][-1]["content"]
        done = [b for m in body["messages"] if isinstance(m["content"], list) for b in m["content"] if b.get("type") == "tool_result"]
        if not any(t.get("name") == "mcp__deepseek__deepseek_ask" for t in body.get("tools", [])):
            return {"type": "text", "text": "no deepseek tool"}  # side requests, such as a title
        if isinstance(last, list) and any(b.get("type") == "tool_result" for b in last):
            results[:] = [c["content"] if isinstance(c["content"], str) else "".join(x.get("text", "") for x in c["content"]) for c in done]
        if not done:
            return {"type": "tool_use", "id": "toolu_1", "name": "mcp__deepseek__deepseek_ask", "input": ask_input}
        if len(done) == 1:
            return {"type": "tool_use", "id": "toolu_2", "name": "Write", "input": {"file_path": note_path, "content": results[0]}}
        return {"type": "text", "text": "finished"}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if not self.path.startswith("/v1/messages") or "count_tokens" in self.path:
                return self.send(b'{"input_tokens": 1}', "application/json")
            b = block(body)
            tool = b["type"] == "tool_use"
            msg = {"id": "msg_1", "type": "message", "role": "assistant", "model": body.get("model"), "content": [b],
                   "stop_reason": "tool_use" if tool else "end_turn", "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
            if not body.get("stream"):
                return self.send(json.dumps(msg).encode(), "application/json")
            delta = {"type": "input_json_delta", "partial_json": json.dumps(b["input"])} if tool else {"type": "text_delta", "text": b["text"]}
            events = [
                {"type": "message_start", "message": {**msg, "content": [], "stop_reason": None}},
                {"type": "content_block_start", "index": 0, "content_block": {**b, "input": {}} if tool else {"type": "text", "text": ""}},
                {"type": "content_block_delta", "index": 0, "delta": delta},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": msg["stop_reason"], "stop_sequence": None}, "usage": {"output_tokens": 1}},
                {"type": "message_stop"}]
            self.send("".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode(), "text/event-stream")

        def do_GET(self):
            self.send(b"{}", "application/json")

        do_HEAD = do_GET

        def send(self, data, kind):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}", results

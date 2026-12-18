#!/usr/bin/env python3
"""Local MCP server: lets Claude hand text files to DeepSeek and get back only the result.

No third-party packages. Speaks MCP over stdio (newline-delimited JSON-RPC).

API key lookup order:
  1. DEEPSEEK_API_KEY environment variable
  2. macOS only: Keychain item with service name "deepseek-api"
     (add it with:  security add-generic-password -a "$USER" -s deepseek-api -w)

Files are read here, inside this script, so their full text never enters Claude's context.
Only files inside the folder named by the DEEPSEEK_VAULT environment variable may be sent.
Keep this script outside any cloud-synced folder, so it stays local to your machine.
"""
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

# Notes folder whose files may be sent. Unset = no file can be sent.
VAULT = Path(os.environ["DEEPSEEK_VAULT"]).expanduser().resolve() if os.environ.get("DEEPSEEK_VAULT") else None
API_URL = "https://api.deepseek.com/chat/completions"
DEFAULT_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")
MODELS = ["deepseek-flash", "deepseek-v4-pro"]
TEXT_SUFFIXES = {".md", ".txt", ".csv", ".tsv", ".json", ".tex", ".html"}
MAX_FILE_CHARS = 2_000_000
# No answer cap: always ask for the API's own maximum. Both models are reasoning models, and
# hidden reasoning tokens count against max_tokens, so a small cap returns an empty answer.
# If DeepSeek changes the maximum, the 400 error states the new range and ask() retries with it.
API_MAX_TOKENS = 393_216
API_TIMEOUT_S = 1800

SYSTEM_PROMPT = (
    "You are a careful study assistant for a university student. "
    "You work for Claude, who will check and finalise your output. "
    "Be accurate: keep every formula, number, definition and worked example exactly as in the source. "
    "Never invent content that is not in the files. "
    "When you summarise, cite where each point comes from (slide/page/section heading) "
    "so Claude can verify it against the source. Use Markdown."
)

TOOL = {
    "name": "deepseek_ask",
    "description": (
        "Send a task plus text files from the notes folder (DEEPSEEK_VAULT) to DeepSeek and return only its answer. "
        "Use for summarising long .md conversions, drafting notes, translating or locating topics, "
        "so the full file text does not enter Claude's context. DeepSeek is text-only: transcribe "
        "images/scans into the .md first. Always review the answer before filing it."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "task": {"type": "string", "description": "What DeepSeek should do with the files."},
            "files": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Text file paths, absolute or relative to the notes folder.",
            },
            "model": {
                "type": "string",
                "enum": MODELS,
                "description": "deepseek-flash (cheap, default) or deepseek-v4-pro (stronger).",
            },
        },
        "required": ["task"],
    },
}


def get_key():
    key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if key:
        return key
    if sys.platform != "darwin":
        return ""  # no Keychain; on Windows a bare "security" could run a file from the current folder
    try:
        out = subprocess.run(
            ["security", "find-generic-password", "-s", "deepseek-api", "-w"],
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def load_file(p):
    if VAULT is None:
        raise ValueError("DEEPSEEK_VAULT is not set; point it at your notes folder")
    home = Path.home().resolve()
    if VAULT == VAULT.parent or any(VAULT.samefile(p) for p in (home, *home.parents)):  # samefile: ignores letter case
        raise ValueError("DEEPSEEK_VAULT is a drive, your home folder or above it; point it at one project folder")
    path = Path(p).expanduser()
    if not path.is_absolute():
        path = VAULT / path
    path = path.resolve()
    if VAULT not in path.parents:
        raise ValueError(f"{p}: outside DEEPSEEK_VAULT, refused")
    if path.suffix.lower() not in TEXT_SUFFIXES:
        raise ValueError(f"{p}: not a text file ({path.suffix}); convert it to .md first")
    text = path.read_text(encoding="utf-8", errors="replace")
    if len(text) > MAX_FILE_CHARS:
        raise ValueError(f"{p}: too large ({len(text)} chars)")
    return path.relative_to(VAULT), text


def ask(args):
    key = get_key()
    if not key:
        if sys.platform == "darwin":
            return ("ERROR: no DeepSeek API key. Add it with: security add-generic-password -a \"$USER\" -s deepseek-api -w"
                    " (or set DEEPSEEK_API_KEY and restart Claude Code)"), True
        return "ERROR: no DeepSeek API key. Set the DEEPSEEK_API_KEY environment variable, then restart Claude Code.", True
    task = (args.get("task") or "").strip()
    if not task:
        return "ERROR: no task given; say what DeepSeek should do with the files.", True
    model = args.get("model") or DEFAULT_MODEL
    parts = []
    for f in args.get("files") or []:
        try:
            rel, text = load_file(f)
        except (ValueError, OSError) as e:
            return f"ERROR: {e}", True
        parts.append(f"=== FILE: {rel} ===\n{text}\n=== END FILE ===")
    user = "\n\n".join(parts + [f"TASK:\n{task}"])
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
    max_tokens = API_MAX_TOKENS
    for _ in range(2):  # second pass only if DeepSeek reports a different max_tokens range
        try:
            data = post(key, {"model": model, "messages": messages, "max_tokens": max_tokens, "stream": False})
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            m = re.search(r"valid range of max_tokens is \[\d+,\s*(\d+)\]", msg)
            if e.code == 400 and m and int(m.group(1)) != max_tokens:
                max_tokens = int(m.group(1))
                continue
            return f"ERROR: DeepSeek HTTP {e.code}: {msg[:500]}", True
        except Exception as e:
            return f"ERROR: {e}", True
    else:
        return f"ERROR: DeepSeek rejected max_tokens twice; set API_MAX_TOKENS in {__file__}.", True
    try:
        choice = data["choices"][0]
        answer = choice["message"].get("content") or ""
        finish = choice.get("finish_reason")
    except (KeyError, IndexError, TypeError):
        return f"ERROR: unexpected DeepSeek reply: {json.dumps(data)[:500]}", True
    u = data.get("usage", {})
    reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    footer = (f"\n\n---\n[deepseek {model} | in {u.get('prompt_tokens')} / out {u.get('completion_tokens')} tokens"
              f"{f' (reasoning {reasoning})' if reasoning else ''} | finish {finish}]")
    if not answer.strip():
        return f"ERROR: DeepSeek returned an empty answer (finish_reason {finish}).{footer}", True
    if finish == "length":
        footer += f"\nWARNING: answer cut off at the API maximum of {max_tokens} tokens; split the task or the files."
    return answer + footer, False


def tls_context():
    ctx = ssl.create_default_context()
    if sys.platform == "darwin" and not ctx.cert_store_stats()["x509_ca"]:
        # Python from python.org has no CA list until "Install Certificates.command" is run. Use the macOS one.
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect would send the API key to another address."""
    def redirect_request(self, *args):
        return None


def post(key, payload):
    req = urllib.request.Request(
        API_URL, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=tls_context()))
    with opener.open(req, timeout=API_TIMEOUT_S) as r:
        return json.load(r)


def reply(id_, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": id_}
    if error:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    sys.stdout.reconfigure(newline="\n")  # Windows would write CRLF
    # Read bytes: before Python 3.15, Windows decodes text-mode pipes with the ANSI code page, not UTF-8.
    for line in sys.stdin.buffer:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:  # not JSON, or not UTF-8
            continue
        method, id_ = msg.get("method"), msg.get("id")
        if id_ is None:
            continue  # notification
        if method == "initialize":
            reply(id_, {
                "protocolVersion": msg.get("params", {}).get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "deepseek", "version": "1.0"},
            })
        elif method == "tools/list":
            reply(id_, {"tools": [TOOL]})
        elif method == "tools/call":
            params = msg.get("params", {})
            if params.get("name") != "deepseek_ask":
                reply(id_, error={"code": -32602, "message": "unknown tool"})
                continue
            try:
                text, is_err = ask(params.get("arguments", {}))
            except Exception as e:
                text, is_err = f"ERROR: {e}", True
            reply(id_, {"content": [{"type": "text", "text": text}], "isError": is_err})
        elif method == "ping":
            reply(id_, {})
        else:
            reply(id_, error={"code": -32601, "message": f"method not found: {method}"})


def cli(argv):
    """Command-line mode: python3 deepseek_mcp.py --task "..." [--model M] file1.md file2.md"""
    import argparse
    ap = argparse.ArgumentParser(prog="deepseek_mcp.py")
    ap.add_argument("--task", required=True)
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    # The answer is already paid for: never lose it to a Windows code page or an unpaired surrogate.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        text, is_err = ask({"task": a.task, "files": a.files, "model": a.model})
    except Exception as e:
        text, is_err = f"ERROR: {e}", True
    print(text)
    sys.exit(1 if is_err else 0)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        cli(sys.argv[1:])
    else:
        main()

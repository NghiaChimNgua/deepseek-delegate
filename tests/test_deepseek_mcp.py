"""Regression tests for scripts/deepseek_mcp.py. Standard library only, no DeepSeek calls.

Run from the repository root:  python -m unittest discover -s tests -v

Each test starts the script in a child process with real pipes, pointed at a local mock API.
On Windows the child uses the real system code page. On every system the same tests also run
with PYTHONIOENCODING set to cp1252 and cp1258, the code pages that broke v0.1.0 candidates.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "deepseek_mcp.py"
TEXT = "Trích xuất Đường ắ ễ | 日本語の要約 | 中文摘要 | α ≤ β | 😀 𝔘"
ENCODINGS = [None, "cp1252", "cp1258"]
FAKE_KEY = "test-key-not-real"

# Loads the script as a module, points it at the mock API, and blocks the real Keychain.
LAUNCHER = """
import importlib.util, json, os, sys
spec = importlib.util.spec_from_file_location("deepseek_mcp", sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.API_URL = sys.argv[2]
m.API_TIMEOUT_S = float(sys.argv[3])
def no_keychain(cmd, *a, **k):
    sys.stderr.write("SUBPROCESS " + cmd[0])
    raise FileNotFoundError(cmd[0])
m.subprocess.run = no_keychain
m.cli(sys.argv[4:]) if len(sys.argv) > 4 else m.main()
"""


class MockAPI(BaseHTTPRequestHandler):
    def do_POST(self):
        srv = self.server
        srv.requests.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        time.sleep(srv.delay)
        if srv.redirect:
            self.send_response(srv.redirect)
            self.send_header("Location", f"http://127.0.0.1:{srv.server_port}/other-host")
            self.end_headers()
            return
        body = srv.body if srv.body is not None else json.dumps({
            "choices": [{"message": {"content": srv.answer}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }).encode()
        try:
            self.send_response(srv.status)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except OSError:
            pass  # the client gave up first (timeout test)

    def do_GET(self):  # reached only if the client follows a redirect
        self.server.requests.append({"followed": self.path})
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.vault = self.root / "OneDrive - Đại học" / "My Vault"
        self.note = ".fulltext/Kinh tế 経済/sâu/tóm tắt 😀.md"
        path = self.vault / self.note
        path.parent.mkdir(parents=True)
        path.write_text(TEXT, encoding="utf-8")
        (self.root / "outside.md").write_text("DECOY", encoding="utf-8")
        self.api = ThreadingHTTPServer(("127.0.0.1", 0), MockAPI)
        self.api.daemon_threads = True
        self.api.requests, self.api.answer, self.api.body = [], TEXT, None
        self.api.status, self.api.delay, self.api.redirect = 200, 0, None
        threading.Thread(target=self.api.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        self.url = f"http://127.0.0.1:{self.api.server_port}/"

    def run_script(self, argv=(), stdin=b"", encoding=None, key=FAKE_KEY, vault=True, timeout_s=10, url=None):
        env = {k: v for k, v in os.environ.items()
               if k not in ("DEEPSEEK_API_KEY", "DEEPSEEK_VAULT", "DEEPSEEK_MODEL", "PYTHONUTF8", "PYTHONIOENCODING")}
        env["NO_PROXY"] = env["no_proxy"] = "127.0.0.1"
        if key:
            env["DEEPSEEK_API_KEY"] = key
        if vault:
            env["DEEPSEEK_VAULT"] = str(self.vault if vault is True else vault)
        if encoding:
            env["PYTHONIOENCODING"] = encoding
        return subprocess.run(
            [sys.executable, "-B", "-c", LAUNCHER, str(SCRIPT), url or self.url, str(timeout_s), *argv],
            input=stdin, capture_output=True, env=env, timeout=60)

    def call(self, args, **kw):
        """One tools/call followed by a ping. Returns (result, raw process)."""
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "deepseek_ask", "arguments": args}},
                {"jsonrpc": "2.0", "id": 2, "method": "ping"}]
        # ensure_ascii=False: Claude Code sends raw UTF-8, not \\u escapes.
        data = "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in msgs).encode("utf-8")
        p = self.run_script(stdin=data, **kw)
        replies = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2], f"server died: {p.stderr.decode(errors='replace')[-400:]}")
        return replies[0]["result"], p

    def error(self, args=None, **kw):
        result, _ = self.call(args or {"task": "x"}, **kw)
        self.assertTrue(result["isError"])
        return result["content"][0]["text"]


class Unicode(Base):
    def test_mcp_task_file_and_answer_survive_any_code_page(self):  # ISS-01, ISS-18
        for enc in ENCODINGS:
            with self.subTest(encoding=enc):
                self.api.requests.clear()
                result, _ = self.call({"task": TEXT, "files": [self.note]}, encoding=enc)
                self.assertFalse(result["isError"], result)
                self.assertIn(TEXT, result["content"][0]["text"])
                sent = self.api.requests[0]["messages"][1]["content"]
                self.assertEqual(sent.count(TEXT), 2)  # once from the file, once from the task
                self.assertIn("tóm tắt 😀.md", sent)

    def test_cli_prints_the_paid_answer_on_any_code_page(self):  # ISS-18
        for enc in ENCODINGS:
            with self.subTest(encoding=enc):
                p = self.run_script(["--task", TEXT, self.note], encoding=enc)
                self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace")[-400:])
                self.assertIn(TEXT, p.stdout.decode("utf-8"))

    def test_cli_survives_text_that_utf8_cannot_encode(self):
        self.api.answer = "before \ud83d after"
        p = self.run_script(["--task", "x"])
        self.assertEqual(p.returncode, 0, p.stderr.decode(errors="replace")[-400:])
        self.assertIn("after", p.stdout.decode("utf-8"))

    def test_invalid_bytes_do_not_kill_the_server(self):
        p = self.run_script(stdin=b'{"id": 1, "x": "\xff\x9d"}\nnot json\n{"jsonrpc":"2.0","id":2,"method":"ping"}\n')
        self.assertIn(2, [json.loads(x)["id"] for x in p.stdout.splitlines()], p.stderr[-400:])

    def test_messages_end_with_lf_only(self):
        _, p = self.call({"task": "x"})
        self.assertNotIn(b"\r", p.stdout)


class Vault(Base):
    def test_relative_nested_and_absolute_paths(self):
        for f in (self.note, str(self.vault / self.note), str(Path(self.note))):
            with self.subTest(file=f):
                result, _ = self.call({"task": "x", "files": [f]})
                self.assertFalse(result["isError"], result)

    def test_files_outside_the_vault_are_refused_before_any_request(self):
        link = self.vault / "link.md"
        files = [str(self.root / "outside.md"), "../../outside.md", ".fulltext/../../../outside.md"]
        try:
            link.symlink_to(self.root / "outside.md")
            files.append("link.md")
        except OSError:
            pass  # Windows needs a privilege to create symlinks
        if sys.platform == "win32":  # junctions need no privilege
            (self.root / "outside").mkdir()
            (self.root / "outside" / "a.md").write_text("DECOY", encoding="utf-8")
            subprocess.run(["cmd", "/c", "mklink", "/J", str(self.vault / "junction"), str(self.root / "outside")], check=True, capture_output=True)
            files.append("junction/a.md")
        for f in files:
            with self.subTest(file=f):
                self.assertIn("outside DEEPSEEK_VAULT, refused", self.error({"task": "x", "files": [f]}))
        self.assertEqual(self.api.requests, [])

    def test_no_vault_refuses_files(self):
        self.assertIn("DEEPSEEK_VAULT is not set", self.error({"task": "x", "files": [self.note]}, vault=False))


class Boundaries(Base):  # ISS-11, see SECURITY.md
    def test_home_folder_and_above_are_refused_as_vault(self):
        home = Path.home().resolve()
        other_case = Path(str(home).swapcase())  # the same folder on most macOS and Windows disks
        vaults = [home, home.parent, Path(home.anchor)] + [other_case] * other_case.exists()
        for vault in vaults:
            with self.subTest(vault=vault):
                self.assertIn("one project folder", self.error({"task": "x", "files": ["a.md"]}, vault=vault))
        self.assertEqual(self.api.requests, [])

    def test_redirects_are_not_followed(self):
        for code in (301, 302, 303, 307, 308):
            with self.subTest(code=code):
                self.api.requests.clear()
                self.api.redirect = code
                self.assertIn(f"DeepSeek HTTP {code}", self.error())
                self.assertEqual(len(self.api.requests), 1)  # only the first address got the key

    def test_documents_keep_the_boundaries(self):
        docs = {f: (SCRIPT.parent.parent / f).read_text(encoding="utf-8")
                for f in ("SKILL.md", "README.md", "SECURITY.md", "WINDOWS_SETUP.md")}
        self.assertIn("Never use it in cloud sessions, Remote Control sessions, artifacts, connectors or other projects.", docs["SKILL.md"])
        for name in ("SKILL.md", "README.md", "SECURITY.md"):  # the key has two possible places
            self.assertIn("deepseek-api", docs[name], name)
            self.assertIn("DEEPSEEK_API_KEY", docs[name], name)
        for name, text in docs.items():  # --env values are stored in plain text
            self.assertNotRegex(text, r"--env[ =]\"?DEEPSEEK_API_KEY", name)


class Errors(Base):
    def test_missing_key_names_the_environment_variable(self):  # ISS-06
        text = self.error(key=None)
        self.assertIn("DEEPSEEK_API_KEY", text)
        self.assertEqual("security add-generic-password" in text, sys.platform == "darwin")
        self.assertEqual(self.api.requests, [])

    def test_keychain_program_runs_on_macos_only(self):
        # On Windows a bare "security" would also match security.exe in the current folder.
        _, p = self.call({"task": "x"}, key=None)
        self.assertEqual(b"SUBPROCESS" in p.stderr, sys.platform == "darwin")

    def test_http_errors(self):
        for code in (400, 401, 402, 429, 500, 503):
            with self.subTest(code=code):
                self.api.status, self.api.body = code, b'{"error":{"message":"mock"}}'
                text = self.error()
                self.assertIn(f"DeepSeek HTTP {code}", text)
                self.assertNotIn(FAKE_KEY, text)

    def test_invalid_replies(self):
        for body in (b"<html>gateway</html>", b"{}", b'{"choices":[]}', b""):
            with self.subTest(body=body):
                self.api.body = body
                self.assertTrue(self.error().startswith("ERROR: "))

    def test_timeout(self):
        self.api.delay = 3
        self.assertIn("timed out", self.error(timeout_s=0.5))

    def test_connection_refused(self):
        self.assertTrue(self.error(url="http://127.0.0.1:9/").startswith("ERROR: "))

    def test_cli_error_exit_code(self):
        self.api.status, self.api.body = 401, b"{}"
        self.assertEqual(self.run_script(["--task", "x"]).returncode, 1)


class TLS(unittest.TestCase):
    def test_certificates_are_found_and_checked(self):
        # An empty CA path is what Python from python.org has on macOS until the user runs an extra command.
        code = ("import runpy, ssl, sys; c = runpy.run_path(sys.argv[1])['tls_context']();"
                "print(c.cert_store_stats()['x509_ca'] > 0, c.verify_mode == ssl.CERT_REQUIRED, c.check_hostname)")
        env = dict(os.environ)
        if sys.platform == "darwin":
            env["SSL_CERT_FILE"] = env["SSL_CERT_DIR"] = "/nonexistent"
        p = subprocess.run([sys.executable, "-B", "-c", code, str(SCRIPT)], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(p.stdout.split(), ["True"] * 3, p.stderr[-400:])


class Protocol(unittest.TestCase):
    def test_script_starts_as_registered(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        p = subprocess.run([sys.executable, "-B", str(SCRIPT)], timeout=60, capture_output=True,
                           input="".join(json.dumps(m) + "\n" for m in msgs).encode())
        init, tools = [json.loads(x)["result"] for x in p.stdout.splitlines()]
        self.assertEqual(init["protocolVersion"], "2025-06-18")
        self.assertEqual([t["name"] for t in tools["tools"]], ["deepseek_ask"])


if __name__ == "__main__":
    unittest.main()

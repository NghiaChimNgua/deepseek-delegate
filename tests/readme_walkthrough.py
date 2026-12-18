"""Run the README setup commands exactly as written, then check PDF conversion and contact sheets.

    python tests/readme_walkthrough.py [--shell zsh|bash|powershell|pwsh] [--live]

It uses a throwaway home folder and vault whose paths contain spaces and non-ASCII characters, so it
does not touch your settings. It needs Python 3.13 and Claude Code (no sign-in), and downloads packages.
Not run: "git clone" (it tests this checkout) and the step that asks for your key. On a Windows CI
machine the key step runs too, with a false key, because it changes the settings of the Windows user.
The last README step runs with a false key, which DeepSeek must refuse. With --live it uses
DEEPSEEK_API_KEY and is paid.
"""
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import scripted_claude

REPO = Path(__file__).resolve().parent.parent
WINDOWS = sys.platform == "win32"
TEXT = "Trích xuất dữ liệu kinh tế 日本語 中文"
MAKE_PDF = """
import pymupdf, sys
doc = pymupdf.open()
doc.new_page().insert_htmlbox(pymupdf.Rect(50, 50, 550, 200), sys.argv[2])
doc.new_page()  # blank: must be flagged and rendered
doc.save(sys.argv[1])
"""


def blocks():
    name = "Windows" if WINDOWS else "macOS"
    section = re.search(rf"^## Setup \({name}\)\n(.*?)^## ", (REPO / "README.md").read_text(encoding="utf-8"), re.M | re.S)
    found = re.findall(r"^ *```(?:bash|powershell)\n(.*?)^ *```", section[1], re.M | re.S)
    return [re.sub(r"^   ", "", b, flags=re.M).strip() for b in found]


def run(cmd, log_name, **kw):
    if "input" not in kw:
        kw["stdin"] = subprocess.DEVNULL
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900, **kw)
    out = p.stdout.decode("utf-8", errors="replace")
    print(f"--- {log_name} (exit {p.returncode})\n{out.strip()}", flush=True)
    return p.returncode, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shell", default="powershell" if WINDOWS else "zsh")
    ap.add_argument("--live", action="store_true")
    a = ap.parse_args()
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    print(platform.platform(), platform.machine(), "| Python", platform.python_version(), "|", a.shell)

    results = []
    def check(name, ok):
        results.append(ok)
        print(f"{'PASS' if ok else 'FAIL'}  {name}", flush=True)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve()
        home, vault = root / "Nguyễn Test", root / "OneDrive - Đại học 日本" / "My Vault"
        home.mkdir()
        vault.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
        env.update(HOME=str(home), USERPROFILE=str(home), HOMEDRIVE=home.drive, HOMEPATH=str(home)[len(home.drive):])
        env["DEEPSEEK_API_KEY"] = "test-key-not-real"
        key_env = {**env, "DEEPSEEK_API_KEY": os.environ["DEEPSEEK_API_KEY"]} if a.live else env  # only for calls that need it

        def shell(text, log_name, env=env, **kw):
            if not WINDOWS:
                return run([a.shell, "-e", "-c", text], log_name, env=env, **kw)
            lines = ["$ErrorActionPreference = 'Stop'", "$LASTEXITCODE = 0"]
            for line in text.splitlines():
                lines += [line, "if ($LASTEXITCODE) { exit $LASTEXITCODE }"]
            script = root / "steps.ps1"
            script.write_text("\n".join(lines), encoding="utf-8-sig")  # Windows PowerShell needs the BOM
            return run([a.shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)], log_name, env=env, **kw)

        ask_key = WINDOWS and os.environ.get("CI") == "true"
        todo, last = [], ""
        for b in blocks():
            skip = "git clone" in b or "add-generic-password" in b or ("Read-Host" in b and not ask_key)
            print(f"{'SKIP' if skip else 'RUN '}  {b.splitlines()[0]}")
            if "--task" in b:
                last = b
            elif not skip:
                todo.append(re.sub(r'"(/|C:\\)path.*?My Vault"', lambda m: f'"{vault}"', b))
        check("README has the expected setup steps", len(todo) == 4 + ask_key and last and str(vault) in "".join(todo))
        code, out = shell("\n".join(todo), "README steps", cwd=REPO, **({"input": b" typed-false-key \r\n"} if ask_key else {}))
        py = home / ".deepseek-mcp" / "venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
        check("every README command exits 0", code == 0)
        check("claude mcp list shows deepseek connected", bool(re.search(r"^deepseek: .*Connected", out, re.M)))
        if ask_key:
            _, out = shell('"[" + [Environment]::GetEnvironmentVariable("DEEPSEEK_API_KEY", "User") + "]"', "stored key")
            check("key step stores the typed key for the Windows user", "[typed-false-key]" in out)
        _, out = shell(last, "README last step", cwd=vault, env=key_env)
        if a.live:
            check("DeepSeek answers OK", bool(re.search(r"^OK\b", out, re.M)))
        else:  # free: shows that TLS and the API address work from this computer
            check("DeepSeek answers and refuses a false key", "DeepSeek HTTP 401" in out)

        _, out = shell("claude mcp get deepseek", "claude mcp get", cwd=vault)
        check("registered vault path is exact", f"DEEPSEEK_VAULT={vault}" in out)

        skill = vault / ".claude" / "skills" / "deepseek-delegate"
        check("skill is in the vault", (skill / "SKILL.md").is_file())
        if py.exists():
            pdf, md, sheets = vault / "bài giảng 講義.pdf", vault / "bài giảng.md", vault / "ảnh 画像"
            run([py, "-c", MAKE_PDF, pdf, TEXT], "make PDF", env=env)
            run([py, "-m", "markitdown", pdf, "-o", md], "markitdown", env=env)
            text = md.read_text(encoding="utf-8") if md.exists() else ""
            check("PDF converts with its non-ASCII text", "".join(TEXT.split()) in "".join(text.split()))
            code, out = run([py, "-B", skill / "scripts" / "contact_sheet.py", pdf, "--render", sheets], "contact_sheet", env=env)
            check("contact sheet renders to a non-ASCII folder", code == 0 and len(list(sheets.glob("*.png"))) == 1)

            note = vault / "wiki" / "ghi chú 要約.md"
            url, answers = scripted_claude.start({"task": TEXT, "files": [md.name]}, str(note))
            run([shutil.which("claude"), "-p", "test", "--allowedTools", "mcp__deepseek__deepseek_ask", "Write"], "Claude Code, scripted model",
                cwd=vault, env={**key_env, "ANTHROPIC_BASE_URL": url, "ANTHROPIC_API_KEY": "not-a-key", "ENABLE_TOOL_SEARCH": "false",
                                "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"})
            print("tool results:", answers)
            expected = "[deepseek deepseek-" if a.live else "DeepSeek HTTP 401"
            check("Claude Code calls DeepSeek through MCP", bool(answers) and expected in answers[0])
            check("Claude Code writes the result to a non-ASCII note", note.exists() and expected in note.read_text(encoding="utf-8"))
            run([py, "-m", "pip", "list", "--disable-pip-version-check"], "packages", env=env)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

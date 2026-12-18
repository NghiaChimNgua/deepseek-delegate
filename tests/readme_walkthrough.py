"""Run the README setup commands exactly as written, then check PDF conversion and contact sheets.

    python tests/readme_walkthrough.py [--shell zsh|bash|powershell|pwsh] [--live]

It uses a throwaway home folder and vault whose paths contain spaces and non-ASCII characters, so it
does not touch your settings. It needs Python 3.13 and Claude Code (no sign-in), and downloads packages.
Not run: "git clone" (it tests this checkout) and the step that asks for your key.
--live also runs the paid check. It needs DEEPSEEK_API_KEY.
"""
import argparse
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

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
        env["DEEPSEEK_API_KEY"] = os.environ.get("DEEPSEEK_API_KEY", "") if a.live else "test-key-not-real"

        todo = []
        for b in blocks():
            skip = "git clone" in b or "add-generic-password" in b or "Read-Host" in b or ("--task" in b and not a.live)
            print(f"{'SKIP' if skip else 'RUN '}  {b.splitlines()[0]}")
            if not skip:
                todo.append(re.sub(r'"(/|C:\\)path.*?My Vault"', lambda m: f'"{vault}"', b))
        check("README has the expected setup steps", len(todo) == 4 + a.live and str(vault) in "".join(todo))
        if WINDOWS:
            lines = ["$ErrorActionPreference = 'Stop'", "$LASTEXITCODE = 0"]
            for line in "\n".join(todo).splitlines():
                lines += [line, "if ($LASTEXITCODE) { exit $LASTEXITCODE }"]
            script = root / "steps.ps1"
            script.write_text("\n".join(lines), encoding="utf-8-sig")  # Windows PowerShell needs the BOM
            cmd = [a.shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
        else:
            cmd = [a.shell, "-e", "-c", "\n".join(todo)]
        code, out = run(cmd, "README steps", cwd=REPO, env=env)
        py = home / ".deepseek-mcp" / "venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
        check("every README command exits 0", code == 0)
        check("claude mcp list shows deepseek connected", bool(re.search(r"^deepseek: .*Connected", out, re.M)))
        if a.live:
            check("live DeepSeek call answers OK", bool(re.search(r"^OK\b", out, re.M)))
        elif py.exists():  # free: shows that TLS and the API address work from this computer
            _, out = run([py, "-B", home / ".deepseek-mcp" / "deepseek_mcp.py", "--task", "x"], "call with a false key", env=env)
            check("DeepSeek answers and refuses a false key", "DeepSeek HTTP 401" in out)

        _, out = run([a.shell, "-c", "claude mcp get deepseek"], "claude mcp get", cwd=vault, env=env)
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
            run([py, "-m", "pip", "list", "--disable-pip-version-check"], "packages", env=env)
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if results and all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

"""Paid end-to-end check: Claude Code runs the skill on a synthetic PDF. Costs up to about 1 US dollar.

    <venv python> tests/e2e_claude.py [--keep DIR]

Needs the packages in requirements.txt, a signed-in Claude Code, and a DeepSeek key (see README step 4).
It makes its own vault and passes the MCP server for this run only, so it changes no settings.
Only difference from a real install: the copied SKILL.md points at this Python and this checkout.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pymupdf

REPO = Path(__file__).resolve().parent.parent
PY = Path(sys.executable).as_posix()
SERVER = (REPO / "scripts" / "deepseek_mcp.py").as_posix()
FACTS = {"reorder point": "4,317 units", "service level": "97.3 percent", "holding cost": "$8.46", "lead time": "23 days"}
TITLE = "Chương 7: Quản lý tồn kho 在庫管理"


def make_pdf(path):
    """About 230 KB of text, the facts spread over different pages, and one page with only a drawing."""
    doc = pymupdf.open()
    doc.new_page().insert_htmlbox(pymupdf.Rect(50, 50, 550, 200), f"<h1>{TITLE}</h1>")
    facts = list(FACTS.items())
    for n in range(2, 82):
        lines = [f"Section {n}. Synthetic lecture text for testing."]
        lines += [f"Paragraph {n}.{i}: stock review item {n * 100 + i} is routine and has no effect on the summary." for i in range(34)]
        if n % 20 == 5:
            name, value = facts[n // 20]
            lines[17] = f"KEY RESULT: the {name} of the Da Nang warehouse is {value}."
        doc.new_page().insert_text((40, 40), lines, fontsize=9)
    page = doc.new_page()
    for x, h in ((100, 120), (200, 240), (300, 60)):
        page.draw_rect(pymupdf.Rect(x, 400 - h, x + 60, 400), fill=(0.2, 0.4, 0.8))
    doc.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", help="copy the vault and the transcript here")
    ap.add_argument("--model", default="sonnet")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    results = []
    def check(name, ok):
        results.append(bool(ok))
        print(f"{'PASS' if ok else 'FAIL'}  {name}", flush=True)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        vault = Path(tmp).resolve() / "OneDrive - Đại học" / "My Vault"
        for d in ("raw", ".fulltext/inventory", "wiki", "output/inventory", ".claude/skills/deepseek-delegate"):
            (vault / d).mkdir(parents=True)
        (vault / "wiki" / "Map of Content.md").write_text("# Map of Content\n\n## Inventory\n", encoding="utf-8")
        (vault / "CLAUDE.md").write_text(
            "Synthetic test vault. The only course folder is `inventory`. Put contact sheets in `.fulltext/sheets`.\n", encoding="utf-8")
        pdf = vault / "raw" / "Chương 7 tồn kho.pdf"
        make_pdf(pdf)
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        skill = vault / ".claude" / "skills" / "deepseek-delegate"
        shutil.copytree(REPO / "scripts", skill / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        text = (REPO / "SKILL.md").read_text(encoding="utf-8")
        for old in ("~/.deepseek-mcp/venv/bin/python", "~/.deepseek-mcp/venv/Scripts/python.exe"):
            text = text.replace(old, PY)
        (skill / "SKILL.md").write_text(text.replace("~/.deepseek-mcp/deepseek_mcp.py", SERVER), encoding="utf-8")
        config = Path(tmp) / "mcp.json"
        config.write_text(json.dumps({"mcpServers": {"deepseek": {
            "command": PY, "args": ["-B", SERVER], "env": {"DEEPSEEK_VAULT": str(vault)}}}}), encoding="utf-8")

        shell = [f"Bash({c} *)" for c in (PY, f'"{PY}"', "wc", "ls", "grep", "/usr/bin/grep", "cut", "head", "sed", "mkdir", "mv", "cat", "cd")]
        start = time.time()
        p = subprocess.run(
            [shutil.which("claude"), "-p", "/deepseek-delegate raw/Chương 7 tồn kho.pdf", "--model", a.model,
             "--mcp-config", str(config), "--strict-mcp-config", "--setting-sources", "project",
             "--permission-mode", "acceptEdits", "--max-budget-usd", "1",
             "--output-format", "stream-json", "--verbose",
             "--allowedTools", "Read", "Write", "Edit", "Glob", "Grep", "mcp__deepseek__deepseek_ask", *shell],
            cwd=vault, stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
        out = p.stdout.decode("utf-8", errors="replace")
        events = [json.loads(x) for x in out.splitlines() if x.startswith("{")]
        uses = [c for e in events if e.get("type") == "assistant" for c in e["message"]["content"] if c.get("type") == "tool_use"]
        final = next((e for e in reversed(events) if e.get("type") == "result"), {})
        for u in uses:
            print("  tool:", u["name"], json.dumps(u["input"], ensure_ascii=False).replace(tmp, "<tmp>")[:200])
        print("  final:", str(final.get("result")).replace(tmp, "<tmp>")[:1500])
        print(f"  {time.time() - start:.0f} s, Claude cost ${final.get('total_cost_usd')}, stderr: {p.stderr.decode(errors='replace')[-300:]!r}")

        notes = [n for n in (vault / "wiki").glob("*.md") if n.name != "Map of Content.md"]
        note = notes[0].read_text(encoding="utf-8") if notes else ""
        moved = list((vault / "output").rglob("*.pdf"))
        check("Claude Code finished", p.returncode == 0 and not final.get("is_error"))
        check("DeepSeek was called through MCP", any(u["name"] == "mcp__deepseek__deepseek_ask" for u in uses))
        check("DeepSeek answered with a token footer", "[deepseek deepseek-" in out)
        check("one note was written", len(notes) == 1)
        for name, value in FACTS.items():
            check(f"note has the {name}", value.replace(" percent", "") in note)
        check("note keeps the non-ASCII title", "tồn kho" in note)
        check("Map of Content links the note", notes and notes[0].stem in (vault / "wiki" / "Map of Content.md").read_text(encoding="utf-8"))
        check("PDF moved to output unchanged", len(moved) == 1 and not pdf.exists()
              and hashlib.sha256(moved[0].read_bytes()).hexdigest() == digest)
        if a.keep:
            shutil.copytree(vault, Path(a.keep) / "vault", dirs_exist_ok=True)
            (Path(a.keep) / "transcript.jsonl").write_text(out, encoding="utf-8")
    print(f"{sum(results)} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

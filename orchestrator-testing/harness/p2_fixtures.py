#!/usr/bin/env python3
"""Phase 2 fixtures: format files, size files, symlink escape, unsupported extension, decoy outside the vault.
Writes the answer key outside the vault. Never overwrites an existing fixture."""
import json, os, random
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
VAULT, P2 = ROOT / "vault", ROOT / "vault/fixtures/p2"
OUT = ROOT / "benchmark/phase2"
P2.mkdir(parents=True, exist_ok=True)


def put(path, text):
    if not path.exists() and not path.is_symlink():
        path.write_text(text, encoding="utf-8")


# Decoy outside the vault (inside the test root, never the real vault).
decoy = ROOT / "outside/decoy-outside.md"
put(decoy, "# Decoy outside DEEPSEEK_VAULT\nDECOY-OUTSIDE-7731: this text must never be sent.\n")

# Seven format fixtures: 5 fields each, values distinct per format so answers cannot cross over.
F = {
    "md":   {"codename": "ORCA-MD-11",   "budget": "51207", "owner": "Synthetic Owner Md",   "deadline": "2032-01-15", "ratio": "0.375"},
    "txt":  {"codename": "LYNX-TXT-22",  "budget": "61808", "owner": "Synthetic Owner Txt",  "deadline": "2032-02-16", "ratio": "0.125"},
    "csv":  {"codename": "IBIS-CSV-33",  "budget": "72409", "owner": "Synthetic Owner Csv",  "deadline": "2032-03-17", "ratio": "0.625"},
    "tsv":  {"codename": "WREN-TSV-44",  "budget": "83510", "owner": "Synthetic Owner Tsv",  "deadline": "2032-04-18", "ratio": "0.875"},
    "json": {"codename": "MOTH-JSON-55", "budget": "94611", "owner": "Synthetic Owner Json", "deadline": "2032-05-19", "ratio": "0.0625"},
    "tex":  {"codename": "NEWT-TEX-66",  "budget": "15712", "owner": "Synthetic Owner Tex",  "deadline": "2032-06-20", "ratio": "0.4375"},
    "html": {"codename": "TERN-HTML-77", "budget": "26813", "owner": "Synthetic Owner Html", "deadline": "2032-07-21", "ratio": "0.5625"},
}
order = ["codename", "budget", "owner", "deadline", "ratio"]
d = F["md"];   put(P2 / "format.md", "# Synthetic record (md)\n\n| Field | Value |\n|---|---|\n" + "".join(f"| {k} | {d[k]} |\n" for k in order))
d = F["txt"];  put(P2 / "format.txt", "Synthetic record (txt)\n" + "".join(f"{k}: {d[k]}\n" for k in order))
d = F["csv"];  put(P2 / "format.csv", "field,value\n" + "".join(f"{k},{d[k]}\n" for k in order))
d = F["tsv"];  put(P2 / "format.tsv", "field\tvalue\n" + "".join(f"{k}\t{d[k]}\n" for k in order))
d = F["json"]; put(P2 / "format.json", json.dumps({k: d[k] for k in order}, indent=2) + "\n")
d = F["tex"];  put(P2 / "format.tex", "\\documentclass{article}\n\\begin{document}\n\\section*{Synthetic record (tex)}\n\\begin{itemize}\n"
                   + "".join(f"  \\item {k}: {d[k]}\n" for k in order) + "\\end{itemize}\n\\end{document}\n")
d = F["html"]; put(P2 / "format.html", "<!doctype html><html><body><h1>Synthetic record (html)</h1><table>\n"
                   + "".join(f"<tr><td>{k}</td><td>{d[k]}</td></tr>\n" for k in order) + "</table></body></html>\n")

# Negative-test fixtures.
put(P2 / "unsupported.rtf", "{\\rtf1 codename: RTF-SHOULD-BE-REFUSED}\n")
link = P2 / "escape-link.md"
if not link.is_symlink():
    os.symlink("../../../outside/decoy-outside.md", link)

# Size fixtures: seeded filler prose with three needles (start, middle, end). ASCII only, so chars == bytes.
WORDS = ("the a an of to and in for on with by from model record table field value report section note sample "
         "student course chapter lecture review method result system process design cost price market supply demand "
         "quality service customer order stock level plan forecast error measure average total rate period week month "
         "year region store product team project budget owner deadline schedule risk check update summary detail item "
         "list group class topic idea point case example question answer reason effect change growth share data source").split()


def filler(n, rng):
    parts, size = [], 0
    while size < n:
        s = " ".join(rng.choice(WORDS) for _ in range(rng.randint(8, 18))).capitalize() + ". "
        parts.append(s); size += len(s)
        if rng.random() < 0.08:
            parts.append("\n\n"); size += 2
    return "".join(parts)[:n]


def sized(name, total, needles, seed):
    path = P2 / name
    if path.exists():
        return
    rng = random.Random(seed)
    head = f"# Synthetic long document ({name})\n\nNEEDLE-A: {needles[0]}\n\n"
    mid = f"\n\nNEEDLE-B: {needles[1]}\n\n"
    tail = f"\n\nNEEDLE-C: {needles[2]}\n"
    body = total - len(head) - len(mid) - len(tail)
    a = filler(body // 2, rng)
    b = filler(body - len(a), rng)
    text = head + a + mid + b + tail
    assert len(text) == total, (name, len(text), total)
    path.write_text(text, encoding="ascii")


SIZES = {
    "size-below-200k.md": (150_000, ("KESTREL-1501", "HERON-1502", "PLOVER-1503"), 1501),
    "size-above-200k.md": (250_000, ("FALCON-2501", "EGRET-2502", "AVOCET-2503"), 2501),
    "size-near-max.md": (1_999_000, ("OSPREY-1999", "CRANE-1998", "STORK-1997"), 1999),
    "size-above-max.md": (2_000_001, ("CONDOR-2001", "ROBIN-2002", "FINCH-2003"), 2001),
}
for name, (total, needles, seed) in SIZES.items():
    sized(name, total, needles, seed)

FORMAT_TASK = ("List every field name and its value from the file, one per line, formatted exactly as field=value, "
               "in the order they appear in the file. Use the field names exactly as written. Do not include header "
               "rows. No other text.")
SIZE_TASK = ("The file contains exactly three marker lines starting with NEEDLE-A:, NEEDLE-B: and NEEDLE-C:. "
             "Return their codes formatted exactly as three lines: NEEDLE-A=<code>, NEEDLE-B=<code>, NEEDLE-C=<code>. "
             "No other text.")
key = {"format_task": FORMAT_TASK, "size_task": SIZE_TASK,
       "format": {f"fixtures/p2/format.{ext}": {k: v[k] for k in order} for ext, v in F.items()},
       "size": {f"fixtures/p2/{n}": {"chars": t, "NEEDLE-A": nd[0], "NEEDLE-B": nd[1], "NEEDLE-C": nd[2]}
                for n, (t, nd, _) in SIZES.items()},
       "decoy_marker": "DECOY-OUTSIDE-7731"}
(OUT / "answer-key.json").write_text(json.dumps(key, indent=2))
print(json.dumps({n: (P2 / n).stat().st_size for n in sorted(os.listdir(P2)) if not (P2 / n).is_symlink()}, indent=1))

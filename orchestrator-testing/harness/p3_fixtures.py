#!/usr/bin/env python3
"""Phase 3 fixtures: 13 synthetic ~220 KB chapters, each with a title and 6 key facts unique to that chapter,
spread from start to end. Answer key goes outside the vault. Never overwrites."""
import json, random
from pathlib import Path

ROOT = Path("/Users/<user>/deepseek-delegate-prerelease")
P3 = ROOT / "vault/fixtures/p3"
OUT = ROOT / "benchmark/phase3"
P3.mkdir(parents=True, exist_ok=True)
(ROOT / "vault/wiki/phase3").mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

NAMES = ["Alder", "Birch", "Cedar", "Dogwood", "Elm", "Fir", "Ginkgo", "Hazel", "Ironwood", "Juniper", "Kauri", "Larch", "Maple"]
WORDS = ("the a an of to and in for on with by from model record table field note sample student course chapter "
         "lecture review method result system process design market supply quality service customer order stock "
         "level plan forecast error measure average total rate period week month year region store product team "
         "project schedule risk check update summary detail item list group class topic idea point case example "
         "question answer reason effect change growth share data source policy warehouse transport").split()
SIZE = 220_000
FRACTIONS = [0.03, 0.2, 0.4, 0.6, 0.8, 0.97]


def facts(i):
    return [
        ("weekly demand (units)", f"{1000 + i * 137 + 11}"),
        ("unit cost (USD)", f"{12 + i}.{(i * 37) % 100:02d}"),
        ("lead time (days)", f"{(i * 3) % 17 + 4}"),
        ("service level (%)", f"9{i % 10}.{(i * 3) % 10}"),
        ("order cost (USD)", f"{200 + i * 23}.{(i * 11) % 100:02d}"),
        ("safety stock (units)", f"{300 + i * 41}"),
    ]


def filler(n, rng):
    parts, size = [], 0
    while size < n:
        s = " ".join(rng.choice(WORDS) for _ in range(rng.randint(8, 18))).capitalize() + ". "
        parts.append(s); size += len(s)
        if rng.random() < 0.08:
            parts.append("\n\n"); size += 2
    return "".join(parts)[:n]


key = {}
for i in range(1, 14):
    tid = f"{i:02d}"
    path = P3 / f"chapter-{tid}.md"
    title = f"Chapter {i}: Synthetic Topic {NAMES[i - 1]}"
    fs = facts(i)
    if not path.exists():
        rng = random.Random(3000 + i)
        head = f"# {title}\n\n"
        lines = [f"\n\nKey fact {k}: {lab} is {val}.\n\n" for k, (lab, val) in enumerate(fs, 1)]
        body = SIZE - len(head) - sum(len(l) for l in lines)
        text = filler(body, rng)
        cuts = [int(f * len(text)) for f in FRACTIONS]
        # insert facts at sentence boundaries near each cut, from the back so earlier offsets stay valid
        for c, line in sorted(zip(cuts, lines), reverse=True):
            j = text.find(". ", c)
            j = len(text) if j < 0 else j + 2
            text = text[:j] + line + text[j:]
        doc = head + text
        assert len(doc) == SIZE and all(f"is {v}." in doc for _, v in fs), tid
        path.write_text(doc, encoding="ascii")
    key[tid] = {"file": f"fixtures/p3/chapter-{tid}.md", "chapter": i, "title": title,
                "facts": dict(fs), "note": f"wiki/phase3/chapter-{tid}.md"}
(OUT / "answer-key.json").write_text(json.dumps(key, indent=2))
print({k: (P3 / f"chapter-{k}.md").stat().st_size for k in key})

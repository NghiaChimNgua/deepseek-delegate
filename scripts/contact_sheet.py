#!/usr/bin/env python3
"""Find PDF pages DeepSeek cannot read, and render them as contact sheets for Claude to look at.

Usage:
  python3 contact_sheet.py "<file>.pdf"                 # report only: which pages need eyes
  python3 contact_sheet.py "<file>.pdf" --render OUTDIR  # also write sheet_NN.png images

A page needs eyes when its extracted text is garbled (unmapped fonts give "(cid:NN)" codes or
mostly non-letters), nearly empty (a scan or a picture), or it holds images or many vector
drawings (charts, diagrams, typeset formulas). Sheets put 4 pages (2 x 2) on one image at a low
resolution: one image read costs far less than four, and slide text stays legible.
"""
import argparse
import re
import sys
from pathlib import Path

import pymupdf


def garbled_tokens(text):
    """Words that look like unmapped-font output: case chaos, symbols between letters, odd glyphs.

    Tuned on several thousand pages of lecture decks: flags the decks with unmapped fonts and few
    others. URLs and number-heavy tokens are skipped; accented words with missing spaces pass.
    """
    out = []
    for t in re.findall(r"\S+", text):
        if re.search(r"https?:|www\.|://|\.com|\.org", t) or sum(c.isdigit() for c in t) >= 3:
            continue
        if sum(c.isalpha() for c in t) < 6:
            continue
        flips = sum(a.islower() and b.isupper() for a, b in zip(t, t[1:]))
        sym = len(re.findall(r"[^\W\d_][/\\(*<≥][^\W\d_]", t))
        if flips >= 3 or (sym >= 2 and flips >= 1) or re.search(r"[ĲĳČĖŜŪŘϙЍ]|\(cid:\d+\)", t):
            out.append(t)
    return out


def page_flags(page):
    text = page.get_text()
    flags = []
    if garbled_tokens(text):
        flags.append("garbled text")
    if len(text.strip()) < 40:
        flags.append("little or no text")
    if page.get_images():
        flags.append("image")
    if len(page.get_drawings()) > 30:
        flags.append("many drawings")
    return flags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--render", metavar="OUTDIR", help="write 2x2 contact sheets here")
    ap.add_argument("--all", action="store_true", help="render every page, not only flagged ones")
    ap.add_argument("--dpi", type=int, default=60, help="sheet resolution (default 60; raise for small print)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # paths may not fit a Windows code page

    doc = pymupdf.open(a.pdf)
    flagged = []
    for i, page in enumerate(doc):
        f = page_flags(page)
        if f:
            flagged.append(i)
            print(f"page {i + 1}: {', '.join(f)}")
    print(f"{len(flagged)} of {len(doc)} pages need eyes")
    garbled = [i for i in flagged if "garbled text" in page_flags(doc[i])]
    whole = len(garbled) >= max(2, len(doc) // 5)
    if whole:
        print("unmapped fonts across the file: the .md is unreliable on every page; "
              "render all pages (--all) and type the text from the images")
    if not a.render:
        return
    pages = list(range(len(doc))) if (a.all or whole) else flagged
    out = Path(a.render)
    out.mkdir(parents=True, exist_ok=True)
    for s in range(0, len(pages), 4):
        group = pages[s:s + 4]
        w = max(doc[i].rect.width for i in group)
        h = max(doc[i].rect.height for i in group)
        sheet = pymupdf.open()
        canvas = sheet.new_page(width=2 * w, height=2 * h)
        for k, i in enumerate(group):
            x, y = (k % 2) * w, (k // 2) * h
            canvas.show_pdf_page(pymupdf.Rect(x, y, x + w, y + h), doc, i)
        name = out / f"sheet_p{group[0] + 1:03d}-p{group[-1] + 1:03d}.png"
        canvas.get_pixmap(dpi=a.dpi).save(name)
        print(name)


if __name__ == "__main__":
    sys.exit(main())

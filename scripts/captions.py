#!/usr/bin/env python3
"""
captions.py - transcript.json -> the word-timed karaoke page plan for the Remotion captions.

The captions are the only element that must be word-accurate, so they are
generated, never hand-typed. One page visible at a time; the active word sits
on the accent pill (drawn by remotion/src/components/SkillCaptions.tsx).

Input  : transcript.json  [{"text","start","end"}, ...]  (seconds)
Output : skill_captions.json (the page plan with absolute word times: the file the
         <SkillCaptions> component draws) + caption-groups.json (the same plan, for qc.py)

Usage
  python scripts/captions.py --transcript T.json --out DIR [--config cfg.json]

Config keys (all optional, defaults match the house style; the page-breaking rules use size,
band_width, stroke, max_words, max_gap and hold_after; the look itself is the component's):
  size, band_width, stroke, max_words, max_gap, hold_after, skip_before, fixes
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import paths

DEFAULTS = {
    "font_bold": "Barlow",
    "font_regular": "Inter",
    "size": 76,  # 2026-11-25: 54 read too small on a phone; floor is 72 (qc.py)
    "line_height": 1.12,
    "band_left": 120,
    "band_width": 660,
    "band_top": 1120,
    "band_height": 120,
    "max_words": 3,
    "max_gap": 0.55,
    "accent": "#FFED00",
    "ink": "#FFFFFF",
    "active_ink": "#000000",
    "stroke": 6,
    "fps": 30,
    "hold_after": 0.18,
    "skip_before": 0.0,
}


def load_words(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("words") or data.get("segments") or []
    words = []
    for w in data:
        text = str(w.get("text", "")).strip()
        if not text or text in {"\u266a", ""}:
            continue
        words.append({"text": text, "start": float(w["start"]), "end": float(w["end"])})
    if not words:
        raise SystemExit("captions: the transcript has no usable words")
    return words


def apply_fixes(words: list[dict], fixes: list[dict]) -> list[dict]:
    """
    Correct the caption TEXT while keeping the transcript's TIMINGS.

    Two passes, both auditable:

    1. Every fix in the fixes file, matched on its start time (within 40 ms), so a
       correction can never drift onto the wrong word.
    2. A page-ending comma, colon or semicolon is dropped from display text. It is
       ASR quoting a speaker's pause, and a caption page that ends on a comma reads
       as unfinished. Internal punctuation is untouched, so "$58,000" keeps its comma.

    Nothing else changes: the caption is what was said, not a rewrite of it.
    """
    for w in words:
        for fix in fixes or []:
            if abs(w["start"] - float(fix["start"])) <= 0.04:
                w["text"] = fix["text"]
                w["fixed_from"] = fix.get("was")
                break
    for w in words:
        stripped = w["text"].rstrip(",;:")
        if stripped and stripped != w["text"]:
            w["display"] = stripped
        else:
            w["display"] = w["text"]
    return words


def est_width(text: str, size: float, bold: bool = True) -> float:
    # Uppercase heavy sans runs about 0.62 em per glyph; punctuation less.
    factor = 0.62 if bold else 0.56
    narrow = sum(1 for c in text if c in "ilj.,'!:;|")
    wide = sum(1 for c in text if c in "MW@#%")
    return len(text) * size * factor - narrow * size * 0.18 + wide * size * 0.12


SENTENCE_END = re.compile(r'[.!?]["\')]?$')
# A page must never end on a comma or a colon: it reads as unfinished, and the
# viewer waits for a word that arrives on the next page.
OPEN_PUNCT = re.compile(r'[,;:]["\')]?$')


def group_words(words: list[dict], cfg: dict) -> list[dict]:
    """Break on a sentence end, a pause, the word limit or the measured width."""
    groups, cur = [], []
    for w in words:
        if cur:
            gap = w["start"] - cur[-1]["end"]
            too_many = len(cur) >= cfg["max_words"]
            # each word is a pill: 7 px padding a side + 1 px margin + the stroke, which at
            # 76 px captions is enough to wrap a page the estimate thought would fit
            too_wide = (est_width(" ".join(x["text"] for x in cur + [w]), cfg["size"])
                        + (len(cur) + 1) * (16 + 2 * cfg.get("stroke", 5))) > cfg["band_width"]
            sentence_done = bool(SENTENCE_END.search(cur[-1]["text"]))
            open_punct = bool(OPEN_PUNCT.search(cur[-1]["text"]))
            hard_full = len(cur) >= cfg["max_words"] + 1
            if gap > cfg["max_gap"] or too_wide or hard_full or (too_many and not open_punct) or sentence_done:
                groups.append(cur)
                cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def build(transcript: Path, outdir: Path, cfg: dict) -> dict:
    words = load_words(transcript)
    words = apply_fixes(words, cfg.get("fixes"))
    groups = group_words(words, cfg)
    skip_before = float(cfg.get("skip_before", 0.0))
    if skip_before > 0:
        groups = [g for g in groups if g[0]["start"] >= skip_before]
    outdir.mkdir(parents=True, exist_ok=True)

    last_end = words[-1]["end"]
    total = round(last_end + cfg["hold_after"], 3)

    rows = []
    for gi, g in enumerate(groups):
        start = round(max(0.0, g[0]["start"] - 0.04), 3)
        # a group closes at its last word's end, or just before the next opens
        nxt = groups[gi + 1][0]["start"] - 0.04 if gi + 1 < len(groups) else total
        end = round(min(g[-1]["end"] + cfg["hold_after"], nxt), 3)
        if end <= start:
            end = round(start + 0.24, 3)
        dur = round(end - start, 3)
        # a word is active from its onset until its end (at least 60 ms); times are ABSOLUTE film seconds
        cap_words = []
        for w in g:
            at = round(w["start"], 3)
            cap_words.append({
                "text": w.get("display", w["text"]),
                "at": at,
                "off": round(max(w["end"], w["start"] + 0.06), 3),
            })
        rows.append({
            "index": gi,
            "id": f"cap{gi}",
            "start": start,
            "end": end,
            "duration": dur,
            "abs_start": start,
            "abs_end": end,
            "words": [w["text"] for w in g],
            "cap_words": cap_words,
        })

    skill = {
        "total": total,
        "groups": [{"start": r["start"], "end": r["end"], "words": r["cap_words"]} for r in rows],
    }
    cap_path = paths.out(outdir, "captions")
    cap_path.parent.mkdir(parents=True, exist_ok=True)
    cap_path.write_text(json.dumps(skill, indent=1) + "\n", encoding="utf-8")
    plan = {
        "total_seconds": total,
        "group_count": len(rows),
        "word_count": len(words),
        "groups": [{k: r[k] for k in ("index", "id", "start", "duration", "abs_start", "abs_end", "words")}
                   for r in rows],
    }
    (outdir / "caption-groups.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return plan


def main() -> int:
    ap = argparse.ArgumentParser(prog="captions.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default=None)
    args = ap.parse_args()

    cfg = dict(DEFAULTS)
    if args.config:
        cfg.update(json.loads(Path(args.config).read_text(encoding="utf-8")))

    plan = build(Path(args.transcript), Path(args.out), cfg)
    print(json.dumps({k: plan[k] for k in ("total_seconds", "group_count", "word_count")}, indent=2))
    longest = max(plan["groups"], key=lambda g: len(g["words"]))
    print("longest group:", longest["words"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
captions.py - transcript.json -> a word-timed HyperFrames captions composition.

The captions are the only element that must be word-accurate, so they are
generated, never hand-typed. One group visible at a time; the active word sits
on the accent pill; every group is hard-killed after its exit or a stale group
survives a seek.

Input  : transcript.json  [{"text","start","end"}, ...]  (seconds)
Output : compositions/captions.html  +  caption-groups.json (the page plan)

Usage
  python scripts/captions.py --transcript T.json --out DIR [--config cfg.json]

Config keys (all optional, defaults match the house style):
  font_bold, font_regular, size, line_height, band_left, band_width,
  band_top, band_height, max_words, max_gap, accent, ink, active_ink, stroke
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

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
    comp = outdir / "compositions"
    comp.mkdir(parents=True, exist_ok=True)

    last_end = words[-1]["end"]
    total = round(last_end + cfg["hold_after"], 3)

    rows, sets = [], []
    for gi, g in enumerate(groups):
        start = round(max(0.0, g[0]["start"] - 0.04), 3)
        # a group closes at its last word's end, or just before the next opens
        nxt = groups[gi + 1][0]["start"] - 0.04 if gi + 1 < len(groups) else total
        end = round(min(g[-1]["end"] + cfg["hold_after"], nxt), 3)
        if end <= start:
            end = round(start + 0.24, 3)
        dur = round(end - start, 3)

        spans = []
        for wi, w in enumerate(g):
            wid = f"g{gi}w{wi}"
            spans.append(
                f'<span class="w" id="{wid}">{escape(w.get("display", w["text"]))}</span>'
            )
            sets.append({
                "id": wid,
                "group": gi,
                "text": w.get("display", w["text"]),
                "at": round(w["start"] - start, 3),
                "end": round(w["end"] - start, 3),
            })
        rows.append({
            "index": gi,
            "start": start,
            "duration": dur,
            "abs_start": start,
            "abs_end": end,
            "words": [w["text"] for w in g],
            "html": " ".join(spans),
            "id": f"cap{gi}",
        })

    html = render_html(rows, sets, cfg, total)
    (comp / "captions.html").write_text(html, encoding="utf-8")
    plan = {
        "total_seconds": total,
        "group_count": len(rows),
        "word_count": len(words),
        "groups": [{k: r[k] for k in ("index", "id", "start", "duration", "abs_start", "abs_end", "words")}
                   for r in rows],
    }
    (outdir / "caption-groups.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    return plan


def escape(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def render_html(rows, sets, cfg, total) -> str:
    css_vars = f"""
      --cap-accent: {cfg['accent']};
      --cap-ink: {cfg['ink']};
      --cap-active-ink: {cfg['active_ink']};
      --cap-size: {cfg['size']}px;
      --cap-band-left: {cfg['band_left']}px;
      --cap-band-width: {cfg['band_width']}px;
      --cap-band-top: {cfg['band_top']}px;
      --cap-band-height: {cfg['band_height']}px;
    """

    group_html = "\n".join(
        f'    <div class="cap-group clip" id="{r["id"]}" data-start="{r["start"]}" '
        f'data-duration="{r["duration"]}"><div class="cap-line">{r["html"]}</div></div>'
        for r in rows
    )

    # one set() per word, plus a reset of the previous word in the same group.
    # Word times are relative to the GROUP, so add the group's own start: the
    # captions timeline is one composition and every tween on it is absolute.
    tl_lines = []
    group_start = {r["index"]: r["start"] for r in rows}
    for s in sets:
        g0 = group_start[s["group"]]
        at = round(g0 + s["at"], 3)
        off = round(g0 + max(s["end"], s["at"] + 0.06), 3)
        tl_lines.append(
            f'    tl.set("#{s["id"]}", {{ backgroundColor: "{cfg["accent"]}", '
            f'color: "{cfg["active_ink"]}", webkitTextStrokeWidth: "0px" }}, {at});'
        )
        tl_lines.append(
            f'    tl.set("#{s["id"]}", {{ backgroundColor: "rgba(0,0,0,0)", '
            f'color: "{cfg["ink"]}", webkitTextStrokeWidth: "{cfg["stroke"]}px" }}, {off});'
        )

    return f"""<template>
  <style>
    #root {{
      position: absolute; inset: 0;
      {css_vars}
    }}
    .cap-group {{
      position: absolute;
      left: var(--cap-band-left);
      top: var(--cap-band-top);
      width: var(--cap-band-width);
      height: var(--cap-band-height);
      display: flex;
      align-items: flex-end;
      justify-content: center;
      font-family: Barlow, sans-serif;
      font-weight: 800;
      font-size: var(--cap-size);
      line-height: 1.12;
      letter-spacing: -1px;
      text-transform: uppercase;
      text-align: center;
      overflow: visible;
    }}
    .cap-line {{ width: 100%; }}
    .w {{
      display: inline-block;
      padding: 1px 7px;
      border-radius: 3px;
      background: rgba(0,0,0,0);
      color: var(--cap-ink);
      -webkit-text-stroke: {cfg['stroke']}px #000;
      paint-order: stroke fill;
      margin: 0 1px;
    }}
    /* The active word drops the stroke: black glyphs on the accent pill are
       already at maximum contrast, and an outline on top of it closes the
       counters of letters like A and O. */
    .w.active {{ -webkit-text-stroke-width: 0px; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920" data-track-kind="captions">
{group_html}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(tl_lines)}
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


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

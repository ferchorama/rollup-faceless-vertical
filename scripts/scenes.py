#!/usr/bin/env python3
"""
scenes.py — one data file -> the whole HyperFrames scene set, high-energy edition.

Design brief this generator encodes
-----------------------------------
A faceless short has to win against a thumb, so the frame is never still and never
grey. Concretely:

  * every beat has its own ground colour (a colour flood on the cut);
  * a light sweep crosses the frame twice per beat;
  * speed streaks rip across on entry;
  * a progress rail fills for the whole beat, so something always moves;
  * numbers count up and land with weight;
  * bars overshoot and keep a live glow cap;
  * type is big: 96 px hook, 64 px beat line, up to 190 px numbers.

None of that may break the rules that keep it honest: everything stays inside the
measured safe rect, every chart carries its source, and the safe rect is the same
one `hyperframes check` enforces.

Usage
  python scripts/scenes.py --spec spec.json --beats beats.resolved.json --out DIR
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

import themes as theme_mod
import fx
import re

# --- spoken-order emphasis -------------------------------------------------------
# Every dim, un-dim and highlight of a text block or object is snapped to the word
# the voice says it on (transcript word timings), never to typed seconds, and runs in
# the order it is spoken: an item lights up on its word and steps back when the
# narration moves to the next item. Each emphasis tween carries a `// say:<word id>`
# tag; decorative loops carry `// decor`. qc.py static (emphasis) fails anything else.
WORDS: list[dict] = []          # transcript words, set by main()
EMPHASIS_LOG: list[dict] = []   # written to emphasis.json for qc.py
DIM = 0.35                      # opacity of an item the narration has moved past
EMPH_DUR = 0.22


def _norm(s: str) -> str:
    s = str(s).lower().replace("\u2019", "'").strip()
    s = re.sub(r"'s\b", "", s)
    return re.sub(r"[^a-z0-9%$&]", "", s.replace(".", "").replace(",", ""))


def find_word(say: str, beat: dict):
    """(word, local_t) for the first beat word matching `say` ("word", "word#2" for the
    second occurrence, "word@end" to snap to the word's end), else (None, None)."""
    if not say:
        return None, None
    at_end = say.endswith("@end")
    say = say[:-4] if at_end else say
    nth = 1
    if "#" in say:
        say, n = say.rsplit("#", 1); nth = int(n)
    key = _norm(say)
    hits = 0
    for w in WORDS:
        if not (beat["start"] - 0.01 <= w["start"] < beat["end"]):
            continue
        nw = _norm(w["text"])
        if nw == key or (len(key) >= 3 and nw.startswith(key)):
            hits += 1
            if hits == nth:
                t = (w["end"] if at_end else w["start"]) - beat["start"]
                return w, round(max(t, 0.0), 3)
    return None, None


def _first_label_word(label: str) -> str:
    for tok in str(label).split():
        if _norm(tok) and _norm(tok) not in ("the", "a", "of", "by"):
            return tok
    return ""


def emphasis_items(scene: dict) -> list[tuple[str, str | None]]:
    """(selector, say) per item. `say` comes from the spec item (`say`, null = never
    spoken), else the first word of its label. `scene.emphasis` overrides all."""
    if "emphasis" in scene:
        return [(e["sel"], e.get("say")) for e in scene["emphasis"]]
    t = scene["type"]
    if t in ("bars", "counter", "step"):
        key, pre = {"bars": ("rows", "#bar"), "counter": ("items", "#crow"),
                    "step": ("frames", "#step")}[t]
        return [(f"{pre}{i}", r["say"] if "say" in r else _first_label_word(r.get("label", "")))
                for i, r in enumerate(scene[key])]
    if t == "stack":
        says = scene.get("block_say") or [None] * len(scene["blocks"])
        return [(f"#sb{i}", says[i]) for i in range(len(scene["blocks"]))]
    if t == "gauge":
        out = []
        for i, tk in enumerate(scene.get("ticks", [])):
            sel = f"#gtick{i}"
            if abs(float(tk["value"]) - float(scene["value"])) < 1e-9:
                sel += ", #gvalue, #gmarker"
            out.append((sel, tk.get("say")))
        return out
    return []


def emphasis_js(scene: dict, beat: dict) -> str:
    items = emphasis_items(scene)
    if not items:
        return ""
    ev, unspoken = [], []
    for sel, say in items:
        if say is None:
            unspoken.append(sel); continue
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say,
                                 "status": "unanchored"})
            unspoken.append(sel); continue
        ev.append((at, w, sel, say))
    ev.sort(key=lambda e: (e[0], int(str(e[1]["id"]).lstrip("w"))))
    if not ev:
        return ""
    raw = "emphasis" in scene   # explicit selectors are used as given
    kids = lambda s: ", ".join(x.strip() if raw or x.strip().startswith(("#gvalue", "#gmarker")) else f"{x.strip()} > *"
                               for x in s.split(","))
    js = []
    for k, (at, w, sel, say) in enumerate(ev):
        tag = f"// say:{w['id']} {w['text']}"
        if k == 0:
            others = [e[2] for e in ev[1:]] + unspoken
            if others:
                js.append(f'    tl.to("{", ".join(kids(o) for o in others)}", {{ opacity: {DIM}, '
                          f'duration: {EMPH_DUR}, ease: "power2.out" }}, {at}); {tag}')
        else:
            js.append(f'    tl.to("{kids(ev[k-1][2])}", {{ opacity: {DIM}, duration: {EMPH_DUR}, '
                      f'ease: "power2.out" }}, {at}); {tag}')
        js.append(f'    tl.to("{kids(sel)}", {{ opacity: 1, duration: {EMPH_DUR}, '
                  f'ease: "power2.out" }}, {at}); {tag}')
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "ok",
                             "word": w["id"], "text": w["text"], "t": at,
                             "abs_t": round(beat["start"] + at, 3)})
    return "    // spoken-order emphasis\n" + "\n".join(js)


HL_SCALE = 1.08          # highlight pop; rows grow from their left edge
HL_IN, HL_OUT = 0.14, 0.30
HL_MIN_HOLD = 0.55
HL_FULL_WIDTH = ("#bar", "#sb")   # rows that span the safe width: ring, not scale


# highlight_strength (spec, default "subtle")
HL_STYLES = {
    "subtle": {"scale": 1.03, "glow": 6, "glow_a": 0.35, "bright": 1.10, "ring": 1.5, "ring_a": 0.55,
               "halo": 10, "halo_a": 0.25, "in": 0.25, "out": 0.25, "ease_in": "power2.out"},
    "strong": {"scale": 1.08, "glow": 16, "glow_a": 1.0, "bright": 1.30, "ring": 5, "ring_a": 1.0,
               "halo": 30, "halo_a": 1.0, "in": 0.14, "out": 0.30, "ease_in": "back.out(3)"},
}


def _rgba(hex_: str, a: float) -> str:
    h = hex_.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


def highlight_js(scene: dict, beat: dict, strength: str = "subtle") -> str:
    """"emphasis": "highlight": nothing ever dims. When the VO says an item, that item pops
    (scale 1.08, back.out), glows in the scene accent and brightens, holds for the spoken
    reference (its word, at least 0.55 s, never past the next highlight), then eases back.
    Same word anchors as dialogue mode (align.json -> transcript), same // say: tags, so
    qc.py emphasis checks sync and spoken order. Overlap/edge QC samples the pop's peak."""
    items = [(sel, say) for sel, say in emphasis_items(scene) if say is not None]
    if not items:
        return ""
    acc = scene.get("accent") or YELLOW
    st = HL_STYLES.get(strength, HL_STYLES["subtle"])
    hl_in, hl_out, hl_scale = st["in"], st["out"], st["scale"]
    ev = []
    for sel, say in items:
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "unanchored"})
            continue
        ev.append((at, w, sel, say))
    ev.sort(key=lambda e: (e[0], int(str(e[1]["id"]).lstrip("w"))))
    js = ["    // spoken-word highlights (no dimming)"]
    b0 = float(beat["start"])
    for k, (at, w, sel, say) in enumerate(ev):
        tag = f"// say:{w['id']} {w['text']}"
        nxt = ev[k + 1][0] if k + 1 < len(ev) else float(beat.get("duration", at + 2)) - hl_out - 0.05
        hold = max(HL_MIN_HOLD, float(w["end"]) - b0 - at + 0.15)
        rel = round(max(at + hl_in + 0.05, min(at + hold, nxt - 0.02)), 3)
        for one in sel.split(","):
            one = one.strip()
            glow_on = f'filter: "drop-shadow(0px 0px {st["glow"]}px {_rgba(acc, st["glow_a"])}) brightness({st["bright"]})"'
            glow_off = f'filter: "drop-shadow(0px 0px 0px {_rgba(acc, 0)}) brightness(1)"'
            if one.startswith(HL_FULL_WIDTH):
                # full-width rows have no room to grow inside the safe zone: an accent ring
                # flashes round the row instead of a scale pop
                # the highlight effect must not use outlines/borders (2026-11-25): glow only
                js.append(f'    tl.to("{one}", {{ {glow_on}, duration: {hl_in}, ease: "{st["ease_in"]}" }}, {at}); {tag}')
                js.append(f'    tl.to("{one}", {{ {glow_off}, duration: {hl_out}, ease: "power2.inOut" }}, {rel}); // release')
                continue
            if one.startswith("#step"):
                origin = f"{STEP_CX - STEP_LEFT}px {STEP_DOT_TOP + STEP_DOT / 2}px"
                js.append(f'    tl.to("{one}", {{ scale: {hl_scale}, transformOrigin: "{origin}", '
                          f'{glow_on}, duration: {hl_in}, ease: "{st["ease_in"]}" }}, {at}); {tag}')
                js.append(f'    tl.to("{one}", {{ scale: 1, {glow_off}, '
                          f'duration: {hl_out}, ease: "power2.inOut" }}, {rel}); // release')
                continue
            if one.startswith("#gtick"):
                # scale the label from its own baseline so tick labels keep one baseline
                one, origin = one.replace("#gtick", "#gticklab"), "50% 100%"
            else:
                origin = "50% 50%" if one.startswith(("#gvalue", "#gmarker", ".logo", "#logo")) else "0% 50%"
            js.append(f'    tl.to("{one}", {{ scale: {hl_scale}, transformOrigin: "{origin}", '
                      f'{glow_on}, duration: {hl_in}, ease: "{st["ease_in"]}" }}, {at}); {tag}')
            js.append(f'    tl.to("{one}", {{ scale: 1, {glow_off}, '
                      f'duration: {hl_out}, ease: "power2.inOut" }}, {rel}); // release')
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "ok",
                             "mode": "highlight", "word": w["id"], "text": w["text"], "t": at,
                             "release": rel, "abs_t": round(b0 + at, 3)})
    return "\n".join(js)


# --- highlighter sweep: the default ("subtle") highlight ---------------------------------
# The highlight effect must not use outlines/borders. When the VO says an item, a
# translucent accent bar (30 %, skewed, rounded) wipes left->right BEHIND its key number
# or label text (scaleX 0->1 from the left, 0.3 s) and the text lifts slightly
# (brightness 1.15). No scale on text; marks without text (marker, logo) get the lift
# plus at most 1.02. The bar is a ::before driven by the CSS variable --hl, so it is
# seekable and never changes layout.
HL_TEXT_CHILD = ("barval", "stepval", "cval", "gticklab")   # inside a row / tick
HL_SELF_TEXT = ("gvalue", "problab", "probchip", "gticklab", "clab", "steplab")
HL_ABSOLUTE = {"gvalue", "gticklab", "problab", "probchip"}  # already positioned: never override
HL_SWEEP_IN, HL_SWEEP_OUT = 0.30, 0.25
SWEEP_CSS = """
    .hl {{ isolation: isolate; --hl: 0; }}
    .hl-rel {{ position: relative; width: fit-content; }}  /* in-flow text only, and the bar hugs the text, not the row */
    .hl::before {{ content: ""; position: absolute; z-index: -1; left: -0.10em; right: -0.10em;
      top: 0.16em; bottom: 0.04em; background: {acc}; opacity: 0.30; border-radius: 0.14em;
      transform: skewX(-10deg) scaleX(var(--hl)); transform-origin: 0% 50%; }}
"""


def _hl_mark(markup: str, sel: str) -> tuple[str, str | None]:
    """Tag the text element that should carry the sweep for `sel`; return its selector."""
    m = re.match(r"#([\w-]+)$", sel.strip())
    if not m:
        return markup, None
    key = m.group(1)
    i = markup.find(f'id="{key}"')
    if i < 0:
        return markup, None
    tag0 = markup.rfind("<", 0, i)
    tag_end = markup.find(">", i)
    head = markup[tag0:tag_end]
    cm = re.search(r'class="([^"]*)"', head)
    own = cm.group(1).split() if cm else []
    def add(at_tag: int) -> str:
        e = markup.find(">", at_tag)
        t = markup[at_tag:e]
        tc = re.search(r'class="([^"]*)"', t)
        rel = "" if tc and set(tc.group(1).split()) & HL_ABSOLUTE else " hl-rel"
        if 'class="' in t:
            t2 = t.replace('class="', f'class="hl{rel} ', 1)
        else:
            t2 = t.replace("<span", '<span class="hl hl-rel"', 1).replace("<div", '<div class="hl hl-rel"', 1)
        t2 += f' data-hl="{key}"'
        return markup[:at_tag] + t2 + markup[e:]
    if any(c in HL_SELF_TEXT for c in own):
        return add(tag0), f'[data-hl="{key}"]'
    window = markup[tag_end:tag_end + 2500]
    for c in HL_TEXT_CHILD:
        j = window.find(f'class="{c}')
        if j >= 0:
            return add(markup.rfind("<", 0, tag_end + j)), f'[data-hl="{key}"]'
    if "sblock" in own:
        j = window.find("<span")
        if j >= 0:
            return add(tag_end + j), f'[data-hl="{key}"]'
    return markup, None


def sweep_highlight(scene: dict, beat: dict, markup: str) -> tuple[str, str, str]:
    """Returns (markup with .hl tags, js, css) for the highlighter sweep."""
    items = [(sel, say) for sel, say in emphasis_items(scene) if say is not None]
    acc = scene.get("accent") or YELLOW
    if not items:
        return markup, "", ""
    ev = []
    for sel, say in items:
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "unanchored"})
            continue
        ev.append((at, w, sel, say))
    ev.sort(key=lambda e: (e[0], int(str(e[1]["id"]).lstrip("w"))))
    js = ["    // highlighter sweep on the spoken word (no dimming, no outlines)"]
    b0 = float(beat["start"])
    for k, (at, w, sel, say) in enumerate(ev):
        tag = f"// say:{w['id']} {w['text']}"
        nxt = ev[k + 1][0] if k + 1 < len(ev) else float(beat.get("duration", at + 2)) - HL_SWEEP_OUT - 0.05
        hold = max(HL_MIN_HOLD, float(w["end"]) - b0 - at + 0.25)
        rel = round(max(at + HL_SWEEP_IN + 0.10, min(at + hold, nxt - 0.02)), 3)
        for one in sel.split(","):
            one = one.strip()
            markup, hs = _hl_mark(markup, one)
            if hs:
                js.append(f'    tl.to(\'{hs}\', {{ "--hl": 1, filter: "brightness(1.15)", duration: {HL_SWEEP_IN}, '
                          f'ease: "power2.out" }}, {at}); {tag}')
                js.append(f'    tl.to(\'{hs}\', {{ "--hl": 0, filter: "brightness(1)", duration: {HL_SWEEP_OUT}, '
                          f'ease: "power2.inOut" }}, {rel}); // release')
            else:   # a mark with no text: gentle lift only
                org = "100% 50%" if one in ("#logo", ".logo") else "50% 50%"   # logos sit at the right safe edge
                js.append(f'    tl.to("{one}", {{ scale: 1.02, transformOrigin: "{org}", filter: "brightness(1.2)", '
                          f'duration: {HL_SWEEP_IN}, ease: "power2.out" }}, {at}); {tag}')
                js.append(f'    tl.to("{one}", {{ scale: 1, filter: "brightness(1)", duration: {HL_SWEEP_OUT}, '
                          f'ease: "power2.inOut" }}, {rel}); // release')
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "ok",
                             "mode": "highlight-sweep", "word": w["id"], "text": w["text"], "t": at,
                             "release": rel, "abs_t": round(b0 + at, 3)})
    return markup, "\n".join(js), SWEEP_CSS.format(acc=acc).replace("{{", "{").replace("}}", "}")


def anchor_scene_times(scene: dict, beat: dict) -> dict:
    """Resolve `<x>_say` keys (chip_say, stamp_say, pulse_say, logo_say) into `<x>_at`
    seconds from the transcript, so builders never see a typed second for a highlight."""
    scene = dict(scene)
    for key in ("chip", "stamp", "pulse", "logo"):
        say = scene.get(f"{key}_say")
        if not say:
            continue
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": key, "say": say, "status": "unanchored"})
            continue
        scene[f"{key}_at"] = at
        scene[f"_{key}_tag"] = f" // say:{w['id']} {w['text']}"
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": key, "say": say, "status": "ok",
                             "word": w["id"], "text": w["text"], "t": at,
                             "abs_t": round(beat["start"] + at, 3)})
    return scene

# --- geometry enforced by `hyperframes check` on 1080x1920 -------------------
SAFE = {"left": 120, "top": 288, "right": 780, "bottom": 1248}
UPPER_W = 768          # 120 .. 888
LOWER_W = 660          # 120 .. 780
SOURCE_Y = 1064
RAIL_Y = 1240

# --- the palette ------------------------------------------------------------
INK = "#FFFFFF"
MUTED = "#B9C0CC"
YELLOW = "#FFED00"
RED = "#FF4A4A"
MINT = "#00E08F"
AMBER = "#FFB020"
BLUE = "#5B8CFF"
VIOLET = "#B57BFF"

# Grounds are dark but tinted, so a cut reads as a colour change, not a blink.
GROUNDS = {
    "black": "#0B0B0F",
    "red": "#1A0710",
    "mint": "#04150F",
    "amber": "#170F05",
    "blue": "#08101F",
    "violet": "#120A1E",
}

ACCENT = {
    "black": YELLOW, "red": RED, "mint": MINT,
    "amber": AMBER, "blue": BLUE, "violet": VIOLET,
}

FONT_FACE = """
    @font-face { font-family: "Barlow"; src: url("assets/fonts/Barlow-ExtraBold.ttf") format("truetype"); font-weight: 800; }
    @font-face { font-family: "Barlow"; src: url("assets/fonts/Barlow-Black.ttf") format("truetype"); font-weight: 900; }
    @font-face { font-family: "Inter"; src: url("assets/fonts/Inter-var.ttf") format("truetype"); font-weight: 100 900; }
"""

BASE_CSS = """
    #root { position: absolute; inset: 0; overflow: hidden; }
    /* .bg is the scenery and carries the camera; .stage holds what is read, at rest */
    .bg { position: absolute; inset: -80px; z-index: 0; }
    .stage { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px;
             z-index: 3; }
    .plate { position: absolute; inset: 0; z-index: 0; }
    .field { position: absolute; inset: 0; z-index: 0; overflow: hidden; }
    .fcol { position: absolute; border-radius: 8px 8px 0 0; opacity: 0.16;
            filter: blur(6px); }
    .orbit { position: absolute; border-radius: 50%; left: 0; top: 0; z-index: 0;
             filter: blur(8px); }
    .flash { position: absolute; inset: 0; z-index: 2; opacity: 0; }
    .beat-text {
      position: absolute; left: 126px; top: 292px; width: 648px; z-index: 3;
      transform-origin: 0% 50%;
      text-wrap: balance;  /* no orphan word ("HALF / GONE"): lines split evenly. 2026-11-25 */
      font-family: "Barlow", sans-serif; font-weight: 900; font-size: 64px;
      line-height: 1.02; letter-spacing: -1.8px; text-transform: uppercase; color: #FFFFFF;
    }
    /* The brand mark sits in its own band under the chart. It is placed on a light
       chip so a dark source file reads on the near-black plate without the logo ever
       being recoloured: the rule is "never recolour the mark", so the plate changes. */
    .logo { position: absolute; left: 126px; top: 942px; height: 74px; z-index: 3;
      display: flex; align-items: center; justify-content: center;
      padding: 0 20px; border-radius: 6px;
      background: rgba(255,255,255,0.94); box-shadow: 0 6px 24px rgba(0,0,0,0.45); }
    .logo img { max-height: 46px; max-width: 300px; display: block;
      object-fit: contain; }
    /* a label is not a mark: it stays as type, on the plate, no chip needed */
    .logo-label { background: none; box-shadow: none; padding: 0; }
    .logo-bare { background: none; box-shadow: none; padding: 0; }
    .logo-bare img { height: 52px; width: auto; max-height: none; max-width: 300px; }
    .logo-label span { font-family: "Inter", sans-serif; font-weight: 800;
      font-size: 36px; letter-spacing: 0.14em; color: rgba(255,255,255,0.95); }
    .src {
      position: absolute; left: 126px; bottom: calc(1920px - __SOURCEY__px - 34px); width: 654px; z-index: 3;
      font-family: "Inter", sans-serif; font-weight: 600; font-size: 28px;
      line-height: 1.16; color: rgba(255,255,255,0.62);
    }
    .grain { position: absolute; inset: 0; opacity: 0.05; pointer-events: none;
      background-image: radial-gradient(#fff 0.5px, transparent 0.5px); background-size: 3px 3px; }
"""


def esc(t: str) -> str:
    return html.escape(str(t), quote=True)


LOGO_POS = {
    # where the mark sits for each beat type, chosen so it never covers a number,
    # a chart label or the source line (checked by scripts/overlap.mjs)
    "hook": (126, 468),
    "step": (600, 446),
}
LOGO_DEFAULT_POS = (126, 942)


def _logo_on_dark(path: str) -> bool | None:
    """Look the file up in the skill's logo manifest by stem: is it transparent and
    legible on the dark plate (logo_audit.mjs)? None when unknown."""
    try:
        man = json.loads((Path(__file__).resolve().parent.parent / "logos" / "manifest.json")
                         .read_text(encoding="utf-8"))
    except Exception:
        return None
    stem = Path(path).stem
    for key, e in man.get("logos", {}).items():
        for f in e.get("files", []):
            if Path(f.replace("\\", "/")).stem == stem:
                return bool(e.get("on_dark")) if "on_dark" in e else None
    return None


def logo_block(scene: dict, project_root: Path | None = None) -> tuple[str, str]:
    """
    The brand mark for this beat, or its text label.

    A logo is not optional decoration: if the voice says "Nvidia", the frame shows the
    NVIDIA mark. But a missing file must never become a broken image, so the fallback
    is the label, drawn at the same box so the layout does not shift.

    A transparent mark that reads on the dark plate is placed bare. Only a dark mark
    with no reversed file gets the light chip (the plate changes, never the mark).
    """
    label = scene.get("logo_label")
    path = scene.get("logo")
    if not label and not path:
        return "", ""
    left, top = scene.get("logo_pos") or LOGO_POS.get(scene.get("type"), LOGO_DEFAULT_POS)
    pos = f' style="left:{int(left)}px; top:{int(top)}px"'
    # a square mark (a coin, an app icon) reads tiny at the 52 px wordmark height; logo_h sets it
    img_h = f' style="height:{int(scene["logo_h"])}px; max-height:none"' if scene.get("logo_h") else ""

    if path:
        candidate = Path(path)
        if project_root and not candidate.is_absolute():
            candidate = Path(project_root) / candidate
        if candidate.exists():
            chip = scene.get("logo_chip")
            if chip is None:
                chip = not bool(_logo_on_dark(path))
            cls = "logo" if chip else "logo logo-bare"
            return (f'  <div class="{cls}" id="logo"{pos}>'
                    f'<img src="{esc(path)}" alt="{esc(label or "")}"{img_h} /></div>', "")
    if label:
        return (f'  <div class="logo logo-label" id="logo"{pos}>'
                f'<span>{esc(label)}</span></div>', "")
    return "", ""


# ---------------------------------------------------------------------------
# the shared energy layer every beat gets
# ---------------------------------------------------------------------------

def energy_layer(scene: dict, beat: dict, has_text: bool = False,
                 has_logo: bool = False) -> tuple[str, str]:
    """
    The background and the always-on motion. Heavy by design.

    Five layers run at once, all of them large:

      camera   the whole scene pushes in and drifts for the entire beat. This is the
               baseline: even if every other layer were still, the frame breathes.
      field    a skyline of accent bars that rises, falls and scrolls sideways.
      orbit    two huge soft discs rotating on opposite paths.
      band     bright accent bands crossing the frame at 18 deg, one every ~1.6 s.
      rail     the beat's progress with a live travelling head.

    Every layer is decoration (z-index 0-2). Content sits at z 3, so nothing here can
    cover a word. All of it is a function of timeline time: no timers, no random.
    """
    ground = scene.get("ground", "black")
    accent = scene.get("accent") or ACCENT.get(ground, YELLOW)
    dur = float(beat["duration"])
    SECOND = ACCENT.get("red", "#FF4A4A")

    # --- 1. camera: a constant push on the whole scene -----------------------
    # The push starts at the composed scale and grows, while the stage's own inset
    # (28 px) absorbs the shift: content moves, but the top edge never crosses y 288.
    # The camera pushes the DECORATION only. Content stays exactly where the layout
    # audit measures it, so a headline can never drift under the platform chrome.
    cam_js = (
        f'    tl.fromTo(".bg", {{ scale: 1.0, x: 0, y: 0 }}, '
        f'{{ scale: 1.10, x: -18, y: -22, duration: {round(dur, 2)}, ease: "none" }}, 0);'
    )

    # --- 2. field: a skyline that rises and scrolls --------------------------
    cols, col_js = [], []
    n_cols = 13
    for i in range(n_cols):
        x = -60 + i * 100
        # short, low and irregular: texture, not a series. It never reaches the
        # content bands (y < 1300).
        h = 90 + ((i * 137) % 210)
        cols.append(
            f'<div class="fcol" id="fc{i}" style="left:{x}px; bottom:-20px; '
            f'width:64px; height:{h}px; background:{accent}"></div>'
        )
        rise = round(0.05 + (i % 5) * 0.07, 2)
        col_js.append(
            f'    tl.fromTo("#fc{i}", {{ scaleY: 0, opacity: 0, transformOrigin: "50% 100%" }}, '
            f'{{ scaleY: 1, opacity: 0.17, duration: 0.55, ease: "power3.out" }}, {rise});'
        )
        # then it keeps working: a slow rise/fall for the whole beat
        col_js.append(
            f'    tl.to("#fc{i}", {{ scaleY: 1.22, duration: {round(dur * 0.42, 2)}, yoyo: true, '
            f'repeat: 1, ease: "sine.inOut" }}, {round(rise + 0.55, 2)}); // decor'
        )
    # the whole skyline scrolls sideways, always
    col_js.append(
        f'    tl.fromTo(".field", {{ x: 0 }}, {{ x: -180, duration: {round(dur, 2)}, '
        f'ease: "none" }}, 0);'
    )

    # --- 3. orbit: two big discs on opposite paths ---------------------------
    orbits = (
        f'  <div class="orbit" id="orb1" style="width:900px; height:900px; '
        f'background:radial-gradient(circle, {accent}26, transparent 68%)"></div>'
        f'\n  <div class="orbit" id="orb2" style="width:640px; height:640px; '
        f'background:radial-gradient(circle, {SECOND}22, transparent 70%)"></div>'
    )
    orbit_js = (
        f'    tl.fromTo("#orb1", {{ x: -260, y: -160, scale: 0.8 }}, '
        f'{{ x: 210, y: 240, scale: 1.25, duration: {round(dur, 2)}, ease: "none" }}, 0);'
        f'\n    tl.fromTo("#orb2", {{ x: 420, y: 900, scale: 1.1 }}, '
        f'{{ x: -160, y: 420, scale: 0.8, duration: {round(dur, 2)}, ease: "none" }}, 0);'
    )

    # No looping diagonal light band. It repeated on a metronome, crossed the reading
    # area and read as a screensaver. The cut still has its entry flash, and the beat
    # still has continuous motion from the camera, the skyline, the discs and the rail.
    bands, band_js = [], []

    # --- 5. rail -------------------------------------------------------------
    ticks = "".join(
        f'<div class="tick" style="left:{round(660 * k / 8, 1)}px"></div>' for k in range(1, 8)
    )
    rail = (f'  <div class="rail"><div class="rail-fill" id="railfill">{ticks}</div>'
            f'<div class="rail-head" id="railhead"></div></div>')
    rail_js = (
        f'    tl.fromTo("#railfill", {{ width: 0 }}, '
        f'{{ width: 660, duration: {round(dur, 2)}, ease: "none" }}, 0);'
        f'\n    tl.fromTo("#railhead", {{ x: 0 }}, '
        f'{{ x: 640, duration: {round(dur, 2)}, ease: "none" }}, 0);'
    )

    # --- 6. a hard cut of accent light on entry -----------------------------
    flash = f'  <div class="flash" id="flash" style="background:{accent}"></div>'
    flash_js = (
        f'    tl.fromTo("#flash", {{ opacity: 0.55 }}, {{ opacity: 0, duration: 0.22, ease: "power2.out" }}, 0); // decor'
    )

    plate = (f'  <div class="plate" style="background:radial-gradient('
             f'ellipse 900px 1100px at 25% 12%, {accent}1f, transparent 72%)"></div>')

    markup = f"""
  <div class="bg">
{plate}
  {orbits}
  <div class="field">{"".join(cols)}</div>
  </div>
  {flash}
  {rail}
"""
    js = "\n".join([cam_js, flash_js] + col_js + [orbit_js] + band_js + [rail_js])
    if has_logo:
        js += (f'\n    tl.fromTo("#logo", {{ opacity: 0, x: -18 }}, '
               f'{{ opacity: 1, x: 0, duration: 0.26, ease: "power4.out" }}, {scene.get("logo_at", 0.30)});'
               + (f'\n    tl.to("#logo", {{ scale: 1.12, transformOrigin: "0% 50%", duration: 0.16, yoyo: true, '
                  f'repeat: 1, ease: "power2.inOut" }}, {round(scene["logo_at"] + 0.26, 3)});{scene["_logo_tag"]}'
                  if scene.get("_logo_tag") else ""))

    # The headline lands hard on the beat's first spoken word. (Until 2026-11-25 it
    # "re-asserted" at 50% of the beat from opacity 0.25, which, with GSAP's immediate
    # render, held it dimmed for the whole first half on a typed second.)
    if has_text:
        fw = next((w for w in WORDS if beat["start"] - 0.01 <= w["start"] < beat["end"]), None)
        if fw is not None:
            at = round(max(fw["start"] - beat["start"], 0.0), 3)
            js += (f'\n    tl.fromTo("#beat-text", {{ opacity: 0, scale: 1.10, x: 18 }}, '
                   f'{{ opacity: 1, scale: 1, x: 0, duration: 0.26, ease: "power4.out" }}, {at});'
                   f' // say:{fw["id"]} {fw["text"]}')
    return markup, js


# ---------------------------------------------------------------------------
# scene builders
# ---------------------------------------------------------------------------

def hook_size(lines: list) -> int:
    """Largest Barlow 900 size at which the longest hook line fits one line in the
    band (560 px leaves room for a theme's prompt gutter). ~0.56 em per glyph."""
    longest = max(len(str(l)) for l in lines) or 1
    return int(max(56, min(96, 560 / (0.56 * longest))))


HOOK_PLOT_W = 600      # px; plot spans x 150-750, centred in the lower safe band (120-780)
HOOK_PLOT_LEFT = 150
HOOK_PLOT_H = 448      # px; the SVG viewBox uses the same size: never stretch a chart with markers
HOOK_PT_INSET = 40     # first/last point this far inside the plot, so dots, the head's glow and labels stay in


def build_hook(scene: dict) -> tuple[str, str]:
    lines = scene["lines"]
    pts = scene.get("points", [])
    if len(pts) < 2:
        raise SystemExit("scenes: hook needs at least 2 points")
    # The chart, its points, point labels and markers sit inside the safe zone with
    # padding, centred in the lower safe band (x 120-780, since the plot runs below
    # y 840). Until 2026-11-25 the plot was 648 wide at x 126 with the first point 8 px
    # from its edge, and the last point crossed x 780 (qc.py edge).
    # The viewBox is the plot's real pixel size and the aspect ratio is preserved, so one
    # SVG unit is one CSS pixel on both axes. Until 2026-11-25 a 600x352 viewBox was
    # stretched into a 600x448 box with preserveAspectRatio="none" and every point marker
    # rendered as an oval (qc.py overlap "marker-shape" now checks width == height).
    w, h = HOOK_PLOT_W, HOOK_PLOT_H
    inset = HOOK_PT_INSET
    ys = [p["y"] for p in pts]
    lo, hi = min(ys), max(ys)
    span = (hi - lo) or 1
    k = h / 352                      # keeps the vertical layout the stretched chart had

    def py(y):
        return round((352 - 70 - ((y - lo) / span) * (352 - 150)) * k, 1)

    step = (w - 2 * inset) / (len(pts) - 1)
    coords = [(round(inset + i * step, 1), py(p["y"])) for i, p in enumerate(pts)]
    path = "M " + " L ".join(f"{x} {y}" for x, y in coords)
    base_y = py(pts[0]["y"])
    peak_i = ys.index(max(ys))
    px_, py_ = coords[peak_i]
    accent = scene.get("accent") or MINT

    return f"""
  <div class="hook-band" style="--hook-size:{hook_size(lines)}px">
    <div id="hook-l1">{esc(lines[0])}</div>
    <div id="hook-l2">{esc(lines[1])}</div>
  </div>
  <div class="plot">
    <svg id="hook-plot" viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMid meet">
      <defs>
        <linearGradient id="fillgrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="{accent}" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="{accent}" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      <line class="gl" x1="0" y1="{py(hi)}" x2="{w}" y2="{py(hi)}" />
      <line class="gl" x1="0" y1="{base_y}" x2="{w}" y2="{base_y}" />
      <line id="hook-base" class="baseline" x1="0" y1="{base_y}" x2="{w}" y2="{base_y}" />
      <path id="hook-area" d="M {coords[0][0]} {base_y} L {path[2:]} L {coords[-1][0]} {base_y} Z"
            fill="url(#fillgrad)" opacity="0" />
      <path id="hook-line" d="{path}" />
      {"".join(f'<circle class="dot" id="dot{i}" cx="{x}" cy="{y}" r="10" />' for i, (x, y) in enumerate(coords))}
      <circle id="hook-head" cx="{coords[0][0]}" cy="{coords[0][1]}" r="13" />
      <circle id="hook-ping" cx="{px_}" cy="{py_}" r="10" fill="none"
              stroke="{accent}" stroke-width="3" opacity="0" />
    </svg>
    <div class="daylab" style="left:{max(int(coords[0][0]) - 24, 0)}px">{esc(pts[0].get("label",""))}</div>
    <div class="daylab r" style="right:{max(int(w - coords[-1][0]) - 24, 0)}px">{esc(pts[-1].get("label",""))}</div>
    <div class="chip" id="hook-chip" style="left:{min(px_ + 6, w - 210)}px; top:{max(py_ - 78, 0)}px">{esc(scene.get("chip",""))}</div>
    <div id="hook-stamp">{esc(scene.get("stamp",""))}</div>
  </div>
""", f"""
    const headState = {{ p: 0 }};
    const pts = {json.dumps(coords)};
    tl.to(headState, {{
      p: 1, duration: 1.55, ease: "power2.inOut",
      onUpdate: () => {{
        const n = pts.length - 1, f = headState.p * n;
        const i = Math.min(Math.floor(f), n - 1), t = f - i;
        const x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t;
        const y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t;
        gsap.set("#hook-head", {{ attr: {{ cx: x, cy: y }} }});
      }}
    }}, 0);
    tl.to("#hook-head", {{ opacity: 0, duration: 0.22 }}, 1.5);
    // axis-build: the grid and the baseline arrive before the data, so the eye has a
    // frame to read the line against.
    tl.fromTo(".gl", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.3, stagger: 0.08, ease: "power2.out" }}, 0.02);
    tl.fromTo("#hook-base", {{ opacity: 0 }}, {{ opacity: 0.9, duration: 0.3 }}, 0.18);
    // area-fill behind the line as it passes
    tl.fromTo("#hook-area", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "power2.out" }}, 1.1);
    // point-pop: each marker overshoots as the head reaches it
    tl.fromTo(".dot", {{ scale: 0, transformOrigin: "50% 50%" }},
      {{ scale: 1, duration: 0.2, stagger: 0.33, ease: "back.out(2.2)" }}, 0.45);
    // pulse-ping on the peak: one ring, finite
    tl.fromTo("#hook-ping", {{ attr: {{ r: 10 }}, opacity: 0.8 }}, // decor
      {{ attr: {{ r: 46 }}, opacity: 0, duration: 0.6, ease: "power2.out" }}, 1.15);
    tl.fromTo("#hook-stamp", {{ scale: 1.6, opacity: 0, rotate: -16 }},
      {{ scale: 1, opacity: 1, rotate: -8, duration: 0.24, ease: "power4.out" }}, {scene.get("stamp_at", 1.95)});{scene.get("_stamp_tag", "")}
    tl.fromTo("#hook-chip", {{ scale: 0.6, opacity: 0 }},
      {{ scale: 1, opacity: 1, duration: 0.28, ease: "back.out(2.4)" }}, {scene.get("chip_at", 0.7)});{scene.get("_chip_tag", "")}
    tl.to("#hook-l1", {{ scale: 1.04, transformOrigin: "0% 50%", duration: 0.1, yoyo: true, repeat: 3, ease: "power2.inOut" }}, {scene.get("pulse_at", 3.0)});{scene.get("_pulse_tag") or (" // decor" if scene.get("pulse_at", 3.0) >= 90 else "")}
"""


def build_bars(scene: dict) -> tuple[str, str]:
    rows = scene["rows"]
    if len(rows) > 4:
        raise SystemExit("scenes: four bars is the readable maximum")
    scale = float(scene.get("scale", 10))
    accent = scene.get("accent") or RED
    out, js = [], []
    top0 = 440
    # Two rows have to fill the band, or the frame reads as half-empty.
    gap = {2: 330, 3: 214, 4: 158}.get(len(rows), 158)
    for i, r in enumerate(rows):
        y = top0 + i * gap
        pct = max(min(float(r["value"]) / scale, 1.0), 0.04)
        out.append(f"""
  <div class="barrow" id="bar{i}" style="top:{y}px">
    <div class="barhead"><span class="barlab">{esc(r["label"])}</span><span class="barval">{esc(r["display"])}</span></div>
    <div class="bartrack"><div class="barfill" id="fill{i}"><div class="barcap"></div></div></div>
  </div>""")
        at = round(0.14 + i * scene.get("stagger", 0.38), 2)
        js.append(f'    tl.fromTo("#fill{i}", {{ width: 0 }}, '
                  f'{{ width: {round(660 * pct, 1)}, duration: 0.55, ease: "back.out(1.7)" }}, {at});')
        js.append(f'    tl.fromTo("#bar{i}", {{ x: -30, opacity: 0 }}, '
                  f'{{ x: 0, opacity: 1, duration: 0.24, ease: "power4.out" }}, {round(at - 0.06, 2)});')
        # the cap keeps breathing: a live edge on every bar
        js.append(f'    tl.to("#bar{i} .barcap", {{ opacity: 0.35, duration: 0.35, yoyo: true, repeat: 3, ease: "sine.inOut" }}, {round(at + 0.6, 2)}); // decor')
    # every row arrives against a rule, so the bars read as measurements
    for i in range(len(rows)):
        js.append(f'    tl.fromTo("#bar{i} .bartrack", {{ opacity: 0 }}, '
                  f'{{ opacity: 1, duration: 0.24 }}, {round(0.10 + i * scene.get("stagger", 0.38) * 0.5, 2)});')

    if scene.get("shake_last", True):
        i = len(rows) - 1
        at = round(0.14 + i * scene.get("stagger", 0.38) + 0.55, 2)
        js.append(fx.camera_shake(f"#bar{i}", at, px=7, frames=3))
        # (highlight-dim on typed seconds removed 2026-11-25: emphasis_js snaps every
        # dim/highlight to the spoken word instead)
    return "".join(out), "\n".join(js)


def _reel(cid: str, digit: str, size: int) -> str:
    """
    One digit as a vertical strip 0-9 repeated, so it can wrap while spinning.

    The window and the cell are both exactly `size` px, and the strip is translated in
    whole `size` steps. Anything else (an `em` cell in a `px` window) lands the strip
    between two digits and the reels overlap.
    """
    cells = "".join(f'<div class="cell" style="height:{size}px;line-height:{size}px">{d}</div>'
                    for d in "0123456789")
    strip = cells * 12
    return (f'<span class="reel" id="{cid}" style="height:{size}px;line-height:{size}px">'
            f'<span class="strip" id="{cid}s" data-layout-ignore>{strip}</span></span>')


def build_counter(scene: dict) -> tuple[str, str]:
    """
    Number beats as a slot machine: every digit is a reel that spins and lands.

    A count-up is a blur; a landing reel is a decision. The reel also makes the final
    value unmistakable at a glance, which is the whole job of a number beat.
    """
    rows = scene["items"]
    accent = scene.get("accent") or YELLOW
    size = int(scene.get("size", 150))

    # guard (unchanged): the animated text must equal the promised display
    for r in rows:
        want = r.get("display_to") or r.get("value")
        if not want:
            continue
        dec = int(r.get("decimals", 0))
        rendered = (r.get("prefix", "") + f"{float(r['to']):,.{dec}f}" + r.get("suffix", ""))
        if rendered != want:
            raise SystemExit(
                f"scenes: counter '{r['label']}' renders {rendered!r} but displays {want!r}. "
                f"Set prefix/suffix/decimals so the animated value equals the display, "
                f"or drop display_to.")

    out, js = [], []
    top0 = 430
    for i, r in enumerate(rows):
        y = top0 + i * 210
        text = (r.get("prefix", "") +
                f"{float(r['to']):,.{int(r.get('decimals', 0))}f}" +
                r.get("suffix", ""))
        # one reel per digit; separators and symbols are static type
        parts, reel_ids = [], []
        for k, ch in enumerate(text):
            if ch.isdigit():
                rid = f"r{i}d{k}"
                reel_ids.append((rid, ch))
                parts.append(_reel(rid, ch, size))
            else:
                parts.append(f'<span class="sep">{esc(ch)}</span>')

        out.append(f"""
  <div class="crow" id="crow{i}" style="top:{y}px; --reel-size:{size}px">
    <div class="clab">{esc(r["label"])}</div>
    <div class="cval" style="height:{size}px">{''.join(parts)}</div>
  </div>""")

        at = round(0.16 + i * 0.34, 2)
        js.append(f'    tl.fromTo("#crow{i}", {{ y: 34, opacity: 0 }}, '
                  f'{{ y: 0, opacity: 1, duration: 0.3, ease: "power4.out" }}, {at});')

        # spin each reel: down 2 turns plus the distance to its digit, staggered left
        # to right so the number assembles like a mechanical counter
        for j, (rid, digit) in enumerate(reel_ids):
            d = int(digit)
            turns = 2
            offset = -(turns * 10 + d) * size
            stagger = round(at + 0.06 + j * 0.045, 3)
            js.append(
                f'    tl.fromTo("#{rid}s", {{ y: 0 }}, '
                f'{{ y: {offset}, duration: 0.95, ease: "power3.out" }}, {stagger});'
            )
        # a small recoil as the reel lands: the mechanical click, in motion
        last = round(at + 0.06 + max(len(reel_ids) - 1, 0) * 0.045 + 0.95, 3)
        js.append(f'    tl.fromTo("#crow{i}", {{ y: 0 }}, '
                  f'{{ y: -6, duration: 0.08, yoyo: true, repeat: 1, ease: "power2.out" }}, {last});')

    return "".join(out), "\n".join(js)


def quote_size(q: str) -> int:
    """62 px up to ~90 characters, then smaller, so a long quote plus its credit ends
    above the source line instead of running into it (overlap.mjs checks this)."""
    n = len(str(q))
    return 62 if n <= 90 else int(max(46, 62 * (90 / n) ** 0.5))


def build_quote(scene: dict) -> tuple[str, str]:
    accent = scene.get("accent") or RED
    return f"""
  <div class="qwrap" id="qwrap">
    <div class="qmark" id="qmark">“</div>
    <div class="qtext" id="qtext" style="font-size:{quote_size(scene["quote"])}px">{esc(scene["quote"])}</div>
    <div class="qcredit" id="qcredit">{esc(scene["credit"])}</div>
  </div>
""", f"""
    tl.fromTo("#qwrap", {{ opacity: 0, y: 30, scale: 0.97 }},
      {{ opacity: 1, y: 0, scale: 1, duration: 0.32, ease: "power3.out" }}, 0.08);
    tl.fromTo("#qtext", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.4 }}, 0.2);
    tl.fromTo("#qcredit", {{ opacity: 0, y: 12 }}, {{ opacity: 1, y: 0, duration: 0.26 }}, {scene.get("credit_at", 1.8)});
    tl.to("#qmark", {{ scale: 1.10, transformOrigin: "0% 60%", duration: 0.4,
      yoyo: true, repeat: 2, ease: "sine.inOut" }}, 0.5); // decor
"""


STEP_LEFT = 186        # .step left edge
STEP_CX = 147          # shared centre x of the timeline rail and every dot
STEP_DOT = 22          # dot size (border-box, border included)
STEP_DOT_TOP = 8
STEP_RAIL_W = 4


def build_step(scene: dict) -> tuple[str, str]:
    rows = scene["frames"]
    out = []
    js = ['    tl.fromTo("#steprail", { scaleY: 0, transformOrigin: "50% 0%" }, '
          '{ scaleY: 1, duration: 0.5, ease: "power2.inOut" }, 0.2);']
    # "size": "big" (2026-11-25, closing card): larger type and pitch so a 3-row card fills
    # the safe zone down to a ONE-line source; keep the source short when using it
    big = scene.get("size") == "big" and len(rows) <= 3
    y0, pitch = (404, 226) if big else (420, 216)  # 216 keeps the last note clear of a two-line source line
    vars_ = "--step-val:108px; --step-lab:32px; --step-note:32px;" if big else ""
    # rail and dots share ONE centre x (STEP_CX); the rail runs from the first dot's centre
    # to the last dot's centre, so it never reaches the source line (2026-11-25: the rail
    # sat 6.5 px left of the dots and ran down through the source text)
    rail_top = y0 + STEP_DOT_TOP + STEP_DOT / 2
    rail_h = max(0, (len(rows) - 1) * pitch)
    out.append(f'  <div class="steprail" id="steprail" style="left:{STEP_CX - STEP_RAIL_W / 2}px; '
               f'width:{STEP_RAIL_W}px; top:{rail_top}px; height:{rail_h}px"></div>')
    for i, r in enumerate(rows):
        y = y0 + i * pitch
        out.append(f"""
  <div class="step" id="step{i}" style="top:{y}px; {vars_}">
    <div class="stepdot" id="stepdot{i}" data-align-to="#steprail" data-align-tol="1" style="left:{STEP_CX - STEP_LEFT - STEP_DOT / 2}px; border-color:{esc(r.get('color', YELLOW))}"></div>
    <div class="steplab">{esc(r["label"])}</div>
    <div class="stepval" style="color:{esc(r.get('color', INK))}">{esc(r["value"])}</div>
    <div class="stepnote">{esc(r.get("note",""))}</div>
  </div>""")
        js.append(f'    tl.fromTo("#step{i}", {{ x: 44, opacity: 0 }}, '
                  f'{{ x: 0, opacity: 1, duration: 0.3, ease: "power4.out" }}, {round(0.26 + i * 0.32, 2)});')
        js.append(f'    tl.fromTo("#step{i} .stepdot", {{ scale: 0 }}, '
                  f'{{ scale: 1, duration: 0.22, ease: "back.out(3)" }}, {round(0.26 + i * 0.32, 2)});')
    return "".join(out), "\n".join(js)


GAUGE_W = 740            # track width; left 126 -> right edge 866 (upper safe right 888)
GAUGE_H = 112            # track height (was 648 x 72 until 2026-11-25: read as small)
GAUGE_LABEL_MIN_GAP = 28     # px between neighbouring tick labels before the second row


def build_gauge(scene: dict) -> tuple[str, str]:
    """
    A value against a scale, drawn as a horizontal measure.

    This replaces an arc gauge that could not be read: at 9:16 the arc's tick labels
    collided, the needle pointed away from its own value, and the arc fill overshot the
    needle. A linear scale has none of those failure modes:

      * the track is the scale, with a labelled tick at each reference point
      * the fill stops exactly at the value, and the marker sits on its edge
      * the target is a distinct line above the track, never a label on top of another
      * the value is a number under the marker, where there is room for it
    """
    lo = float(scene.get("min", 0))
    hi = float(scene.get("max", 5))
    value = float(scene["value"])
    accent = scene.get("accent") or RED
    span = (hi - lo) or 1
    W = GAUGE_W
    x_of = lambda v: round(W * max(0.0, min(1.0, (float(v) - lo) / span)), 1)   # one value->x map

    # every tick label is centred on its own tick line (same x from x_of, translateX(-50%))
    # and all labels share one baseline; a second row is used only when two labels would
    # collide (2026-11-25: the 50% label sat a row higher and read as misaligned)
    ticks, placed = [], []                            # placed: (row, left, right)
    for k, t in enumerate(scene.get("ticks", [])):
        tx = x_of(t["value"])
        col = t.get("color", INK)
        half = len(str(t["label"])) * 0.66 * 40 / 2 + GAUGE_LABEL_MIN_GAP / 2   # ~Inter 800 at 40 px
        row = 0                                       # lowest row with room (greedy)
        while any(r == row and tx - half < R and tx + half > L for r, L, R in placed):
            row += 1
        placed.append((row, tx - half, tx + half))
        ticks.append(f"""
    <div class="gtick" id="gtick{k}" style="left:{tx}px; --tick-row:{row}">
      <div class="gtipline" id="gtipline{k}" style="background:{col}"></div>
      <div class="gticklab" id="gticklab{k}" data-align-to="#gtipline{k}" data-baseline-group="gticks-row{row}" style="color:{col}">{esc(t["label"])}</div>
    </div>""")

    extra = scene.get("extra_chip", "")
    chip = (f'<div class="gchip" id="gchip">{esc(extra)}</div>' if extra else "")

    return f"""
  <div class="gwrap">
    <div class="gtrack" id="gtrack">
      <div class="gfill" id="gfill" style="background:{accent}"></div>
      <div class="gmarker" id="gmarker" style="background:#FFFFFF"></div>
    </div>
    {''.join(ticks)}
    <div class="gvalue" id="gvalue" style="color:{accent}">{esc(scene.get("display", f"{value:g}"))}</div>
    {chip}
  </div>
""", f"""
    const gp = {x_of(value)};
    tl.fromTo("#gtrack", {{ scaleX: 0.6, opacity: 0, transformOrigin: "0% 50%" }},
      {{ scaleX: 1, opacity: 1, duration: 0.3, ease: "power3.out" }}, 0.10);
    tl.fromTo("#gvalue", {{ y: 22, opacity: 0 }},
      {{ y: 0, opacity: 1, duration: 0.24, ease: "power4.out" }}, 0.30);
    // the fill grows to the value, then the marker rides its leading edge
    tl.fromTo("#gfill", {{ width: 0 }}, {{ width: gp, duration: 0.85, ease: "power3.out" }}, 0.42);
    tl.fromTo("#gmarker", {{ x: 0, opacity: 0 }},
      {{ x: gp, opacity: 1, duration: 0.85, ease: "power3.out" }}, 0.42);
    tl.fromTo(".gtick", {{ opacity: 0, y: 8 }},
      {{ opacity: 1, y: 0, duration: 0.2, stagger: 0.09, ease: "power2.out" }}, 0.24);
"""


def build_prob(scene: dict) -> tuple[str, str]:
    pct = float(scene["probability"])
    accent = scene.get("accent") or MINT
    return f"""
  <div class="probwrap">
    <div class="probtrack"><div class="probfill" id="probfill"><div class="probstripe" id="probstripe"></div></div></div>
    <div class="problab" id="problab">{esc(scene["label"])}</div>
    <div class="probalt" id="probalt">{esc(scene.get("alt",""))}</div>
    <div class="probchip" id="probchip">{esc(scene.get("chip",""))}</div>
  </div>
""", f"""
    tl.fromTo("#probfill", {{ width: 0 }}, {{ width: {round(660 * pct, 1)}, duration: 0.9, ease: "power3.out" }}, 0.3);
    tl.fromTo("#problab", {{ opacity: 0, y: 16 }}, {{ opacity: 1, y: 0, duration: 0.24 }}, 1.0);
    tl.fromTo("#probalt", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.24 }}, 1.2);
    tl.fromTo("#probchip", {{ scale: 1.5, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.24, ease: "back.out(2.2)" }}, 1.25);
    tl.fromTo("#probstripe", {{ x: -140 }}, {{ x: 900, duration: 1.5, ease: "none" }}, 1.25);
"""


def build_stack(scene: dict) -> tuple[str, str]:
    blocks = scene["blocks"]
    accent = scene.get("accent") or YELLOW
    out = ['  <div class="stackwrap" id="stackwrap">']
    js = []
    for i, b in enumerate(blocks):
        out.append(f'    <div class="sblock" id="sb{i}"><span>{esc(b)}</span></div>')
        js.append(f'    tl.fromTo("#sb{i}", {{ y: -30, opacity: 0, scaleX: 0.8, transformOrigin: "0% 50%" }}, '
                  f'{{ y: 0, opacity: 1, scaleX: 1, duration: 0.26, ease: "back.out(1.6)" }}, {round(0.24 + i * 0.24, 2)});')
    out.append('  </div>')
    return "".join(out), "\n".join(js)


BUILDERS = {
    "hook": build_hook, "bars": build_bars, "counter": build_counter,
    "quote": build_quote, "step": build_step, "gauge": build_gauge,
    "prob": build_prob, "stack": build_stack,
}


def scene_css(t: str, accent: str) -> str:
    return {
        "hook": f"""
    .hook-band {{ position: absolute; z-index: 3; left: 126px; top: 312px; width: 660px; }}
    #hook-l1 {{ font-family: "Barlow", sans-serif; font-weight: 900; font-size: var(--hook-size, 96px); line-height: 0.94;
      letter-spacing: -3px; text-transform: uppercase; color: {YELLOW}; }}
    #hook-l2 {{ font-family: "Barlow", sans-serif; font-weight: 900; font-size: var(--hook-size, 96px); white-space: nowrap; line-height: 0.94;
      letter-spacing: -3px; text-transform: uppercase; color: {RED}; }}
    .plot {{ position: absolute; z-index: 3; left: {HOOK_PLOT_LEFT}px; top: 572px; width: {HOOK_PLOT_W}px; height: {HOOK_PLOT_H}px; }}
    #hook-plot {{ width: 100%; height: 100%; }}
    .gl {{ stroke: #FFFFFF; stroke-opacity: 0.12; stroke-width: 1; }}
    .baseline {{ stroke: {MINT}; stroke-width: 2.5; stroke-dasharray: 9 10; opacity: 0.9; }}
    #hook-line {{ fill: none; stroke: #FFFFFF; stroke-width: 7; stroke-linecap: round; stroke-linejoin: round; }}
    .dot {{ fill: #0B0B0F; stroke: #FFFFFF; stroke-width: 5; }}
    #hook-head {{ fill: {YELLOW}; filter: drop-shadow(0 0 14px rgba(255,237,0,0.95)); }}
    .daylab {{ position: absolute; bottom: 0px; font-family: "Inter", sans-serif; font-weight: 800;
      font-size: 26px; letter-spacing: 0.05em; color: rgba(255,255,255,0.72); }}
    .daylab.r {{ }}
    .chip {{ position: absolute; background: {MINT}; color: #04160F; font-family: "Inter", sans-serif;
      font-weight: 900; font-size: 32px; padding: 8px 16px; border-radius: 4px; white-space: nowrap; }}
    #hook-stamp {{ position: absolute; left: 330px; top: 210px; border: 6px solid #FF6B6B; color: #FF6B6B;
      font-family: "Barlow", sans-serif; font-weight: 900; font-size: 46px; letter-spacing: 0.05em;
      padding: 2px 16px; transform: rotate(-8deg); }}
""",
        "bars": f"""
    .barrow {{ position: absolute; z-index: 3; left: 126px; width: 654px; }}
    .barhead {{ display: flex; justify-content: space-between; align-items: baseline; }}
    .barlab {{ font-family: "Inter", sans-serif; font-weight: 800; font-size: 32px; letter-spacing: 0.03em;
      text-transform: uppercase; color: #FFFFFF; }}
    .barval {{ font-family: "Barlow", sans-serif; font-weight: 900; font-size: 64px; color: {accent};
      font-variant-numeric: tabular-nums; }}
    .bartrack {{ position: relative; margin-top: 20px; width: 654px; height: 46px; background: #232733; }}
    .barfill {{ position: absolute; left: 0; top: 0; height: 46px; background: {accent}; }}
    .barcap {{ position: absolute; right: -8px; top: -9px; width: 10px; height: 64px;
      background: #FFFFFF; opacity: 0.92; }}
""",
        "counter": f"""
    .crow {{ position: absolute; z-index: 3; left: 126px; width: 654px; border-bottom: 1px solid rgba(255,255,255,0.12);
      padding-bottom: 16px; }}
    .clab {{ font-family: "Inter", sans-serif; font-weight: 800; font-size: 30px; letter-spacing: 0.04em;
      text-transform: uppercase; color: {MUTED}; }}
    .cval {{ font-family: "Barlow", sans-serif; font-weight: 900; line-height: 1;
      font-size: var(--reel-size, 132px); line-height: 1.0;
      color: {accent}; font-variant-numeric: tabular-nums; letter-spacing: -2px;
      display: flex; align-items: center; overflow: hidden; }}
    /* each digit is a window onto a vertical strip: the slot-machine reel */
    .reel {{ position: relative; display: inline-block; overflow: hidden;
      width: 0.60em; vertical-align: top; }}
    .strip {{ position: absolute; left: 0; top: 0; display: block; text-align: center;
      will-change: transform; }}
    .cell {{ text-align: center; }}
    .sep {{ display: inline-block; }}
""",
        "quote": f"""
    .qwrap {{ position: absolute; z-index: 3; left: 126px; top: 392px; width: 648px; }}
    .qmark {{ font-family: "Barlow", sans-serif; font-weight: 900; font-size: 170px; line-height: 0.55;
      color: {accent}; height: 112px; padding-left: 34px; }}
    .qtext {{ font-family: "Barlow", sans-serif; font-weight: 800; font-size: 62px; line-height: 1.12;
      letter-spacing: -0.8px; color: #FFFFFF; }}
    .qcredit {{ margin-top: 30px; font-family: "Inter", sans-serif; font-weight: 700; font-size: 28px;
      line-height: 1.35; color: {MUTED}; }}
""",
        "step": f"""
    .steprail {{ position: absolute; z-index: 2;
      background: linear-gradient(to bottom, {accent}, rgba(255,255,255,0.06)); }}
    .step {{ position: absolute; z-index: 3; left: {STEP_LEFT}px; width: 594px; }}
    .stepdot {{ position: absolute; top: {STEP_DOT_TOP}px; width: {STEP_DOT}px; height: {STEP_DOT}px; border-radius: 50%;
      border: 4px solid {accent}; background: #0B0B0F; box-sizing: border-box; }}
    .steplab {{ font-family: "Inter", sans-serif; font-weight: 800; font-size: var(--step-lab, 28px); letter-spacing: 0.06em;
      text-transform: uppercase; color: {MUTED}; }}
    .stepval {{ font-family: "Barlow", sans-serif; font-weight: 900; font-size: var(--step-val, 88px); line-height: 1.02;
      font-variant-numeric: tabular-nums; }}
    .stepnote {{ font-family: "Inter", sans-serif; font-weight: 600; font-size: var(--step-note, 28px);
      color: rgba(255,255,255,0.62); }}
""",
        "gauge": f"""
    .gwrap {{ position: absolute; z-index: 3; left: 126px; top: 640px; width: {GAUGE_W}px; }}
    .gtrack {{ position: relative; width: {GAUGE_W}px; height: {GAUGE_H}px; background: rgba(255,255,255,0.10);
      border-radius: 6px; }}
    .gfill {{ position: absolute; left: 0; top: 0; height: {GAUGE_H}px; width: 0; border-radius: 6px 0 0 6px; }}
    .gmarker {{ position: absolute; left: -6px; top: -18px; width: 12px; height: {GAUGE_H + 36}px;
      border-radius: 3px; box-shadow: 0 0 22px 6px rgba(255,255,255,0.45); }}
    /* a tick is a zero-width anchor at x_of(value); line and label are both centred on it */
    .gtick {{ position: absolute; top: 0; width: 0; }}
    .gtipline {{ position: absolute; left: -2px; top: -14px; width: 4px; height: {GAUGE_H + 28}px; }}
    .gticklab {{ position: absolute; left: 0; transform: translateX(-50%);
      bottom: calc(100% + 22px + var(--tick-row, 0) * 52px); white-space: nowrap; text-align: center;
      font-family: "Inter", sans-serif; font-weight: 800; font-size: 40px; line-height: 1;
      letter-spacing: 0.02em; font-variant-numeric: tabular-nums; }}
    .gvalue {{ position: absolute; left: 0; top: {GAUGE_H + 52}px; font-family: "Barlow", sans-serif;
      font-weight: 900; font-size: 168px; line-height: 1; letter-spacing: -3px;
      font-variant-numeric: tabular-nums; }}
    .gchip {{ position: absolute; left: 0; top: {GAUGE_H + 240}px; display: inline-block;
      background: rgba(255,255,255,0.10); color: #FFFFFF; font-family: "Inter", sans-serif;
      font-weight: 700; font-size: 28px; padding: 8px 16px; border-radius: 4px; }}
""",
        "prob": f"""
    .probwrap {{ position: absolute; z-index: 3; left: 126px; top: 500px; width: 654px; }}
    .probtrack {{ position: relative; width: 660px; height: 84px; background: #232733; }}
    .probfill {{ position: relative; height: 84px; width: 0; background: {accent}; overflow: hidden; }}
    .probstripe {{ position: absolute; top: 0; left: 0; width: 90px; height: 84px;
      background: linear-gradient(90deg, transparent, rgba(255,255,255,0.45), transparent); }}
    .problab {{ margin-top: 22px; font-family: "Barlow", sans-serif; font-weight: 900; font-size: 54px;
      color: #FFFFFF; }}
    .probalt {{ margin-top: 8px; font-family: "Inter", sans-serif; font-weight: 700; font-size: 28px;
      color: {MUTED}; }}
    .probchip {{ position: absolute; right: 0; top: -70px; background: {YELLOW}; color: #000;
      font-family: "Inter", sans-serif; font-weight: 900; font-size: 32px; padding: 9px 18px;
      border-radius: 4px; letter-spacing: 0.06em; }}
""",
        "stack": f"""
    .stackwrap {{ position: absolute; z-index: 3; left: 126px; top: 500px; width: 648px; }}
    .sblock {{ height: 122px; margin-bottom: 18px; background: rgba(255,255,255,0.06);
      border-left: 10px solid {accent}; display: flex; align-items: center; padding-left: 28px;
      font-family: "Barlow", sans-serif; font-weight: 900; font-size: 50px; color: #FFFFFF;
      letter-spacing: 0.02em; }}
""",
    }.get(t, "")


BG_TINT = 0.70   # black over the photo: text and graphics must stay readable
BG_BLUR = 3      # px
BG_PUSH = 1.08   # slow push-in across the beat


def bg_layer(scene: dict, beat: dict, spec: dict) -> tuple[str, str]:
    """
    A real, downloaded, topic-related photo behind every beat (house rule since
    2026-11-25): the Fed building for the Fed, the NYSE for the market, the person for a
    quote. Never generated. Files live in <skill>/backgrounds with their source in
    backgrounds/manifest.json and are copied to the project's assets/bg.

    It sits under every theme layer with a black tint (BG_TINT), a slight blur and a slow
    push-in, so the theme stays the dominant look and the photo only sets the place.
    """
    path = scene.get("bg")
    if not path:
        return "", ""
    tint = float(scene.get("bg_tint", spec.get("bg_tint", BG_TINT)))
    pos = scene.get("bg_pos", "50% 50%")
    dur = round(float(beat.get("duration", 5)), 3)
    markup = (f'  <div class="bgphoto" data-layout-ignore><img id="bgimg" src="{esc(path)}" alt="" '
              f'style="object-position:{esc(pos)}" data-layout-ignore />'
              f'<div class="bgtint" style="background: rgba(0,0,0,{tint})"></div></div>')
    js = (f'    tl.fromTo("#bgimg", {{ scale: 1.0 }}, {{ scale: {BG_PUSH}, duration: {dur}, '
          f'ease: "none" }}, 0); // decor')
    return markup, js


BG_CSS = f"""
    .bgphoto {{ position: absolute; inset: 0; z-index: 0; overflow: hidden; pointer-events: none; }}
    .bgphoto img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover;
      filter: blur({BG_BLUR}px) saturate(0.85); transform-origin: 50% 45%; }}
    .bgtint {{ position: absolute; inset: 0; }}
"""


def emphasis_mode(scene: dict, spec: dict) -> str:
    """"dialogue" (default: dim/highlight in spoken order), "highlight" (no dimming; the
    spoken item pops + glows, see highlight_js) or "none" (no dimming, no highlight).
    Set film-wide with spec "emphasis": "none", or per scene with a string "emphasis"
    (a list there is still the explicit selector list)."""
    v = scene.get("emphasis")
    if isinstance(v, str):
        return v
    return spec.get("emphasis", "dialogue") if isinstance(spec.get("emphasis", "dialogue"), str) else "dialogue"


def build_scene(scene: dict, beat: dict, spec: dict) -> str:
    t = scene["type"]
    if t not in BUILDERS:
        raise SystemExit(f"scenes: unknown scene type '{t}' for beat {scene['beat']}")
    ground = scene.get("ground", "black")
    accent = scene.get("accent") or ACCENT.get(ground, YELLOW)
    scene = anchor_scene_times(scene, beat)
    scene["accent"] = accent

    markup, js = BUILDERS[t](scene)
    if emphasis_mode(scene, spec) in ("none", "highlight"):
        # "emphasis": "none": no dims, no de-emphasis, no opacity blinks;
        # every element stays at full opacity once it has entered. Entrances, exits to 0,
        # logo pulses and the caption karaoke highlight are unaffected.
        js = "\n".join(l for l in js.splitlines()
                        if not (l.strip().startswith("tl.to(") and re.search(r"opacity:\s*0\.\d", l)))
        if emphasis_mode(scene, spec) == "highlight" and not scene.get("static"):
            strength = scene.get("highlight_strength") or spec.get("highlight_strength", "subtle")
            if strength == "strong":       # pop + glow (+ ring on full-width rows)
                js = js + "\n" + highlight_js(scene, beat, "strong")
            else:                          # default: highlighter sweep, no outlines
                markup, hjs, hl_css = sweep_highlight(scene, beat, markup)
                js = js + "\n" + hjs
    elif not scene.get("static"):
        js = js + "\n" + emphasis_js(scene, beat)
    if "text" in scene:
        beat_text = scene["text"]
    else:
        beat_text = beat.get("text") or ""
    if beat_text:
        n = len(beat_text)
        size = 64 if n <= 26 else (56 if n <= 36 else 48)
        size = int(round(size * float(spec.get("text_scale", 1.0))))
        text_html = (f'  <div class="beat-text" id="beat-text" style="font-size:{size}px">'
                     f'{esc(beat_text)}</div>')
    else:
        text_html = ""
    srct = f'  <div class="src">{esc(scene["source"])}</div>' if scene.get("source") else ""
    logo_markup, logo_js = logo_block(scene, spec.get("project_root"))
    if (emphasis_mode(scene, spec) == "highlight"
            and (scene.get("highlight_strength") or spec.get("highlight_strength", "subtle")) != "strong"):
        # subtle highlights: the spoken-logo pulse is a gentle 1.03 lift that grows inward
        # from the right safe edge, not a 1.12 pop (it crossed x 888 on the NVDA beat)
        logo_js = logo_js.replace('scale: 1.12, transformOrigin: "0% 50%"', 'scale: 1.03, transformOrigin: "100% 50%"')
    e_markup, e_js = energy_layer(scene, beat, bool(text_html), bool(logo_markup))
    if (emphasis_mode(scene, spec) == "highlight"
            and (scene.get("highlight_strength") or spec.get("highlight_strength", "subtle")) != "strong"):
        e_js = e_js.replace('scale: 1.12, transformOrigin: "0% 50%"', 'scale: 1.03, transformOrigin: "100% 50%"')

    css = (BASE_CSS.replace("__ACCENT__", accent)
                    .replace("__RAILY__", str(RAIL_Y))
                    .replace("__SOURCEY__", str(SOURCE_Y)))
    css += scene_css(t, accent)
    css += locals().get("hl_css", "")
    theme = theme_mod.get(spec.get("theme", "broadcast"))
    css += theme["css"](accent)
    t_markup, t_js = theme["energy"](scene, beat, accent)
    bg_markup, bg_js = bg_layer(scene, beat, spec)
    css += BG_CSS
    e_markup = bg_markup + "\n" + e_markup + t_markup
    e_js = bg_js + "\n" + e_js
    e_js = e_js + "\n" + t_js
    if t == "hook":
        css += f"\n    #root {{ background: {GROUNDS.get(ground, '#0B0B0F')}; }}"

    return f"""<template>
  <style>
{FONT_FACE}{css}
  </style>
  <div id="root" data-composition-id="{scene['beat']}" data-width="{spec['width']}" data-height="{spec['height']}">
{e_markup}
  <div class="stage">
{text_html}
{markup}
{logo_markup}
{srct}
  </div>
    <div class="grain" data-layout-ignore></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{e_js}
{js}
    window.__timelines["{scene['beat']}"] = tl;
  </script>
</template>
"""


def build_index(spec: dict, beats_by_id: dict) -> str:
    hosts = []
    for s in spec["scenes"]:
        b = beats_by_id[s["beat"]]
        hosts.append(
            f'      <div id="h-{s["beat"]}" data-composition-id="{s["beat"]}"\n'
            f'           data-composition-src="compositions/{s["beat"]}.html"\n'
            f'           data-start="{b["start"]}" data-duration="{b["duration"]}"\n'
            f'           data-track-index="{len(hosts) + 1}" data-track-kind="graphics"></div>'
        )
    vo_total = spec["vo_total"]
    sfx = spec.get("sfx", [])
    sfx_hosts = "\n".join(
        f'      <audio id="sfx-{i}" class="clip" data-start="{s["at"]}" data-duration="{s["duration"]}"\n'
        f'             data-track-index="{100 + i}" data-volume="{s.get("volume", 0.6)}"\n'
        f'             src="{s["src"]}"></audio>'
        for i, s in enumerate(sfx)
    )
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={spec['width']}, height={spec['height']}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {spec['width']}px; height: {spec['height']}px; overflow: hidden; background: #0B0B0F; }}
      #root {{ position: absolute; inset: 0; background: #0B0B0F; }}
      #brand {{ position: absolute; top: {spec['brand']['top']}px; right: {spec['brand']['right']}px;
        width: {spec['brand']['width']}px; opacity: 0.95; }}
      #brand img {{ width: 100%; display: block; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="{spec['id']}" data-start="0" data-duration="{vo_total}"
         data-width="{spec['width']}" data-height="{spec['height']}" data-fps="{spec['fps']}">
{chr(10).join(hosts)}
      <div id="captions" data-composition-id="captions" data-composition-src="{spec['captions']}"
           data-start="{spec.get('captions_start', 0)}"
           data-duration="{round(float(spec.get('captions_end', vo_total)) - float(spec.get('captions_start', 0)), 3)}"
           data-track-index="90" data-track-kind="captions"></div>
      <div id="brand" class="clip" data-start="0" data-duration="{vo_total}" data-track-index="91">
        <img src="{spec['brand']['logo']}" alt="" data-layout-ignore />
      </div>
      <audio id="vo" class="clip" data-start="0" data-duration="{spec['vo_duration']}" data-track-index="95"
             data-volume="1" src="{spec['vo']}"></audio>
{sfx_hosts}
    </div>
    <script>
      window.__timelines["{spec['id']}"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(prog="scenes.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--beats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--transcript", default=None,
                    help="word timings (default: transcript.json next to the spec)")
    args = ap.parse_args()
    tpath = Path(args.transcript) if args.transcript else Path(args.spec).resolve().parent / "transcript.json"
    if tpath.exists():
        tw = json.loads(tpath.read_text(encoding="utf-8"))
        tw = tw.get("words", tw) if isinstance(tw, dict) else tw
        WORDS[:] = [{"id": w.get("id", f"w{i}"), "text": w.get("text", w.get("word", "")),
                     "start": float(w["start"]), "end": float(w["end"])} for i, w in enumerate(tw)]
    else:
        print(f"scenes: WARNING no transcript at {tpath}; dims/highlights cannot be anchored")

    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    bdata = json.loads(Path(args.beats).read_text(encoding="utf-8"))
    out = Path(args.out)
    comp = out / "compositions"
    comp.mkdir(parents=True, exist_ok=True)

    spec.setdefault("fps", bdata["fps"])
    spec.setdefault("width", 1080)
    spec.setdefault("height", 1920)
    spec["vo_total"] = bdata["vo_total"]
    spec["vo_duration"] = bdata.get("media_duration") or bdata["vo_total"]
    spec["total"] = bdata["total"]

    beats_by_id = {b["id"]: b for b in bdata["beats"]}
    written = []
    for scene in spec["scenes"]:
        if scene["beat"] not in beats_by_id:
            raise SystemExit(f"scenes: beat '{scene['beat']}' is not in {args.beats}")
        (comp / f"{scene['beat']}.html").write_text(
            build_scene(scene, beats_by_id[scene["beat"]], spec), encoding="utf-8")
        written.append(scene["beat"])

    (out / "index.html").write_text(build_index(spec, beats_by_id), encoding="utf-8")
    plan = {
        "id": spec["id"], "fps": spec["fps"],
        "vo_total": spec["vo_total"], "total": spec["total"],
        "scenes": [{"beat": s["beat"], "type": s["type"],
                    "start": beats_by_id[s["beat"]]["start"],
                    "duration": beats_by_id[s["beat"]]["duration"]} for s in spec["scenes"]],
    }
    (out / "scenes.json").write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    (out / "emphasis.json").write_text(json.dumps({"events": EMPHASIS_LOG}, indent=2) + "\n", encoding="utf-8")
    bad = [e for e in EMPHASIS_LOG if e["status"] != "ok"]
    print(f"emphasis: {len(EMPHASIS_LOG) - len(bad)} anchored, {len(bad)} unanchored"
          + ("".join(f"\n  UNANCHORED {e['beat']} {e['sel']} say={e['say']!r}" for e in bad)))
    print(f"wrote index.html + {len(written)} scenes -> {comp}")
    print(f"total {spec['total']}s ({int(round(spec['total'] * spec['fps']))} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

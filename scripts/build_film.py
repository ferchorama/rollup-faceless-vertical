#!/usr/bin/env python3
"""
build_film.py - spec.json + the voice's clock -> film.json, the one file the Remotion template renders.

The agent authors `spec.json` (what is on each beat). Everything else is generated, so a fix in a
generator applies to every future film:

    transcript.json + beats.json   --beats.py-->      beats.resolved.json
    transcript.json                --captions.py-->   skill_captions.json
    spec.json + beats.resolved.json + transcript.json + skill_captions.json
                                   --build_film.py--> film.json + public/ (staged assets) + scenes.json + emphasis.json

What this script resolves, so the React components never see a typed second:
  * every `<x>_say` key (chip_say, stamp_say, pulse_say, logo_say, leak_say) -> beat-relative seconds,
    snapped to the transcript word the voice says it on
  * the spoken-order emphasis events of each scene (bars, counter rows, step frames, stack blocks, gauge ticks)
  * every logo: real file, optical size by role (sqrt(w*h) = 160 hero / 112 secondary), the slot of the data
    element it names (lead / header / left-of), the lead-column width and the header heights that make room
  * the staged `public/` folder Remotion serves (VO, background photos, logos, SFX, fonts, brand bug, grain)

Usage
  python scripts/build_film.py --spec spec.json --beats beats.resolved.json --out DIR
        [--transcript transcript.json] [--captions skill_captions.json]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

import paths

SKILL = Path(__file__).resolve().parent.parent

# --- geometry enforced on 1080x1920 ------------------------------------------
SAFE = {"left": 120, "top": 288, "right": 780, "bottom": 1248}

# --- the palette (mirrors remotion/src/lib/palette.ts) -----------------------
YELLOW = "#FFED00"
RED = "#FF4A4A"
MINT = "#00E08F"
AMBER = "#FFB020"
BLUE = "#5B8CFF"
VIOLET = "#B57BFF"
ACCENT = {"black": YELLOW, "red": RED, "mint": MINT, "amber": AMBER, "blue": BLUE, "violet": VIOLET}
THEME_NAMES = ("broadcast", "terminal", "poster", "harvest")
SCENE_TYPES = ("hook", "bars", "counter", "quote", "step", "gauge", "prob", "stack", "closer")
#: The shot grammar: what the beat is visually, independent of what its data is.
TREATMENT_NAMES = ("chart-led", "type-led", "photo-led")
#: Arrangements inside a scene type. A type with one arrangement is why every film looks alike.
VARIANTS = {
    "bars": ("rows", "columns", "lollipop"),
    "counter": ("rows", "hero", "split"),
}

BG_TINT = 0.70   # black over the photo: text and graphics must stay readable
VO_MIN, VO_MAX, VO_MAX_NO_OUTRO = 61.0, 81.0, 89.0

WORDS: list[dict] = []          # transcript words, set by main()
EMPHASIS_LOG: list[dict] = []   # written to emphasis.json for qc.py

# --- logo anchoring: every data logo sits in a fixed slot of the element it names ----
# Two layouts (spec "logo_layout"; see references/look.md, "Logo anchoring").
# "hero" (default): the logo is the anchor of its card, at hero size.
#   lead     a step frame: a left column of the frame, centred on the whole frame; every frame of the
#            beat is indented by the same column, so text and logos form two aligned columns.
#   header   a counter row, the stack or the quote card: the logo heads the card, its left edge on the
#            card's left edge, `gap` px above the card's first line; rows below move down to make room.
#   left-of  a stat chip: right edge `gap` px left of the chip, centred on it (secondary).
# "line" (older cuts): small marks on the label line (row-end / below).
# Every logo of a role has the same optical size: sqrt(width x height) of its box is LOGO_ROLE_SIZE[role].
LOGO_ROLE_SIZE = {"hero": 160, "secondary": 112, "row": 92, "attribution": 92, "chip": 64}
LOGO_ROLE_MIN = {"hero": 150, "secondary": 100}     # qc.py logos floor per role (optical px)
LOGO_SLOT_GAP = {"left-of": 16, "below": 20, "row-end": 0, "lead": 24, "header": 18}
STEP_W = 594
VAL_EM = 0.64
LOGO_ROW_INSET = {"stack": 24}
STEP_LAB_LH = 34
COUNTER_LAB_LH = 36
LOGO_POS = {"hook": (126, 468), "step": (600, 446)}
LOGO_DEFAULT_POS = (126, 942)
BRAND_LOGO = "assets/brand/the_rollup_logo_white_dropshadow.png"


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


def _logo_aspect(path: Path) -> float | None:
    """width / height of a logo file: SVG width/height or viewBox, PNG IHDR."""
    try:
        p = Path(path)
        if p.suffix.lower() == ".svg":
            head = p.read_text(encoding="utf-8", errors="ignore")[:6000]
            tag = (re.search(r"<svg\b[^>]*>", head, re.S) or [""])[0] if re.search(r"<svg\b[^>]*>", head, re.S) else ""
            num = lambda k: re.search(rf'\s{k}="\s*([\d.]+)', tag)
            vb = re.search(r'viewBox="\s*[-\d.]+[ ,]+[-\d.]+[ ,]+([\d.]+)[ ,]+([\d.]+)', tag)
            if vb:
                return float(vb.group(1)) / float(vb.group(2))
            w, h = num("width"), num("height")
            if w and h:
                return float(w.group(1)) / float(h.group(1))
        elif p.suffix.lower() == ".png":
            b = p.read_bytes()[:32]
            w, h = int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
            return w / h if h else None
    except Exception:
        return None
    return None


def logo_box(path: Path, role: str) -> tuple[int, int]:
    """Optical size normalisation: equal area per role, aspect from the file."""
    a = _logo_aspect(path) or 3.0
    side = LOGO_ROLE_SIZE.get(role, 92)
    return round(side * a ** 0.5), round(side / a ** 0.5)


def logo_anchor(scene: dict, say: str | None, row=None) -> dict | None:
    """The data element a logo belongs to, by scene type. `row` (spec logo_row) picks a
    row explicitly; otherwise the row whose spoken word matches the logo's word."""
    t = scene.get("type")
    norm = lambda w: str(w or "").lower().strip(".,?!:;")
    def pick(says):
        if row is not None:
            return int(row)
        for i, w in enumerate(says):
            if w and say and norm(w) == norm(say):
                return i
        return 0
    if scene.get("_logo_layout", "hero") == "hero":
        if t == "step":
            i = pick([f.get("say") for f in scene.get("frames", [])])
            return {"anchor": f"#step{i}", "host": f"step{i}", "slot": "lead", "role": "hero",
                    "col": scene.get("_lead_col", 0)}
        if t == "counter":
            i = pick([r.get("say") for r in scene.get("items", [])])
            return {"anchor": f"#crow{i} .clab", "host": f"crow{i}", "slot": "header", "role": "hero"}
        if t == "stack":
            return {"anchor": "#stackwrap", "host": "stackwrap", "slot": "header", "role": "hero", "flow": True}
        if t == "quote":
            return {"anchor": "#qwrap", "host": "qwrap", "slot": "header", "role": "hero", "flow": True,
                    "gap": 48}   # the quote mark glyph rises above its own box
        if t == "hook":
            return {"anchor": "#hook-chip", "host": "hook-chip", "slot": "left-of", "role": "secondary"}
        return None
    if t == "step":
        i = pick([f.get("say") for f in scene.get("frames", [])])
        return {"anchor": f"#step{i} .steplab", "host": f"step{i}", "slot": "row-end", "role": "row", "lab_h": STEP_LAB_LH}
    if t == "counter":
        i = pick([r.get("say") for r in scene.get("items", [])])
        return {"anchor": f"#crow{i} .clab", "host": f"crow{i}", "slot": "row-end", "role": "row", "lab_h": COUNTER_LAB_LH}
    if t == "stack":
        i = pick(scene.get("block_say") or [])
        return {"anchor": f"#sb{i}", "host": f"sb{i}", "slot": "row-end", "role": "row",
                "inset": LOGO_ROW_INSET["stack"], "lab_h": None}
    if t == "quote":
        return {"anchor": "#qcredit", "host": "qcredit", "slot": "below", "role": "attribution"}
    if t == "hook":
        return {"anchor": "#hook-chip", "host": "hook-chip", "slot": "left-of", "role": "chip"}
    return None


def plan_logos(scene: dict, project_root=None) -> None:
    """Hero layout: before the builder runs, size every anchored logo and reserve its room
    (the lead column width for step frames, the header height above counter rows)."""
    if scene.get("_logo_layout", "hero") != "hero":
        return
    entries = [(scene.get("logo"), scene.get("logo_say"), scene.get("logo_row"), scene.get("logo_chip"))]
    entries += [(lg.get("logo"), lg.get("logo_say"), lg.get("logo_row"), lg.get("logo_chip"))
                for lg in scene.get("logos") or []]
    lead, hdr = 0, {}
    for path, say, row, chip in entries:
        if not path:
            continue
        cand = Path(path)
        if project_root and not cand.is_absolute():
            cand = Path(project_root) / cand
        if not cand.exists():
            continue
        anc = logo_anchor(scene, say, row)
        if not anc:
            continue
        if chip is None:
            chip = not bool(_logo_on_dark(path))
        w, h = logo_box(cand, anc["role"])
        bw, bh = (w + 40, h + 28) if chip else (w, h)
        if anc["slot"] == "lead":
            lead = max(lead, bw)
        elif anc["slot"] == "header" and not anc.get("flow"):
            i = int(re.search(r"\d+", anc["host"]).group())
            hdr[i] = max(hdr.get(i, 0), bh + LOGO_SLOT_GAP["header"])
    if lead:
        scene["_lead_col"] = lead
    if hdr:
        scene["_logo_hdr"] = hdr


# ---------------------------------------------------------------------------
# resolving the voice's clock
# ---------------------------------------------------------------------------

def anchor_scene_times(scene: dict, beat: dict) -> dict:
    """Resolve `<x>_say` keys (chip_say, stamp_say, pulse_say, logo_say) into `<x>_at` seconds
    from the transcript, so no highlight ever sits on a typed second."""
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
        scene[f"_{key}_tagged"] = True
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": key, "say": say, "status": "ok",
                             "word": w["id"], "text": w["text"], "t": at,
                             "abs_t": round(beat["start"] + at, 3)})
    return scene


def resolve_emphasis(scene: dict, beat: dict) -> tuple[list[dict], list[str]]:
    """Spoken-order emphasis events of a scene: [{sel, at}] sorted by spoken order, plus the
    selectors that are never spoken. A selector is an element id the React scene components use
    ("bar0", "crow1", "step2", "sb1", "gtick0", "gvalue")."""
    ev, unspoken = [], []
    for sel, say in emphasis_items(scene):
        ids = [re.sub(r"^#", "", s.strip().split(" ")[0]) for s in sel.split(",") if s.strip()]
        ids = [i for i in ids if i and i != "gmarker"]
        if say is None:
            unspoken += ids
            continue
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "unanchored"})
            unspoken += ids
            continue
        for i in ids:
            ev.append((at, int(str(w["id"]).lstrip("w") or 0), i))
        EMPHASIS_LOG.append({"beat": scene["beat"], "sel": sel, "say": say, "status": "ok",
                             "word": w["id"], "text": w["text"], "t": at,
                             "abs_t": round(beat["start"] + at, 3)})
    ev.sort(key=lambda e: (e[0], e[1]))
    return [{"sel": i, "at": at} for at, _, i in ev], unspoken


def resolve_leaks(scene: dict, beat: dict) -> list[dict]:
    """Light leaks (v5): `leak_say` (word or list of words), `leak: true` (on entry); a closer gets one warm leak."""
    out = []
    says = scene.get("leak_say")
    says = [says] if isinstance(says, str) else (says or [])
    hues = scene.get("leak_hue") or [20, 335, 0]
    for k, say in enumerate(says):
        w, at = find_word(say, beat)
        if w is None:
            EMPHASIS_LOG.append({"beat": scene["beat"], "sel": f"leak{k}", "say": say, "status": "unanchored"})
            continue
        out.append({"at": at, "seed": 5 + 6 * k, "hue": hues[k % len(hues)]})
    if scene.get("leak") is True:
        out.append({"at": 0.05, "seed": 11, "hue": hues[0]})
    if scene.get("type") == "closer" and not out:
        out.append({"at": float(scene.get("brand_at", 0.6)), "seed": 23, "hue": 20})
    return out[:3]


def first_word_at(beat: dict) -> float | None:
    fw = next((w for w in WORDS if beat["start"] - 0.01 <= w["start"] < beat["end"]), None)
    return None if fw is None else round(max(fw["start"] - beat["start"], 0.0), 3)


# ---------------------------------------------------------------------------
# staging: everything the render reads lives in <out>/public
# ---------------------------------------------------------------------------

class Stage:
    """Copies each referenced file into <out>/public and hands back the public-relative path."""

    def __init__(self, project: Path, out: Path):
        self.project = project
        self.pub = paths.out(out, "film").parent / "public"
        self.pub.mkdir(parents=True, exist_ok=True)
        self.missing: list[str] = []
        self.done: dict[str, str] = {}

    @staticmethod
    def rel(path: str) -> str:
        p = str(path).replace("\\", "/")
        return p[len("assets/"):] if p.startswith("assets/") else p

    def find(self, path: str, kinds: tuple[str, ...]) -> Path | None:
        cands = [self.project / path, Path(path)]
        base = Path(path).name
        for k in kinds:
            cands.append(SKILL / k / base)
        for c in cands:
            try:
                if c.is_file():
                    return c
            except OSError:
                pass
        return None

    def put(self, path: str | None, kinds: tuple[str, ...] = ()) -> tuple[str | None, Path | None]:
        if not path:
            return None, None
        if path in self.done:
            return self.done[path], (self.pub / self.done[path])
        src = self.find(path, kinds)
        if src is None:
            self.missing.append(path)
            return None, None
        rel = self.rel(path)
        if Path(path).is_absolute():
            rel = f"ext/{src.name}"
        dst = self.pub / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        self.done[path] = rel.replace("\\", "/")
        return self.done[path], src

    def skill_asset(self, rel: str) -> str:
        src = SKILL / "assets" / rel
        if not src.is_file():
            raise SystemExit(f"build_film: skill asset missing: {src}")
        dst = self.pub / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists() or dst.stat().st_size != src.stat().st_size:
            shutil.copy2(src, dst)
        return rel


def plan_scene_logos(scene: dict, beat: dict, stage: Stage) -> list[dict]:
    """The scene's marks as LogoPlan dicts (see remotion/src/lib/types.ts). Sizes and slots follow
    references/look.md; the React side only places them."""
    entries = []
    if scene.get("logo") or scene.get("logo_label"):
        entries.append({"id": "logo", "logo": scene.get("logo"), "label": scene.get("logo_label", ""),
                        "say": scene.get("logo_say"), "row": scene.get("logo_row"), "chip": scene.get("logo_chip"),
                        "h": scene.get("logo_h"), "pos": scene.get("logo_pos"), "at": scene.get("logo_at"),
                        "tagged": bool(scene.get("_logo_tagged")), "main": True})
    for j, lg in enumerate(scene.get("logos") or [], start=2):
        entries.append({"id": f"logo{j}", "logo": lg.get("logo"), "label": lg.get("logo_label", ""),
                        "say": lg.get("logo_say"), "row": lg.get("logo_row"), "chip": lg.get("logo_chip"),
                        "h": lg.get("logo_h"), "pos": lg.get("logo_pos"), "at": lg.get("logo_at"),
                        "tagged": False, "main": False})
    plans = []
    for e in entries:
        pub, src = stage.put(e["logo"], ("logos/svg", "logos/png", "logos/photos")) if e["logo"] else (None, None)
        at, tagged = e["at"], e["tagged"]
        if not e["main"] and e["say"]:
            w, t = find_word(e["say"], beat)
            if w is None:
                EMPHASIS_LOG.append({"beat": scene["beat"], "sel": e["id"], "say": e["say"], "status": "unanchored"})
            else:
                at, tagged = t, True
                EMPHASIS_LOG.append({"beat": scene["beat"], "sel": e["id"], "say": e["say"], "status": "ok",
                                     "word": w["id"], "text": w["text"], "t": t, "abs_t": round(beat["start"] + t, 3)})
        at = float(at if at is not None else (0.30 if e["main"] else 0.4))
        pos = e["pos"] or LOGO_POS.get(scene.get("type"), LOGO_DEFAULT_POS)
        base = {"id": e["id"], "label": e["label"] or "", "at": at, "tagged": bool(tagged),
                "gap": 0, "inset": 0, "col": 0, "flow": False, "lab_h": None}
        if src is None:
            plans.append({**base, "src": None, "w": 0, "h": 0, "chip": False, "slot": "free", "role": "chip",
                          "host": "", "free": {"left": int(pos[0]), "top": int(pos[1])}})
            continue
        chip = e["chip"]
        if chip is None:
            chip = not bool(_logo_on_dark(e["logo"]))
        anc = logo_anchor(scene, e["say"], e["row"])
        if anc:
            w, h = logo_box(src, anc["role"])
            plans.append({**base, "src": pub, "w": w, "h": h, "chip": bool(chip), "slot": anc["slot"],
                          "role": anc["role"], "host": anc["host"],
                          "gap": anc.get("gap", LOGO_SLOT_GAP.get(anc["slot"], 0)),
                          "inset": anc.get("inset", 0), "col": anc.get("col", 0),
                          "flow": bool(anc.get("flow")), "lab_h": anc.get("lab_h")})
        else:
            asp = _logo_aspect(src) or 3.0
            hh = int(e["h"] or (46 if chip else 52))
            plans.append({**base, "src": pub, "w": round(hh * asp), "h": hh, "chip": bool(chip), "slot": "free",
                          "role": "chip", "host": "", "free": {"left": int(pos[0]), "top": int(pos[1])}})
    return plans


def build_scene(scene: dict, beat: dict, spec: dict, stage: Stage) -> dict:
    t = scene["type"]
    if t not in SCENE_TYPES:
        raise SystemExit(f"build_film: unknown scene type '{t}' for beat {scene['beat']} (have: {', '.join(SCENE_TYPES)})")
    treat = scene.get("treatment")
    if treat is not None and treat not in TREATMENT_NAMES:
        raise SystemExit(f"build_film: unknown treatment '{treat}' for beat {scene['beat']} "
                         f"(have: {', '.join(TREATMENT_NAMES)})")
    effective = treat or spec.get("default_treatment", "chart-led")
    if effective == "photo-led" and not scene.get("bg"):
        # the photo IS the beat; without one the frame renders nearly empty
        raise SystemExit(f"build_film: beat {scene['beat']} is photo-led but has no bg "
                         f"(photo-led needs a background photo, or use chart-led/type-led)")
    if effective == "photo-led" and t == "hook":
        # the triple hook needs its visual on frame 0, and photo-led withholds exactly that
        raise SystemExit(f"build_film: beat {scene['beat']} is a hook and cannot be photo-led "
                         f"(the visual hook is the chart; use chart-led or type-led)")
    variant = scene.get("variant")
    if variant is not None:
        allowed = VARIANTS.get(t)
        if not allowed:
            raise SystemExit(f"build_film: scene type '{t}' has no variants; drop variant "
                             f"'{variant}' from beat {scene['beat']}")
        if variant not in allowed:
            raise SystemExit(f"build_film: unknown variant '{variant}' for {t} on beat {scene['beat']} "
                             f"(have: {', '.join(allowed)})")
        if t == "counter" and variant == "split" and len(scene.get("items") or []) != 2:
            raise SystemExit(f"build_film: counter variant 'split' needs exactly 2 items "
                             f"(beat {scene['beat']} has {len(scene.get('items') or [])})")
    ground = scene.get("ground", "black")
    accent = scene.get("accent") or ACCENT.get(ground, YELLOW)
    scene = anchor_scene_times(scene, beat)
    scene["accent"] = accent
    scene["_logo_layout"] = spec.get("logo_layout", "hero")
    plan_logos(scene, stage.project)           # reserves the lead column / header heights
    if t == "hook" and len(scene.get("points", [])) < 2:
        raise SystemExit("build_film: hook needs at least 2 points")
    if t == "bars" and len(scene["rows"]) > 4:
        raise SystemExit("build_film: four bars is the readable maximum")
    emph, unspoken = resolve_emphasis(scene, beat)
    out = {k: v for k, v in scene.items() if not k.startswith("_")}
    out.update({
        "beat": scene["beat"], "type": t, "accent": accent,
        "start": float(beat["start"]), "end": float(beat["end"]), "duration": float(beat["duration"]),
        "text": scene["text"] if "text" in scene else (beat.get("text") or ""),
        "first_word_at": first_word_at(beat),
        "emph": emph, "unspoken": unspoken,
        "logos": plan_scene_logos(scene, beat, stage),
        "leaks": resolve_leaks(scene, beat),
    })
    if scene.get("_lead_col"):
        out["lead_col"] = scene["_lead_col"]
    if scene.get("_logo_hdr"):
        out["logo_hdr"] = {str(k): v for k, v in scene["_logo_hdr"].items()}
    bg_pub, _ = stage.put(scene.get("bg"), ("backgrounds",))
    if scene.get("bg") and bg_pub is None:
        raise SystemExit(f"build_film: background {scene['bg']!r} for beat {scene['beat']} not found "
                         f"(copy it from <skill>/backgrounds into the project's assets/bg/)")
    out["bg"] = bg_pub
    if t == "closer":
        lp, _ = stage.put(scene.get("brand_logo", BRAND_LOGO), ("assets/brand",))
        out["brand_logo"] = lp or stage.skill_asset("brand/the_rollup_logo_white_dropshadow.png")
    # person-quote: the cut-out portrait is staged when present. Absent, the card still
    # renders (kicker + attribution + quote + pill) and the beat is reported without a face.
    if scene.get("portrait"):
        pp, _ = stage.put(scene["portrait"], ("assets/portraits",))
        if pp:
            out["portrait"] = pp
    if scene.get("mark"):
        mp, _ = stage.put(scene["mark"], ("assets/logos",))
        if mp:
            out["mark"] = mp
    return out


def main() -> int:
    ap = argparse.ArgumentParser(prog="build_film.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spec", required=True)
    ap.add_argument("--beats", required=True)
    ap.add_argument("--out", required=True, help="the project folder (film.json and public/ are written here)")
    ap.add_argument("--transcript", default=None, help="word timings (default: transcript.json next to the spec)")
    ap.add_argument("--captions", default=None, help="skill_captions.json (default: next to the spec)")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    project = paths.project_of(spec_path)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    tpath = Path(args.transcript) if args.transcript else paths.p(project, "words")
    if tpath.exists():
        tw = json.loads(tpath.read_text(encoding="utf-8"))
        tw = tw.get("words", tw) if isinstance(tw, dict) else tw
        WORDS[:] = [{"id": w.get("id", f"w{i}"), "text": w.get("text", w.get("word", "")),
                     "start": float(w["start"]), "end": float(w["end"])} for i, w in enumerate(tw)]
    else:
        print(f"build_film: WARNING no transcript at {tpath}; emphasis and logos cannot be anchored")
    cpath = Path(args.captions) if args.captions else paths.p(project, "captions")
    if not cpath.exists():
        raise SystemExit(f"build_film: {cpath} missing; run captions.py first")
    captions = json.loads(cpath.read_text(encoding="utf-8"))

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    bdata = json.loads(Path(args.beats).read_text(encoding="utf-8"))
    # the voice's loudness curve (scripts/audio_analysis.py); optional, the film still builds
    energy = paths.load(project, "energy", None)
    if not energy:
        print("build_film: WARNING no audio-envelope.json; the picture will not react to the voice "
              "(run scripts/audio_analysis.py)")
    theme = spec.get("theme", "broadcast")
    if theme not in THEME_NAMES:
        raise SystemExit(f"build_film: unknown theme '{theme}' (have: {', '.join(THEME_NAMES)})")
    default_treatment = spec.get("default_treatment", "chart-led")
    if default_treatment not in TREATMENT_NAMES:
        raise SystemExit(f"build_film: unknown default_treatment '{default_treatment}' "
                         f"(have: {', '.join(TREATMENT_NAMES)})")
    ending = spec.get("ending", "designed")
    stage = Stage(project, out)
    fonts = ["Barlow-ExtraBold.ttf", "Barlow-Black.ttf", "Barlow-Bold.ttf", "Inter-var.ttf", "BarlowCondensed-Bold.ttf"]
    for f in fonts:
        stage.skill_asset(f"fonts/{f}")
    stage.skill_asset("fx/grain.png")

    beats_by_id = {b["id"]: b for b in bdata["beats"]}
    scenes = []
    for s in spec["scenes"]:
        if s["beat"] not in beats_by_id:
            raise SystemExit(f"build_film: beat '{s['beat']}' is not in {args.beats}")
        scenes.append(build_scene(s, beats_by_id[s["beat"]], spec, stage))

    vo_pub, _ = stage.put(spec.get("vo", "assets/vo.mp3"))
    if vo_pub is None:
        raise SystemExit(f"build_film: the voiceover {spec.get('vo')!r} was not found")
    brand = dict(spec.get("brand") or {})
    brand_logo, _ = stage.put(brand.get("logo", BRAND_LOGO), ("assets/brand",))
    sfx = []
    for h in spec.get("sfx", []):
        p, _ = stage.put(h["src"], ("assets/sfx",))
        if p is None:
            raise SystemExit(f"build_film: sound effect {h['src']!r} not found")
        sfx.append({"at": float(h["at"]), "src": p, "duration": float(h.get("duration", 1.0)),
                    "volume": float(h.get("volume", 0.6))})
    has_disc = bool(spec.get("disclaimer"))
    music_pub = None
    if spec.get("music"):
        music_pub, _ = stage.put(spec["music"], ("assets/audio", "music"))
        if music_pub is None:
            raise SystemExit(f"build_film: music {spec['music']!r} not found "
                             f"(put it in the project, or in <skill>/assets/audio/)")
    tr = spec.get("transition") or {}
    per = {s["beat"]: s["transition"] for s in spec["scenes"] if s.get("transition")}
    per.setdefault(next((s["beat"] for s in spec["scenes"] if s["type"] == "closer"), "_"), "clockWipe")
    film = {
        "id": spec["id"], "fps": int(bdata["fps"]), "width": int(spec.get("width", 1080)), "height": int(spec.get("height", 1920)),
        "total": float(bdata["vo_total"]), "vo_total": float(bdata["vo_total"]),
        "vo": vo_pub, "vo_duration": float(bdata.get("media_duration") or bdata["vo_total"]),
        "vo_limit": [VO_MIN, VO_MAX_NO_OUTRO if ending == "none" else VO_MAX],
        "ending": ending, "theme": theme, "default_treatment": default_treatment,
        "brand": {"logo": brand_logo or stage.skill_asset("brand/the_rollup_logo_white_dropshadow.png"),
                  "top": int(brand.get("top", 214)), "right": int(brand.get("right", 96)), "width": int(brand.get("width", 280))},
        "disclaimer": spec.get("disclaimer"),
        "disclaimer_center": bool(spec.get("disclaimer_center", False)),
        "disclaimer_top": int(spec.get("disclaimer_top", 1216)), "disclaimer_left": int(spec.get("disclaimer_left", 120)),
        "caption_top": int(spec.get("caption_top", 1100 if has_disc else 1116)),
        "caption_height": int(spec.get("caption_height", 112 if has_disc else 124)),
        "emphasis": spec.get("emphasis", "highlight") if isinstance(spec.get("emphasis", "highlight"), str) else "highlight",
        "highlight_strength": spec.get("highlight_strength", "subtle"),
        "bg_tint": float(spec.get("bg_tint", BG_TINT)),
        "text_scale": float(spec.get("text_scale", 1.0)),
        "transition": {"frames": int(tr.get("frames", 12)), "kind": tr.get("kind", "slide"), "per": per},
        "ticker": spec.get("ticker"),
        "energy": energy,
        "music": music_pub,
        "music_gain": float(spec.get("music_gain", 0.14)),
        "music_duck": float(spec.get("music_duck", 0.45)),
        "scenes": scenes, "sfx": sfx, "captions": captions,
    }
    film_path = paths.out(out, "film")
    film_path.parent.mkdir(parents=True, exist_ok=True)
    film_path.write_text(json.dumps(film, indent=1) + "\n", encoding="utf-8")
    plan = {"id": spec["id"], "fps": film["fps"], "vo_total": film["vo_total"], "total": bdata["total"],
            "scenes": [{"beat": s["beat"], "type": s["type"], "start": s["start"], "duration": s["duration"]} for s in scenes]}
    shots_path = paths.out(out, "shots")
    shots_path.parent.mkdir(parents=True, exist_ok=True)
    shots_path.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    emph_path = paths.out(out, "emphasis")
    emph_path.parent.mkdir(parents=True, exist_ok=True)
    emph_path.write_text(json.dumps({"events": EMPHASIS_LOG}, indent=2) + "\n", encoding="utf-8")
    bad = [e for e in EMPHASIS_LOG if e["status"] != "ok"]
    print(f"emphasis: {len(EMPHASIS_LOG) - len(bad)} anchored, {len(bad)} unanchored"
          + "".join(f"\n  UNANCHORED {e['beat']} {e['sel']} say={e['say']!r}" for e in bad))
    for m in sorted(set(stage.missing)):
        print(f"build_film: WARNING file not found: {m}")
    print(f"wrote film.json ({len(scenes)} scenes) + public/ -> {out}")
    print(f"total {film['total']}s ({int(round(film['total'] * film['fps']))} frames), theme {theme}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

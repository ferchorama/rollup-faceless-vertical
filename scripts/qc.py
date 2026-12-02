#!/usr/bin/env python3
"""
qc.py — the QC workflow, as gates you run instead of opinions you hold.

The stages, cheapest first. Each one catches a class of defect the next cannot, and
each one is a number, not a feeling.

  static    the project files: timings, counters, captions, spec integrity
  build     tsc + film.json integrity (the Remotion template compiles, the film builds)
  overlap   dense element-box audit: text/logo/caption/caret/brand-bug collisions, safe zone
  frames    decoded stills: safe rect, caption sync, hook completeness, loop seam
  delivery  the encoded file: specs, loudness, energy, duration arithmetic

Usage
  python scripts/qc.py all       --project DIR [--video FILE] [--report qc.json]
  python scripts/qc.py static    --project DIR
  python scripts/qc.py build     --project DIR
  python scripts/qc.py overlap   --project DIR
  python scripts/qc.py frames    --project DIR --video FILE
  python scripts/qc.py delivery  --project DIR --video FILE

Exit code 0 only when every gate passes. `--report` writes the full JSON, which is
the artefact that goes with a delivery; the console table is the summary.

Severity
  FAIL   ships a broken or dishonest film; must be fixed
  WARN   a judgement call; record the decision in the report
  INFO   a measurement worth keeping
"""
from __future__ import annotations
import tooling
import paths
import formats
import history
import plan as plan_mod
import cache
tooling.activate()
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

# --- the contract this project holds itself to -------------------------------
W, H, FPS = 1080, 1920, 30
SAFE = {"left": 120, "top": 288, "right": 780, "bottom": 1248}
CAPTION_BAND = {"top": 1116, "bottom": 1240}
BRAND = {"width": 280, "top": 214, "right": 96}
BRAND_MIN_WIDTH = 270   # 2026-11-25: 170 px read too small; ~1.65x
CAPTION_MIN_SIZE = 72   # 2026-11-25: 54 px read too small on a phone; default is 76
OUTRO_S = 7.018
VO_MIN, VO_MAX, TOTAL_MAX = 61.0, 81.0, 90.0
VO_MAX_NO_OUTRO = 89.0   # "ending": "none": the VO is the whole film
LOUD_MIN, LOUD_MAX, TRUE_PEAK_MAX = -16.5, -13.5, -0.9
MOTION_MIN, COLOUR_MIN = 1.4, 2.0

ENV = dict(os.environ, REMOTION_TELEMETRY="0")
# REMOTION is resolved lazily: `qc.py static`/`emphasis`/`timing` read project files and
# must work on a machine where the renderer was never installed. Only the stages that
# actually render ask for it.


# ---------------------------------------------------------------------------
# plumbing
# ---------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.rows = []

    def add(self, stage, name, severity, detail=""):
        self.rows.append({"stage": stage, "gate": name,
                          "severity": severity, "detail": str(detail)})

    def fails(self):
        return [r for r in self.rows if r["severity"] == "FAIL"]

    def warns(self):
        return [r for r in self.rows if r["severity"] == "WARN"]

    def emit(self, path: Path | None, meta: dict) -> int:
        width_gate = max(len(r["gate"]) for r in self.rows) if self.rows else 10
        print(f"\n{'stage':9} {'gate':{width_gate}} sev   detail")
        for r in self.rows:
            print(f"{r['stage']:9} {r['gate']:{width_gate}} {r['severity']:5} {r['detail'][:90]}")
        n_f, n_w = len(self.fails()), len(self.warns())
        print(f"\n{n_f} FAIL   {n_w} WARN   {len(self.rows)} checks")
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"meta": meta, "rows": self.rows,
                                        "fails": n_f, "warns": n_w}, indent=2) + "\n",
                            encoding="utf-8")
            print(f"report: {path}")
        return 1 if n_f else 0


def sh(cmd, cwd=None):
    """Run a command. npx is a .cmd shim on Windows, so it needs a shell there and the
    whole command has to arrive as one string."""
    first = str(cmd[0]).lower() if cmd else ""
    use_shell = os.name == "nt" and first in ("npx", "npx.cmd")
    argv = (subprocess.list2cmdline([str(c) for c in cmd]) if use_shell
            else [str(c) for c in cmd])
    return subprocess.run(argv, cwd=str(cwd) if cwd else None, shell=use_shell,
                          capture_output=True, text=True, env=ENV, errors="replace")


def ffprobe(path) -> dict:
    r = sh(["ffprobe", "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,nb_frames",
            "-show_entries", "format=duration,size", "-of", "json", path])
    return json.loads(r.stdout) if r.stdout else {}


def stream(info, kind):
    return next((s for s in info.get("streams", []) if s.get("codec_type") == kind), {})


def load_json(p: Path, default=None):
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# stage 1: static
# ---------------------------------------------------------------------------

def stage_static(rep: Report, project: Path):
    S = "static"
    beats = load_json(paths.p(project, "beats"))
    spec = load_json(paths.p(project, "spec"))
    caps = load_json(project / "caption-groups.json")
    transcript = load_json(paths.p(project, "words"))

    if not beats:
        rep.add(S, "beats", "FAIL", f"missing {paths.p(project, 'beats').name}; run beats.py")
        return
    if not spec or not (spec.get("scenes") or []):
        cuts = sorted(p.name for p in (project / "4-cuts").iterdir() if p.is_dir()) if (project / "4-cuts").is_dir() else []
        choices = [c for c in cuts if c != "FINAL"]
        rep.add(S, "spec present", "FAIL",
                (f"no film settings at the project level: a multi-cut project has one spec per cut. "
                 f"Rename the cut you delivered to FINAL (one of: {', '.join(choices) or 'none'})"
                 if choices else "no film settings; write plan.json + spec.json"))
        return

    # --- duration arithmetic ---
    vo_total = float(beats.get("vo_total", 0))
    vo_end = float(beats.get("vo_end", 0))
    media = beats.get("media_duration")
    total = float(beats.get("total", 0))

    # ending is optional: "designed" (outro/end scene appended) or "none"
    # (the film stops 0.3-0.5 s after the last VO word, audio faded, no outro)
    ending = (load_json(paths.p(project, "spec"), {}) or {}).get("ending", "designed")
    # The 81 s ceiling exists to leave room for the outro inside the 90 s window. With no
    # outro the voice may run to VO_MAX_NO_OUTRO, so the film still ends under 90 s.
    vo_max = VO_MAX_NO_OUTRO if ending == "none" else VO_MAX
    rep.add(S, f"vo in 61-{vo_max:.0f}s", "PASS" if VO_MIN <= vo_end <= vo_max else "FAIL",
            f"vo_end {vo_end:.2f}s" + (" (ending none)" if ending == "none" else ""))
    if ending == "none":
        tail = vo_total - vo_end
        rep.add(S, "ending none: tail 0.3-0.5s", "PASS" if 0.25 <= tail <= 0.6 else "FAIL",
                f"tail {tail:.2f}s after the last word, no outro")
        total = vo_total
        rep.add(S, "total under 90s", "PASS" if total < TOTAL_MAX else "FAIL", f"{total:.2f}s, no outro")
    else:
        rep.add(S, "total under 90s", "PASS" if total < TOTAL_MAX else "FAIL",
                f"{total:.2f}s with {OUTRO_S}s outro")
    if media:
        rep.add(S, "vo slot matches media", "PASS" if abs(vo_total - float(media)) <= 0.15 else "WARN",
                f"slot {vo_total:.2f}s vs file {float(media):.2f}s")

    # --- beats tile the VO with no gap and no overlap ---
    bs = beats.get("beats", [])
    gaps, overlaps = [], []
    for a, b in zip(bs, bs[1:]):
        d = round(b["start"] - a["end"], 3)
        if d > 0.02:
            gaps.append((a["id"], b["id"], d))
        elif d < -0.02:
            overlaps.append((a["id"], b["id"], d))
    rep.add(S, "beats tile the voice", "PASS" if not gaps and not overlaps else "FAIL",
            f"{len(bs)} beats, {len(gaps)} gaps, {len(overlaps)} overlaps")
    for g in gaps[:3]:
        rep.add(S, f"gap {g[0]}->{g[1]}", "FAIL", f"{g[2]}s")
    for o in overlaps[:3]:
        rep.add(S, f"overlap {o[0]}->{o[1]}", "FAIL", f"{o[2]}s")

    rep.add(S, "first beat starts at 0", "PASS" if bs and bs[0]["start"] == 0 else "FAIL",
            f"{bs[0]['start'] if bs else '?'}")

    # --- every beat in the spec has a resolved timing ---
    ids = {b["id"] for b in bs}
    spec_beats = [s["beat"] for s in spec.get("scenes", [])]
    missing = [b for b in spec_beats if b not in ids]
    rep.add(S, "spec beats resolved", "PASS" if not missing else "FAIL",
            f"{len(spec_beats)} scenes" + (f", missing {missing}" if missing else ""))

    # --- the loop frame is the last beat of the VO ---
    if bs and spec_beats:
        rep.add(S, "loop frame is last", "PASS" if spec_beats[-1] == bs[-1]["id"] else "FAIL",
                f"last scene {spec_beats[-1]}, last beat {bs[-1]['id']}")

    # --- captions ---
    if caps:
        groups = caps.get("groups", [])
        ends_open = [g["words"] for g in groups
                     if g["words"] and re.search(r"[,;:]$", g["words"][-1])]
        too_many = [g["words"] for g in groups if len(g["words"]) > 5]
        too_short = [g for g in groups if g["duration"] < 0.4]
        rep.add(S, "no page ends on a comma", "PASS" if not ends_open else "WARN",
                f"{len(ends_open)} of {len(groups)}" + (f": {ends_open[:2]}" if ends_open else ""))
        rep.add(S, "pages <=5 words", "PASS" if not too_many else "FAIL", f"{len(too_many)} pages")
        rep.add(S, "no flash frames", "PASS" if not too_short else "WARN",
                f"{len(too_short)} pages under 0.4s")
        if transcript:
            n_words = len(transcript) if isinstance(transcript, list) else 0
            rep.add(S, "caption words == transcript", "PASS" if n_words and caps.get("word_count") == n_words else "WARN",
                    f"captions {caps.get('word_count')} / transcript {n_words}")

    # --- counters: the animated string must equal the promised display ---
    counters_ok, counters_bad, counter_total = 0, [], 0
    for sc in spec.get("scenes", []):
        if sc.get("type") != "counter":
            continue
        for it in sc.get("items", []):
            counter_total += 1
            want = it.get("display_to") or it.get("value")
            if not want:
                continue
            dec = int(it.get("decimals", 0))
            rendered = it.get("prefix", "") + f"{float(it['to']):,.{dec}f}" + it.get("suffix", "")
            if rendered == want:
                counters_ok += 1
            else:
                counters_bad.append((it.get("label"), rendered, want))
    # Every counter item must be checkable: an item with no display string cannot be
    # verified, so it is reported rather than silently counted as a pass.
    unchecked = counter_total - counters_ok - len(counters_bad)
    sev = "FAIL" if counters_bad else ("WARN" if unchecked else "PASS")
    rep.add(S, "counter text == display", sev,
            f"{counters_ok}/{counter_total} verified"
            + (f", mismatched {counters_bad[:2]}" if counters_bad else "")
            + (f", {unchecked} with no display string" if unchecked else ""))

    # --- no provenance on screen: the user's standing rule is NO REFERENCES ---
    # Every chart beat used to be REQUIRED to carry a "source" string, which is how source
    # footnotes kept leaking into renders (a film can end up printing "2022: Nasdaq -56% ..."
    # under a chart to satisfy this gate). Provenance belongs in SOURCES.md, never on screen.
    with_source = [s["beat"] for s in spec.get("scenes", []) if s.get("source")]
    rep.add(S, "no source line on screen", "PASS" if not with_source else "FAIL",
            f"{len(with_source)} with a source: {with_source[:3]}" if with_source
            else "provenance stays in SOURCES.md")

    # --- sound design restraint ---
    sfx = spec.get("sfx", [])
    if sfx:
        dur = total or 84.0
        per = dur / max(len(sfx), 1)
        keys = [s.get("key") or s.get("src", "").split("/")[-1].replace(".wav", "") for s in sfx]
        from collections import Counter
        c = Counter(keys)
        repeat = {k: n for k, n in c.items() if n > 2}
        rep.add(S, "sfx density 8-20 (whoosh per transition)", "PASS" if 8 <= len(sfx) <= 20 else "WARN",
                f"{len(sfx)} in {dur:.0f}s = one every {per:.1f}s")
        rep.add(S, "no key used >2x", "PASS" if not repeat else "WARN", str(repeat or "ok"))
    else:
        rep.add(S, "sfx planned", "WARN", "no effects; deliberate silence?")

    # --- the voice must drive the picture, not just the clock --------------------
    energy = paths.load(project, "energy", None) or {}
    if energy:
        frames = int(energy.get("frames") or 0)
        st = energy.get("stats") or {}
        need = int(float(vo_total or total or 0) * float(energy.get("fps") or 30) * 0.98) or 1
        rep.add(S, "audio envelope covers the voice", "PASS" if frames >= need else "FAIL",
                f"{frames} frames vs {need} needed")
        rep.add(S, "audio envelope is dynamic", "PASS" if float(st.get("std") or 0) >= 0.02 else "WARN",
                f"std {float(st.get('std') or 0):.3f}, {int(st.get('onsets') or 0)} onsets")
    else:
        rep.add(S, "audio envelope present", "WARN",
                "no audio-envelope.json (run scripts/audio_analysis.py); "
                "the camera and glow cannot react to the voice")

    music = spec.get("music")
    gain = float(spec.get("music_gain", 0.14))
    duck = float(spec.get("music_duck", 0.45))
    if music:
        ok = gain <= 0.2 and 0 < duck < 1
        rep.add(S, "music bed sits under the voice", "PASS" if ok else "FAIL",
                f"gain {gain:.2f} (<=0.20), duck to {duck:.0%} while speaking")
    else:
        rep.add(S, "music bed", "INFO", "none (silence between words; deliberate?)")

    # --- the plan: was this film given a shape, or did it inherit the last one? ------
    plan_doc = paths.load(project, "plan", None) or {}
    fmt_name = str(plan_doc.get("format") or spec.get("format") or "")
    if fmt_name:
        rep.add(S, "format known", "PASS" if formats.get(fmt_name) else "FAIL", fmt_name)
        wb = formats.word_problems()
        rep.add(S, "format budgets fit 195-215 words", "PASS" if not wb else "FAIL",
                "; ".join(wb[:2]) if wb else f"{len(formats.names())} formats on the shelf")
    else:
        rep.add(S, "format declared", "WARN",
                "no format in spec or plan; the sections fall back to whatever the last film did")
    plan_problems = plan_mod.check(project, spec)
    rep.add(S, "plan complete and followed", "PASS" if not plan_problems else "FAIL",
            "; ".join(plan_problems[:2]) if plan_problems else f"{len(plan_doc.get('beats') or [])} sections")
    diff = str(plan_doc.get("different_from_last") or "").strip()
    rep.add(S, "plan says how it differs", "PASS" if len(diff) >= 12 else "FAIL",
            diff[:90] if diff else "empty: say what this film does that the last one did not")

    # --- cross-film variety: the gate the skill never had ---------------------------
    fp = history.fingerprint(spec, paths.load(project, "film", None), plan_doc)
    similarity, why = history.compare(fp)
    rep.add(S, f"differs from recent films (similarity < {history.FAIL_AT})",
            "PASS" if similarity < history.WARN_AT else "WARN" if similarity < history.FAIL_AT else "FAIL",
            f"{similarity:.2f}" + (("; " + why[0]) if why else ""))

    # --- theme declared and known ---
    theme = spec.get("theme", "broadcast")
    known = ("broadcast", "terminal", "poster", "harvest")
    rep.add(S, "theme known", "PASS" if theme in known else "FAIL", theme)

    # --- shot grammar: variety is a gate, not a hope ------------------------------
    # The complaint this exists to prevent: every film is the same scenes in the same
    # order with a new number in them. A variety gate turns that into a FAIL.
    from collections import Counter as _Counter

    def _longest_run(seq: list[str]) -> int:
        best = run = 0
        for i, v in enumerate(seq):
            run = run + 1 if i and v == seq[i - 1] else 1
            best = max(best, run)
        return best

    scenes = spec.get("scenes", []) or []
    treat_default = str(spec.get("default_treatment") or "chart-led")
    treats = [str(sc.get("treatment") or treat_default) for sc in scenes]
    types = [str(sc.get("type") or "") for sc in scenes]

    if len(scenes) >= 4:
        t_run = _longest_run(types)
        rep.add(S, "no 3 scenes of one type in a row", "PASS" if t_run <= 2 else "FAIL", f"longest run {t_run}")
        top_type, top_n = _Counter(types).most_common(1)[0]
        share = top_n / max(len(types), 1)
        rep.add(S, "no scene type over 55% of the film", "PASS" if share <= 0.55 else "FAIL",
                f"{top_type} {top_n}/{len(types)} = {share:.0%}")
        distinct = len(set(treats))
        top_treat, top_tn = _Counter(treats).most_common(1)[0]
        rep.add(S, "shot grammar varied (>=2 treatments)", "PASS" if distinct >= 2 else "FAIL",
                f"{distinct} of 3 used; {top_treat} {top_tn}/{len(treats)}")
        rep.add(S, "treatments repeat <=3 in a row", "PASS" if _longest_run(treats) <= 3 else "WARN",
                f"longest run {_longest_run(treats)}")

    hidden = [str(sc.get("beat")) for sc in scenes
              if str(sc.get("treatment") or treat_default) == "photo-led"
              and (sc.get("rows") or sc.get("items") or sc.get("points"))]
    rep.add(S, "photo-led beats carry no hidden data", "PASS" if not hidden else "WARN",
            (", ".join(hidden[:4]) + " (the graphic is withheld; keep the data out of the spec)") if hidden else "none")

    photo_led_no_bg = [str(sc.get("beat")) for sc in scenes
                       if str(sc.get("treatment") or treat_default) == "photo-led" and not sc.get("bg")]
    rep.add(S, "photo-led beats have a photograph", "PASS" if not photo_led_no_bg else "FAIL",
            ", ".join(photo_led_no_bg[:4]) + " (the photograph is the whole beat; without one the frame is empty)"
            if photo_led_no_bg else "all")

    # --- the triple hook holds the first three seconds ----------------------------
    # Frame 0 is the thumbnail, the loop target and the only frame every viewer sees. It
    # must carry all three hooks at full size: the text band, the spoken line, the visual.
    hook_scenes = [sc for sc in scenes if str(sc.get("type")) == "hook"]
    first = scenes[0] if scenes else {}
    rep.add(S, "first scene is the hook", "PASS" if str(first.get("type")) == "hook" else "FAIL",
            f"beat {first.get('beat')} is {first.get('type')}" if scenes else "no scenes")
    if beats_list := (beats.get("beats") or []):
        hold = float(beats_list[0].get("duration") or 0)
        rep.add(S, "the hook holds >= 3.0 s", "PASS" if hold >= 3.0 else "FAIL",
                f"first beat {hold:.2f}s (the triple hook needs the first three seconds)")
    hook_photo = [str(sc.get("beat")) for sc in hook_scenes
                  if str(sc.get("treatment") or treat_default) == "photo-led"]
    rep.add(S, "the hook keeps its visual (not photo-led)", "PASS" if not hook_photo else "FAIL",
            ", ".join(hook_photo) + " (photo-led withholds the chart, so the visual hook is missing)"
            if hook_photo else "chart shown on every hook")

    # --- arrangement variety: a type that always draws itself the same way -----------------
    # `bars` with one layout in a 19-beat film is the "same graphics every time" complaint.
    ARRANGEMENTS = {"bars": 3, "counter": 3}

    def _arr(sc: dict) -> str:
        return f"{sc.get('type')}:{sc.get('variant') or 'rows'}"

    arrs = [_arr(sc) for sc in scenes]
    if len(scenes) >= 4:
        a_run = _longest_run(arrs)
        rep.add(S, "no 3 beats share type + arrangement", "PASS" if a_run <= 2 else "FAIL",
                f"longest run {a_run}")
    for t in ("bars", "counter"):
        idx = [i for i, sc in enumerate(scenes) if str(sc.get("type")) == t]
        if len(idx) < 3:
            continue
        used = {arrs[i] for i in idx}
        rep.add(S, f"{t} beats use >=2 arrangements", "PASS" if len(used) >= 2 else "FAIL",
                f"{len(used)} of {ARRANGEMENTS[t]} across {len(idx)} beats: " + ", ".join(sorted(used)))

    # --- no faces, no claims about people as imagery ---
    imgs = []
    for sc in spec.get("scenes", []):
        imgs += [k for k in sc if k in ("photo", "image", "headshot")]
    rep.add(S, "no photographic subjects", "PASS" if not imgs else "WARN",
            "none" if not imgs else str(imgs[:3]))


# ---------------------------------------------------------------------------
# stage 2: build (tsc + film.json)
# ---------------------------------------------------------------------------

def stage_build(rep: Report, project: Path, use_cache: bool = True):
    """The Remotion template compiles (tsc) and film.json is complete.

    `tsc --noEmit` costs ~11 s and depends only on remotion/src + package.json + tsconfig, so a
    green result is cached under a hash of exactly those files (scripts/cache.py). Any edit
    invalidates it; `--no-cache` bypasses it."""
    S = "build"
    c = cache.Cache(project, use_cache)
    hit = c.get("tsc", project)
    if hit:
        rep.add(S, "tsc", "PASS", f"cached: remotion/ unchanged since {cache.Cache.when(hit)}")
    else:
        rdir = tooling.remotion_dir()
        tsc = rdir / "node_modules" / "typescript" / "bin" / "tsc"
        r = sh([tooling.node(), str(tsc), "--noEmit"], cwd=rdir)
        ok = r.returncode == 0
        rep.add(S, "tsc", "PASS" if ok else "FAIL", (r.stdout or r.stderr)[-200:] or "clean")
        if ok:
            c.put("tsc", project)
    film = load_json(paths.p(project, "film"))
    if not film:
        rep.add(S, "film.json", "FAIL", "missing; run build_film.py")
        return
    pub = paths.public_dir(project)
    miss = [p for p in [film["vo"], film["brand"]["logo"]] + [s["src"] for s in film["sfx"]]
            + [s.get("bg") for s in film["scenes"] if s.get("bg")] if not (pub / p).is_file()]
    rep.add(S, "staged assets", "PASS" if not miss else "FAIL", f"{len(miss)} missing {miss[:3]}")
    rep.add(S, "scenes", "PASS" if film["scenes"] else "FAIL", f"{len(film['scenes'])} scenes, theme {film['theme']}")


# ---------------------------------------------------------------------------
# stage 3: frames (decoded stills)
# ---------------------------------------------------------------------------

def stage_emphasis(rep: Report, project: Path):
    """Every dim, un-dim and highlight follows the dialogue.

    * build_film.py resolved every emphasis item / logo / leak to a transcript word (emphasis.json)
    * film.json scenes carry the resolved `emph` events (in spoken order) the React scenes draw
    * the highlight effect has no outline by construction (components/Emph.tsx)
    Also checks the background photo, food-photo, caption-size and brand-bug floors."""
    S = "emphasis"
    em = load_json(paths.p(project, "emphasis"), None)
    if em is None:
        rep.add(S, "emphasis.json present", "FAIL", "re-run build_film.py with a transcript")
    else:
        un = [e for e in em.get("events", []) if e.get("status") != "ok"]
        rep.add(S, "every highlight anchored to a word", "PASS" if not un else "FAIL",
                "; ".join(f"{e['beat']} {e['sel']} say={e['say']!r}" for e in un[:6]) or
                f"{len(em.get('events', []))} anchored")
    film = load_json(paths.p(project, "film"), {}) or {}
    bad = []
    for sc in film.get("scenes", []):
        ats = [e["at"] for e in sc.get("emph", [])]
        if ats != sorted(ats) or any(a < 0 or a > sc["duration"] for a in ats):
            bad.append(sc["beat"])
    rep.add(S, "highlights in spoken order", "PASS" if not bad else "FAIL", ", ".join(bad) or "monotonic per scene")
    rep.add(S, "emphasis mode", "PASS", f"{film.get('emphasis')} / {film.get('highlight_strength')}")
    _floors(rep, project, S)


def _floors(rep, project, S):
    # a real, topic-related, tinted background photo behind every beat (2026-11-25)
    spec0 = load_json(paths.p(project, "spec"), {}) or {}
    nobg = [sc["beat"] for sc in spec0.get("scenes", [])
            if not sc.get("bg") or not (project / sc["bg"]).exists()]
    rep.add(S, "background photo on every beat", "PASS" if not nobg else "FAIL",
            ", ".join(nobg[:6]) or f"{len(spec0.get('scenes', []))} beats")
    _bg_topic(rep, project, S, spec0)
    _bg_food(rep, project, S, spec0)
    cap = load_json(paths.p(project, "caption_cfg"), {}) or {}
    cs = float(cap.get("size", 0))
    rep.add(S, f"caption size >= {CAPTION_MIN_SIZE}px", "PASS" if cs >= CAPTION_MIN_SIZE else "FAIL", f"{cs:g}px")
    spec = load_json(paths.p(project, "spec"), {}) or {}
    bw = float((spec.get("brand") or {}).get("width", 0))
    rep.add(S, f"brand bug width >= {BRAND_MIN_WIDTH}px", "PASS" if bw >= BRAND_MIN_WIDTH else "FAIL", f"{bw:g}px")


FOOD_WORDS = ("turkey", "pie", "dinner", "table", "feast", "meal", "food", "pumpkin", "roast", "dish", "plate", "cake")


def _bg_food(rep, project, S, spec):
    """No food photos as backgrounds unless the user asked for them (spec "food_bg_ok": true).
    Flags a beat whose background file name or library tags name food."""
    man = load_json(Path(__file__).resolve().parent.parent / "backgrounds" / "manifest.json", {}) or {}
    tags = {Path(i.get("file", "")).name: " ".join(i.get("tags", [])) for i in man.get("images", [])}
    hits = []
    for sc in spec.get("scenes", []):
        name = Path(str(sc.get("bg", ""))).name
        hay = (name + " " + tags.get(name, "")).lower().replace("-", " ").replace("_", " ")
        if any(re.search(rf"\b{w}s?\b", hay) for w in FOOD_WORDS):
            hits.append(f"{sc['beat']} ({name})")
    ok = not hits or spec.get("food_bg_ok")
    rep.add(S, "no food photos as backgrounds", "PASS" if ok else "FAIL",
            (", ".join(hits[:6]) + (" (allowed by food_bg_ok)" if hits else "")) if hits else "none")


def _beat_words(project):
    """Spoken words per beat id, lower-case, punctuation stripped."""
    words = load_json(paths.p(project, "words"), []) or []
    if isinstance(words, dict):
        words = words.get("words", [])
    beats = (load_json(paths.p(project, "beats"), {}) or {}).get("beats", [])
    out = {}
    for b in beats:
        toks = [re.sub(r"[^\w$.,-]", "", w.get("text", "").lower()).strip(".,") for w in words
                if b["start"] - 0.01 <= float(w.get("start", -1)) < b["end"]]
        out[b["id"]] = " " + " ".join(toks) + " "
    return out


def _bg_topic(rep, project, S, spec):
    """Each beat's background must show what that beat says: its bg_topic words must be spoken in the beat."""
    scenes = spec.get("scenes", [])
    said = _beat_words(project)
    untagged = [sc["beat"] for sc in scenes if not sc.get("bg_topic") or not sc.get("bg_why")]
    off = []
    for sc in scenes:
        topic = sc.get("bg_topic") or []
        vo = said.get(sc["beat"])
        if not topic or vo is None:
            continue
        if not any(f" {str(k).lower().strip()} " in vo for k in topic):
            off.append(f"{sc['beat']} ({Path(str(sc.get('bg', ''))).name}: {'/'.join(topic)} not spoken)")
    rep.add(S, "background tagged with its spoken topic", "PASS" if not untagged else "WARN",
            ", ".join(untagged[:6]) + (" lack bg_topic/bg_why" if untagged else "") or f"{len(scenes)} beats tagged")
    rep.add(S, "background matches the beat's spoken topic", "PASS" if not off else "FAIL",
            "; ".join(off[:4]) or "every bg_topic is spoken in its beat")


CAPTION_DRIFT_FAIL_MS = 80      # karaoke word vs forced-aligned onset (2026-11-25)
CAPTION_DRIFT_TARGET_MS = 50
SFX_MAX_PER_FILE = 2            # rotate whooshes; no one file more than twice
SFX_ONCE = {"impact.wav": 1}    # the impact is the single strongest beat, once per film


def stage_timing(rep: Report, project: Path):
    """Captions vs speech, and the SFX budget (added 2026-11-25).

    * caption drift: every karaoke word's highlight time in compositions/captions.html is
      compared with that word's onset in align.json (scripts/align_vo.py, wav2vec2 forced
      alignment of the real VO). Reports max/mean drift; FAIL above 80 ms (target 50 ms).
      Also checks each caption page opens no later than its first word and no more than
      100 ms early, and stays up until its last word ends.
    * sfx budget: impact.wav at most once, any other file at most twice; every SFX stays
      at least 6 dB under the VO (mean level x volume)."""
    import re as _re
    S = "timing"
    al = load_json(paths.p(project, "words_aligned"), None)
    cap = paths.p(project, "captions")
    if al is None:
        rep.add(S, "align.json present", "FAIL", "run scripts/align_vo.py (forced alignment of the VO)")
    elif cap.exists():
        aw = [w for w in al["words"] if str(w.get("text", "")).strip() not in ("", "\u266a")]
        sk = json.loads(cap.read_text(encoding="utf-8"))
        glist = sk["groups"]
        hl = [w["at"] for g in glist for w in g["words"]]
        if len(hl) != len(aw):
            rep.add(S, "caption words == aligned words", "FAIL", f"{len(hl)} caption words vs {len(aw)} aligned")
        else:
            d = [abs(h - float(w["start"])) * 1000 for h, w in zip(hl, aw)]
            fq = [abs(math.ceil(h * FPS - 1e-6) / FPS - float(w["start"])) * 1000 for h, w in zip(hl, aw)]
            mx, mean = max(d), sum(d) / len(d)
            rep.add(S, f"caption drift <= {CAPTION_DRIFT_FAIL_MS} ms", "PASS" if mx <= CAPTION_DRIFT_FAIL_MS else "FAIL",
                    f"max {mx:.0f} ms, mean {mean:.1f} ms over {len(d)} words; on-frame max {max(fq):.0f} ms "
                    f"(target {CAPTION_DRIFT_TARGET_MS})")
            bad, k = [], 0
            for gi, g in enumerate(glist):
                n = len(g["words"])
                first, last = aw[k], aw[k + n - 1]
                st, du = g["start"], g["end"] - g["start"]
                if not (float(first["start"]) - 0.10 - 1e-6 <= st <= float(first["start"]) + 1e-6):
                    bad.append(f"cap{gi} opens {st:.3f} vs word {float(first['start']):.3f}")
                if st + du < min(float(last["end"]), float(aw[k + n]["start"]) - 0.05 if k + n < len(aw) else float(last["end"])) - 0.05:
                    bad.append(f"cap{gi} closes {st + du:.3f} before word end {float(last['end']):.3f}")
                k += n
            rep.add(S, "caption pages switch on word boundaries", "PASS" if not bad else "FAIL",
                    "; ".join(bad[:5]) or f"{len(glist)} pages")
    spec = load_json(paths.p(project, "spec"), {}) or {}
    sfx = spec.get("sfx", [])
    cnt = {}
    for s in sfx:
        cnt[Path(s["src"]).name] = cnt.get(Path(s["src"]).name, 0) + 1
    over = [f"{k} x{v}" for k, v in cnt.items() if v > SFX_ONCE.get(k, SFX_MAX_PER_FILE)]
    rep.add(S, "sfx per-file budget (impact 1, others 2)", "PASS" if not over else "FAIL",
            ", ".join(over) or ", ".join(f"{k} x{v}" for k, v in sorted(cnt.items())))
    def mean_db(p):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"],
                           capture_output=True, text=True)
        m = _re.search(r"mean_volume: (-?[0-9.]+) dB", r.stderr)
        return float(m.group(1)) if m else None
    vo = mean_db(project / "assets" / "vo.mp3")
    loud = []
    for s in sfx:
        lv = mean_db(project / s["src"])
        if vo is not None and lv is not None:
            eff = lv + 20 * math.log10(max(float(s.get("volume", 1)), 1e-4))
            if eff > vo - 6:
                loud.append(f"{Path(s['src']).name}@{s['at']} {eff:.1f} dB vs VO {vo:.1f}")
    rep.add(S, "sfx >= 6 dB under the VO", "PASS" if not loud else "FAIL", "; ".join(loud[:4]) or f"VO mean {vo} dB")


def _first_error(text: str, limit: int = 220) -> str:
    """The sentence that says why a render failed, not the bottom of the stack.

    A React throw inside the renderer prints a long stack; the useful line is the message
    ("SFX budget broken: …", "GSAP …", a TypeError). Looking for it turns a 300-character
    tail of `at performWorkOnRoot` into the actual defect."""
    lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
    for ln in lines:
        if ln.startswith("at ") or ln.startswith("file:") or ln.startswith("{"):
            continue
        if "rror" in ln or "broken" in ln or "not found" in ln or "undefined" in ln:
            return ln[:limit]
    return (lines[-1] if lines else "no output")[:limit]


def stage_overlap(rep: Report, project: Path, use_cache: bool = True):
    """Dense element-box audit (scripts/dom_audit.mjs: renderStill + [data-box] probe): every 0.1 s plus every tween
    boundary, real glyph boxes, logos, the terminal prompt/caret, the brand bug and the
    live caption words. The CLI layout pass samples 9 moments and skips anything marked
    data-layout-ignore, which is how a logo over a price and a caret over a letter
    shipped. A touch lasting under two frames during a slide-in is WARN, not FAIL.

    The audit re-renders ~155 stills (~11 s here) and depends only on film.json and
    remotion/, so a completed run is cached under a hash of those; `--no-cache` forces it."""
    S = "overlap"
    c = cache.Cache(project, use_cache)
    rep_path = paths.checks_dir(project) / "overlap.json"
    hit = c.get("audit", project)
    if hit and rep_path.is_file():
        rep.add(S, "audit", "PASS", f"cached: film.json and remotion/ unchanged since {cache.Cache.when(hit)}")
    else:
        script = Path(__file__).with_name("dom_audit.mjs")
        r = subprocess.run([tooling.node(), str(script), "--project", str(project), "--step", "0.5"],
                           capture_output=True, text=True, cwd=str(tooling.remotion_dir()))
        if rep_path.is_file():
            c.put("audit", project)
        else:
            rep.add(S, "overlap audit ran", "FAIL", _first_error(r.stderr or r.stdout))
            return
    try:
        data = json.loads(rep_path.read_text(encoding="utf-8"))
    except Exception:
        rep.add(S, "overlap audit readable", "FAIL", str(rep_path))
        return
    fails = [f for f in data["findings"] if f["severity"] == "FAIL"]
    warns = [f for f in data["findings"] if f["severity"] != "FAIL"]
    edge_f = [f for f in fails if f["kind"].startswith("edge")]
    edge_w = [f for f in warns if f["kind"].startswith("edge")]
    rep.add(S, "no clipping at frame/safe edges", "PASS" if not edge_f else "FAIL",
            f"{len(edge_f)} persistent, {len(edge_w)} transient (chart points, labels, logos, chips included)")
    fails = [f for f in fails if not f["kind"].startswith("edge")]
    warns = [f for f in warns if not f["kind"].startswith("edge")]
    mk = [f for f in data["findings"] if f["kind"] == "marker-shape"]
    rep.add(S, "chart markers are circles (w == h within 1 px)", "PASS" if not mk else "FAIL",
            f"{len(mk)} oval" + "".join(f" | {f['scene']} {f['a']} {f['b']}" for f in mk[:4]))
    fails = [f for f in fails if f["kind"] != "marker-shape"]
    warns = [f for f in warns if f["kind"] != "marker-shape"]
    hook_bad = [f for f in data["findings"] if f["kind"] in ("hook-missing", "hook-pop-in")]
    rep.add(S, "frame 0 carries all three hooks", "PASS" if not hook_bad else "FAIL",
            (", ".join(f"{f['a']} {f['b']}" for f in hook_bad[:4])) if hook_bad
            else "text band + visual at full size on frame 0")
    fails = [f for f in fails if not f["kind"].startswith("hook-")]
    warns = [f for f in warns if not f["kind"].startswith("hook-")]
    al_f = [f for f in fails if f["kind"] == "align"]
    rep.add(S, "labels centred on ticks (3 px) / groups share an edge (4 px)", "PASS" if not al_f else "FAIL",
            f"{len(al_f)} persistent" + "".join(f" | {f['scene']} {f['a']} {f['b']}" for f in al_f[:6]))
    fails = [f for f in fails if f["kind"] != "align"]
    warns = [f for f in warns if f["kind"] != "align"]
    rep.add(S, "no overlaps", "PASS" if not fails else "FAIL",
            f"{len(fails)} persistent, {len(warns)} transient (<2 frames)")
    for f in edge_f[:12]:
        rep.add(S, f"edge: {f['kind']}", "FAIL", f"{f['scene']} {f['first']}-{f['last']}s {f['a']} {f['b']}")
    for f in fails[:12]:
        rep.add(S, f"overlap: {f['kind']}", "FAIL",
                f"{f['scene']} {f['first']}-{f['last']}s {f['a']} x {f['b']}")
    if warns:
        rep.add(S, "transient touches", "WARN", f"{len(warns)} one-frame slide-in touches, see qc/overlap.json")


def stage_logos(rep: Report, project: Path):
    """Logo anchoring (scripts/dom_audit.mjs): every brand mark names the data element it
    belongs to (data-anchor), sits on the slot its element type defines within 4 px, shares
    an edge or centre with the other logos of its beat within 4 px, and has the optical
    size of its role within 10%. See references/look.md, "Logo anchoring"."""
    S = "logos"
    r = subprocess.CompletedProcess([], 0, "", "")
    if not (paths.checks_dir(project) / "logos.json").exists():
        stage_overlap(Report(), project)   # dom_audit.mjs writes overlap.json and logos.json together
    try:
        data = json.loads((paths.checks_dir(project) / "logos.json").read_text(encoding="utf-8"))
    except Exception:
        rep.add(S, "logo audit ran", "FAIL", (r.stderr or r.stdout)[-300:])
        return
    fs_ = data.get("findings", [])
    by = lambda k: [f for f in fs_ if f["kind"] == k]
    n = data.get("logos", 0)
    for kind, name in (("unanchored", "every logo anchored to its data"), ("off-slot", "logos on their slot (4 px)"),
                       ("row", "logos of a beat aligned (4 px)"), ("size", "logo size per role (10%)"),
                       ("hidden", "logos visible when the beat settles"),
                       ("line-end", "hero logos lead or head their card"),
                       ("small", "logo size floor per role (hero 150, secondary 100)")):
        hits = by(kind)
        rep.add(S, name, "PASS" if not hits else "FAIL",
                (f"{n} logos, roles {data.get('role_sizes')}" if not hits else
                 f"{len(hits)}: " + " | ".join(f"{h['scene']} {h['logo']} {h['msg']}" for h in hits[:4])))


FIRST_LAST_SSIM_MAX = 0.60   # ending: none — the closer must differ from the hook
LOOP_SSIM_MIN = 0.90         # ending: designed — the loop must close on frame 0


def first_last_distinct(rep: Report, project: Path, video: Path | None, S: str):
    """Which ending does this film owe?

    `ending: designed` ends on the loop: the last voice beat IS the frame-0 component, so
    type, background and text must match the hook and the two mid frames must be near
    identical (SSIM >= 0.90). `ending: none` has no loop: the last beat is a forward-looking
    closer that must differ from the hook (SSIM <= 0.60).

    These used to be checked as one rule ("the closing scene must differ"), which failed
    every film that had a loop and contradicted the loop law in SKILL.md. The spec now
    declares which ending it wants and the gate checks that ending."""
    import re as _re
    spec = load_json(paths.p(project, "spec"), {}) or {}
    ending = str(spec.get("ending") or "designed")
    sc = spec.get("scenes", [])
    if len(sc) < 2:
        return
    a, b = sc[0], sc[-1]
    same = [k for k in ("type", "bg") if a.get(k) == b.get(k)]
    if (a.get("lines") or a.get("text")) == (b.get("lines") or b.get("text")):
        same.append("text")
    if ending == "designed":
        rep.add(S, "loop closes on frame 0 (spec: same type, bg, text)", "PASS" if len(same) == 3 else "FAIL",
                f"matches {', '.join(same)}" if same else "the last beat is not the frame-0 component")
    else:
        rep.add(S, "closing scene differs from hook (spec)", "PASS" if not same else "FAIL",
                f"same {', '.join(same)}" if same else
                f"{a.get('type')}/{Path(a.get('bg','')).stem} vs {b.get('type')}/{Path(b.get('bg','')).stem}")
    if not video:
        return
    beats = (load_json(paths.p(project, "beats"), {}) or {}).get("beats", [])
    if len(beats) < 2:
        return
    def mid(bt):
        return (float(bt["start"]) + float(bt["end"])) / 2
    tmp = paths.checks_dir(project)
    tmp.mkdir(exist_ok=True)
    fr = []
    for name, t in (("first", mid(beats[0])), ("last", mid(beats[-1]))):
        p = tmp / f"ssim_{name}.png"
        subprocess.run([tooling.ffmpeg(), "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=270:480,format=gray", str(p)], check=False)
        fr.append(p)
    r = subprocess.run([tooling.ffmpeg(), "-hide_banner", "-i", str(fr[0]), "-i", str(fr[1]), "-lavfi", "ssim", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = _re.search(r"All:([0-9.]+)", r.stderr)
    if not m:
        rep.add(S, "ending measured (SSIM)", "WARN", "ssim not measured")
        return
    v = float(m.group(1))
    frames = f"mid frames {mid(beats[0]):.2f}s vs {mid(beats[-1]):.2f}s"
    if ending == "designed":
        rep.add(S, f"loop closes on frame 0 (SSIM >= {LOOP_SSIM_MIN})",
                "PASS" if v >= LOOP_SSIM_MIN else "FAIL", f"SSIM {v:.3f} ({frames})")
    else:
        rep.add(S, f"closing scene differs from hook (SSIM <= {FIRST_LAST_SSIM_MAX})",
                "PASS" if v <= FIRST_LAST_SSIM_MAX else "FAIL", f"SSIM {v:.3f} ({frames})")


def stage_frames(rep: Report, project: Path, video: Path, theme: str):
    S = "frames"
    first_last_distinct(rep, project, video, S)
    if not video or not Path(video).exists():
        rep.add(S, "video present", "FAIL", str(video))
        return
    out = paths.checks_dir(project) / "frames"
    out.mkdir(parents=True, exist_ok=True)
    beats = load_json(paths.p(project, "beats"), {}) or {}
    bs = beats.get("beats", [])
    vo_total = float(beats.get("vo_total", 0))

    # sample: frame 0, the middle of every beat, and the seam before the ending
    times = [0.0]
    for b in bs:
        times.append(round(b["start"] + min(1.2, b["duration"] * 0.5), 2))
    if bs:
        times.append(round(max(0.0, bs[-1]["start"] + 0.3), 2))
    times = sorted(set(round(t, 2) for t in times if t < (vo_total or 1e9)))

    made = 0
    for t in times:
        png = out / f"at-{t:g}s.png"
        if png.exists():
            png.unlink()
        r = sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", str(t), "-i", str(video), "-frames:v", "1", str(png)])
        if png.exists() and png.stat().st_size > 2000:
            made += 1
    rep.add(S, "stills decoded", "PASS" if made >= len(times) - 1 else "FAIL",
            f"{made}/{len(times)}")

    # A still is black if almost every sampled pixel is near-black: that is a blank
    # scene, the defect the mount rules are there to prevent.
    black = []
    for png in out.glob("*.png"):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(png),
                            "-vf", "scale=64:114,format=gray", "-f", "rawvideo", "-"],
                           capture_output=True, env=ENV)
        if r.returncode != 0:
            continue
        data = r.stdout
        if not data:
            continue
        bright = sum(1 for b in data if b > 40) / len(data)
        if bright < 0.012:
            black.append(png.name)
    rep.add(S, "no blank frames", "PASS" if not black else "FAIL",
            "none" if not black else str(black[:3]))

    # the loop seam: the last VO frame must resemble frame 0, not a dissolve
    if bs and (out / "at-0s.png").exists():
        last_t = round(bs[-1]["start"] + 0.4, 2)
        p = out / f"loop-{last_t:g}s.png"
        sh(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", str(last_t),
            "-i", str(video), "-frames:v", "1", str(p)])
        if p.exists():
            rep.add(S, "loop frame sampled", "INFO", p.name)

    # captions must be present from the first spoken word (references/density.md: the hook box
    # does NOT carry a muted viewer; the caption does)
    capfile = paths.p(project, "captions")
    capdata = load_json(capfile, {}) or {}
    cgroups = capdata.get("groups") or []
    if cgroups:
        c0 = float(cgroups[0].get("start") or 0)
        rep.add(S, "captions start at the first word", "PASS" if c0 <= 0.15 else "FAIL",
                f"first page at {c0:.2f}s (the hook must be readable muted)")
    else:
        rep.add(S, "captions start at the first word", "WARN", f"no caption pages in {capfile.name}")


# ---------------------------------------------------------------------------
# stage 4: delivery
# ---------------------------------------------------------------------------

def stage_delivery(rep: Report, video: Path):
    S = "delivery"
    if not video or not Path(video).exists():
        rep.add(S, "file present", "FAIL", str(video))
        return
    info = ffprobe(video)
    v, a = stream(info, "video"), stream(info, "audio")
    dur = float((info.get("format") or {}).get("duration") or 0)

    rep.add(S, "1080x1920", "PASS" if (v.get("width"), v.get("height")) == (W, H) else "FAIL",
            f"{v.get('width')}x{v.get('height')}")
    rep.add(S, "30 fps", "PASS" if v.get("r_frame_rate") == "30/1" else "FAIL", v.get("r_frame_rate"))
    rep.add(S, "h264", "PASS" if v.get("codec_name") == "h264" else "FAIL", v.get("codec_name"))
    rep.add(S, "yuv420p", "PASS" if v.get("pix_fmt") == "yuv420p" else "FAIL", v.get("pix_fmt"))
    rep.add(S, "aac 48k stereo", "PASS" if (a.get("codec_name") == "aac" and
                                            a.get("sample_rate") == "48000") else "FAIL",
            f"{a.get('codec_name')} {a.get('sample_rate')}")
    rep.add(S, "over 60s", "PASS" if dur > 60 else "FAIL", f"{dur:.2f}s")
    rep.add(S, "under 90s", "PASS" if dur < TOTAL_MAX else "FAIL", f"{dur:.2f}s")

    # loudness, measured not assumed
    r = sh(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video),
            "-filter_complex", "ebur128=peak=true", "-f", "null", "-"])
    I = tp = None
    for line in r.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                I = float(s.split()[1])
            except Exception:
                pass
        if s.startswith("Peak:") and "dBFS" in s:
            try:
                tp = float(s.replace("Peak:", "").replace("dBFS", "").strip().split()[-1])
            except Exception:
                pass
    rep.add(S, "loudness", "PASS" if I is not None and LOUD_MIN <= I <= LOUD_MAX else "FAIL",
            f"{I} LUFS")
    rep.add(S, "true peak", "PASS" if tp is not None and tp <= TRUE_PEAK_MAX else "FAIL",
            f"{tp} dBTP")

    # energy: the objective version of "is it engaging"
    mv, col = measure_energy(video)
    rep.add(S, "motion", "PASS" if mv is not None and mv >= MOTION_MIN else "WARN",
            f"{mv} (target >{MOTION_MIN})")
    rep.add(S, "colour", "PASS" if col is not None and col >= COLOUR_MIN else "WARN",
            f"{col}% (target >{COLOUR_MIN}%)")


def measure_energy(video: Path, w=108, h=192, fps=10):
    """Mean inter-frame difference and chromatic share, sampled at 10 fps."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(video),
                        "-vf", f"fps={fps},scale={w}:{h},format=rgb24", "-f", "rawvideo", "-"],
                       capture_output=True, env=ENV)
    buf = r.stdout
    fs = w * h * 3
    n = len(buf) // fs
    if n < 3:
        return None, None
    frames = [buf[i * fs:(i + 1) * fs] for i in range(n)]
    diffs = []
    for i in range(1, n):
        a, b = frames[i - 1], frames[i]
        diffs.append(sum(abs(a[k] - b[k]) for k in range(0, len(a), 31)) / (len(a) // 31))
    cols = []
    for f in frames[::5]:
        hit = tot = 0
        for k in range(0, len(f), 3 * 41):
            r_, g_, b_ = f[k], f[k + 1], f[k + 2]
            tot += 1
            if max(r_, g_, b_) > 60 and (max(r_, g_, b_) - min(r_, g_, b_)) > 40:
                hit += 1
        cols.append(hit / max(tot, 1))
    return round(sum(diffs) / len(diffs), 2), round(100 * sum(cols) / len(cols), 1)


# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# screen hygiene: the rules that are cheapest to break and easiest to miss
# ---------------------------------------------------------------------------
# A side border, a pill, an emoji, a 20 px label: each one is a one-line edit that
# no other gate can see, because it is legal CSS and it renders. This stage reads
# the source and the plan files and fails them.
#
# Add `qc-allow-small` or `qc-allow-border-left` in a comment on the line to keep
# a deliberate exception (a digit texture at 21 px, a ruled list marker).

EMOJI = re.compile(
    "["
    "\U0001F300-\U0001FAFF"   # pictographs, symbols, emoticons
    "\U00002600-\U000027BF"   # misc symbols and dingbats
    "\U0001F000-\U0001F2FF"   # cards, mahjong, enclosed
    "\U00002190-\U000021FF"   # arrows are NOT emoji: excluded below
    "\U00002B00-\U00002BFF"   # stars, arrows-heavy
    "\uFE0F\u200D\u20E3"     # variation selector, ZWJ, keycap
    "]"
)
# arrows and a few typographic marks live in the symbol blocks but read as type
EMOJI_OK = set("\u2190\u2191\u2192\u2193\u2194\u2195\u2196\u2197\u2198\u2199\u21A9\u21AA\u2022\u00B7\u2014\u2013\u00D7")

RE_SIDE_BORDER = re.compile(r"borderLeft\s*:|border-left\s*:", re.I)
RE_PILL = re.compile(r"borderRadius\s*:\s*[\"']?(?:999|1000|100|9[5-9]\d)", re.I)
RE_FONT = re.compile(r"fontSize\s*:\s*(\d+(?:\.\d+)?)")


def _scan_sources(roots):
    for root in roots:
        if not root.is_dir():
            continue
        for f in sorted(root.rglob("*")):
            if f.suffix not in (".ts", ".tsx"):
                continue
            if "node_modules" in f.parts:
                continue
            yield f


def _scan_json(project: Path):
    for f in sorted(project.rglob("*.json")):
        if "node_modules" in f.parts or ".tools" in f.parts:
            continue
        try:
            if f.stat().st_size > 2_000_000:
                continue
        except OSError:
            continue
        yield f


def stage_hygiene(rep: Report, project: Path):
    S = "hygiene"
    roots = []
    shared = tooling.remotion_dir() / "src"
    if shared.is_dir():
        roots.append(shared)
    for cand in (project / "remotion" / "src", project / "src"):
        if cand.is_dir() and cand not in roots:
            roots.append(cand)

    if not roots:
        rep.add(S, "source found", "WARN", "no remotion/src to scan")
        return

    side, pill, emoji_src, small, tiny = [], [], [], [], []
    for f in _scan_sources(roots):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        try:
            rel = f.relative_to(project)
            shared_file = False
        except ValueError:
            rel = f.relative_to(shared) if f.is_relative_to(shared) else f
            rel = Path("shared") / rel
            shared_file = True
        lines = text.splitlines()
        for n, line in enumerate(lines, 1):
            # a marker may sit on the line or in a comment just above it
            ctx = "\n".join(lines[max(0, n - 3):n])
            if RE_SIDE_BORDER.search(line) and "qc-allow-border-left" not in ctx:
                side.append(f"{rel}:{n}")
            if RE_PILL.search(line) and "qc-allow-pill" not in ctx:
                pill.append(f"{rel}:{n}")
            for m in RE_FONT.finditer(line):
                v = float(m.group(1))
                if v >= 30 or "qc-allow-small" in ctx:
                    continue
                (tiny if v < 24 else small).append(f"{rel}:{n} {v:g}px")
            if "qc-allow-emoji" in line:
                continue
            for ch in line:
                if ch in EMOJI_OK:
                    continue
                if EMOJI.match(ch):
                    emoji_src.append(f"{rel}:{n} U+{ord(ch):04X}")
                    break

    # emoji in the plan and the script: the headline, the quote, the chip
    emoji_json = []
    for f in _scan_json(project):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        try:
            rel = f.relative_to(project)
        except ValueError:
            rel = f
        for n, line in enumerate(text.splitlines(), 1):
            if "qc-allow-emoji" in line:
                continue
            for ch in line:
                if ch in EMOJI_OK:
                    continue
                if EMOJI.match(ch):
                    emoji_json.append(f"{rel}:{n} U+{ord(ch):04X}")
                    break

    def split(hits):
        """A hit in the shared renderer is library debt; a hit in this project's own
        source is a defect in the film being delivered. Only the second one blocks."""
        shared = [h for h in hits if str(h).startswith("shared")]
        own = [h for h in hits if not str(h).startswith("shared")]
        return own, shared

    def gate(name, hits, sev, hint):
        own, shared = split(hits)
        if own:
            shown = ", ".join(str(h) for h in own[:6]) + (f" (+{len(own) - 6})" if len(own) > 6 else "")
            rep.add(S, name, sev, f"{len(own)}x {hint}: {shown}")
        if shared:
            shown = ", ".join(str(h) for h in shared[:6]) + (f" (+{len(shared) - 6})" if len(shared) > 6 else "")
            rep.add(S, name + " (shared)", "WARN", f"{len(shared)}x in the skill renderer: {shown}")
        if not own and not shared:
            rep.add(S, name, "PASS", "none")
        elif not own:
            rep.add(S, name, "PASS", "no hit in this project's own source")

    gate("no side border", side, "FAIL", "borderLeft/border-left; outline the whole box instead")
    gate("no pill", pill, "FAIL", "borderRadius 95+; use a rectangle or a bar")
    gate("emoji in source", emoji_src, "FAIL", "draw a line icon instead")
    gate("emoji in plan", emoji_json, "FAIL", "strip it from the script, the quote and the chip")
    gate("type floor 24", tiny, "FAIL", "type below 24 px at 1080 is ~9 px on a phone")
    gate("type floor 30", small, "WARN", "24-29 px is under the mobile floor of 30")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qc.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["all", "static", "emphasis", "timing", "build", "overlap", "edge", "align", "logos", "hygiene", "frames", "delivery"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--video", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--no-cache", action="store_true",
                    help="re-run tsc and the DOM audit even when nothing they read has changed")
    args = ap.parse_args(argv)

    project = Path(args.project).resolve()
    video = None
    if args.video:
        cand = Path(args.video)
        if not cand.is_absolute():
            # accept a path relative to the cwd or to the project
            alt = project / cand
            cand = alt if alt.exists() else cand
        video = cand.resolve()
    rep = Report()

    if args.stage in ("all", "static"):
        stage_static(rep, project)
    if args.stage in ("all", "build"):
        stage_build(rep, project, not args.no_cache)
    if args.stage in ("all", "static", "emphasis"):
        stage_emphasis(rep, project)
    if args.stage in ("all", "static", "hygiene"):
        stage_hygiene(rep, project)
    if args.stage in ("all", "static"):
        first_last_distinct(rep, project, None, "static")
    if args.stage in ("all", "static", "timing"):
        stage_timing(rep, project)
    if args.stage in ("all", "overlap", "edge", "align"):
        stage_overlap(rep, project, not args.no_cache)
    if args.stage in ("all", "logos"):
        stage_logos(rep, project)
    if args.stage in ("all", "frames"):
        if video:
            stage_frames(rep, project, video, "")
        else:
            rep.add("frames", "video", "WARN", "no --video given; frames skipped")
    if args.stage in ("all", "delivery"):
        if video:
            stage_delivery(rep, video)
        else:
            rep.add("delivery", "video", "WARN", "no --video given; delivery skipped")

    meta = {"project": str(project), "video": str(video) if video else None,
            "contract": {"safe": SAFE, "caption_band": CAPTION_BAND, "brand": BRAND,
                         "vo": [VO_MIN, VO_MAX], "total_max": TOTAL_MAX,
                         "loudness": [LOUD_MIN, LOUD_MAX], "true_peak": TRUE_PEAK_MAX,
                         "motion_min": MOTION_MIN, "colour_min": COLOUR_MIN}}
    path = Path(args.report) if args.report else (paths.checks_dir(project) / "qc.json")
    return rep.emit(path, meta)


if __name__ == "__main__":
    sys.exit(main())

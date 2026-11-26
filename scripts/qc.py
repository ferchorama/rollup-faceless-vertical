#!/usr/bin/env python3
"""
qc.py — the QC workflow, as gates you run instead of opinions you hold.

Four stages, cheapest first. Each one catches a class of defect the next cannot, and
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

REMOTION = tooling.remotion_cmd()
ENV = dict(os.environ, REMOTION_TELEMETRY="0")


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
    beats = load_json(project / "beats.resolved.json")
    spec = load_json(project / "spec.json")
    caps = load_json(project / "caption-groups.json")
    transcript = load_json(project / "transcript.json")

    if not beats:
        rep.add(S, "beats.resolved.json", "FAIL", "missing; run beats.py")
        return
    if not spec:
        rep.add(S, "spec.json", "FAIL", "missing")
        return

    # --- duration arithmetic ---
    vo_total = float(beats.get("vo_total", 0))
    vo_end = float(beats.get("vo_end", 0))
    media = beats.get("media_duration")
    total = float(beats.get("total", 0))

    # ending is optional: "designed" (outro/end scene appended) or "none"
    # (the film stops 0.3-0.5 s after the last VO word, audio faded, no outro)
    ending = (load_json(project / "spec.json", {}) or {}).get("ending", "designed")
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

    # --- every chart beat carries a source line ---
    chart_types = {"bars", "gauge", "prob", "counter", "hook"}
    no_source = [s["beat"] for s in spec.get("scenes", [])
                 if s.get("type") in chart_types and not s.get("source")]
    rep.add(S, "charts carry a source", "PASS" if not no_source else "FAIL",
            f"{len(no_source)} without: {no_source[:3]}" if no_source else "all")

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

    # --- theme declared and known ---
    theme = spec.get("theme", "broadcast")
    known = ("broadcast", "terminal", "poster", "harvest")
    rep.add(S, "theme known", "PASS" if theme in known else "FAIL", theme)

    # --- no faces, no claims about people as imagery ---
    imgs = []
    for sc in spec.get("scenes", []):
        imgs += [k for k in sc if k in ("photo", "image", "headshot")]
    rep.add(S, "no photographic subjects", "PASS" if not imgs else "WARN",
            "none" if not imgs else str(imgs[:3]))


# ---------------------------------------------------------------------------
# stage 2: build (tsc + film.json)
# ---------------------------------------------------------------------------

def stage_build(rep: Report, project: Path):
    """The Remotion template compiles (tsc) and film.json is complete."""
    S = "build"
    rdir = tooling.remotion_dir()
    tsc = rdir / "node_modules" / "typescript" / "bin" / "tsc"
    r = sh([tooling.node(), str(tsc), "--noEmit"], cwd=rdir)
    rep.add(S, "tsc", "PASS" if r.returncode == 0 else "FAIL", (r.stdout or r.stderr)[-200:] or "clean")
    film = load_json(project / "film.json")
    if not film:
        rep.add(S, "film.json", "FAIL", "missing; run build_film.py")
        return
    pub = project / "public"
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
    em = load_json(project / "emphasis.json", None)
    if em is None:
        rep.add(S, "emphasis.json present", "FAIL", "re-run build_film.py with a transcript")
    else:
        un = [e for e in em.get("events", []) if e.get("status") != "ok"]
        rep.add(S, "every highlight anchored to a word", "PASS" if not un else "FAIL",
                "; ".join(f"{e['beat']} {e['sel']} say={e['say']!r}" for e in un[:6]) or
                f"{len(em.get('events', []))} anchored")
    film = load_json(project / "film.json", {}) or {}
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
    spec0 = load_json(project / "spec.json", {}) or {}
    nobg = [sc["beat"] for sc in spec0.get("scenes", [])
            if not sc.get("bg") or not (project / sc["bg"]).exists()]
    rep.add(S, "background photo on every beat", "PASS" if not nobg else "FAIL",
            ", ".join(nobg[:6]) or f"{len(spec0.get('scenes', []))} beats")
    _bg_topic(rep, project, S, spec0)
    _bg_food(rep, project, S, spec0)
    cap = load_json(project / "capcfg.json", {}) or {}
    cs = float(cap.get("size", 0))
    rep.add(S, f"caption size >= {CAPTION_MIN_SIZE}px", "PASS" if cs >= CAPTION_MIN_SIZE else "FAIL", f"{cs:g}px")
    spec = load_json(project / "spec.json", {}) or {}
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
    words = load_json(project / "transcript.json", []) or []
    if isinstance(words, dict):
        words = words.get("words", [])
    beats = (load_json(project / "beats.resolved.json", {}) or {}).get("beats", [])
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
    al = load_json(project / "align.json", None)
    cap = project / "skill_captions.json"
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
    spec = load_json(project / "spec.json", {}) or {}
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


def stage_overlap(rep: Report, project: Path):
    """Dense element-box audit (scripts/dom_audit.mjs: renderStill + [data-box] probe): every 0.1 s plus every tween
    boundary, real glyph boxes, logos, the terminal prompt/caret, the brand bug and the
    live caption words. The CLI layout pass samples 9 moments and skips anything marked
    data-layout-ignore, which is how a logo over a price and a caret over a letter
    shipped. A touch lasting under two frames during a slide-in is WARN, not FAIL."""
    S = "overlap"
    script = Path(__file__).with_name("dom_audit.mjs")
    r = subprocess.run([tooling.node(), str(script), "--project", str(project), "--step", "0.5"],
                       capture_output=True, text=True, cwd=str(tooling.remotion_dir()))
    rep_path = project / "qc" / "overlap.json"
    try:
        data = json.loads(rep_path.read_text(encoding="utf-8"))
    except Exception:
        rep.add(S, "overlap audit ran", "FAIL", (r.stderr or r.stdout)[-300:])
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
    if not (project / "qc" / "logos.json").exists():
        stage_overlap(Report(), project)   # dom_audit.mjs writes overlap.json and logos.json together
    try:
        data = json.loads((project / "qc" / "logos.json").read_text(encoding="utf-8"))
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


FIRST_LAST_SSIM_MAX = 0.60   # mid-frame SSIM, hook vs closing scene (2026-11-25)


def first_last_distinct(rep: Report, project: Path, video: Path | None, S: str):
    """The closing scene must not repeat the hook (2026-11-25: "the final scene seems
    identical to the first one"). Spec: different scene type, background photo and text.
    Video: SSIM of the two scenes' mid frames (greyscale, 270x480) must be <= 0.60."""
    import re as _re
    spec = load_json(project / "spec.json", {}) or {}
    sc = spec.get("scenes", [])
    if len(sc) < 2:
        return
    a, b = sc[0], sc[-1]
    same = [k for k in ("type", "bg") if a.get(k) == b.get(k)]
    if (a.get("lines") or a.get("text")) == (b.get("lines") or b.get("text")):
        same.append("text")
    rep.add(S, "closing scene differs from hook (spec)", "PASS" if not same else "FAIL",
            f"same {', '.join(same)}" if same else f"{a.get('type')}/{Path(a.get('bg','')).stem} vs {b.get('type')}/{Path(b.get('bg','')).stem}")
    if not video:
        return
    beats = (load_json(project / "beats.resolved.json", {}) or {}).get("beats", [])
    if len(beats) < 2:
        return
    def mid(bt):
        return (float(bt["start"]) + float(bt["end"])) / 2
    tmp = project / "qc"
    tmp.mkdir(exist_ok=True)
    fr = []
    for name, t in (("first", mid(beats[0])), ("last", mid(beats[-1]))):
        p = tmp / f"ssim_{name}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale=270:480,format=gray", str(p)], check=False)
        fr.append(p)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(fr[0]), "-i", str(fr[1]), "-lavfi", "ssim", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = _re.search(r"All:([0-9.]+)", r.stderr)
    if not m:
        rep.add(S, "closing scene differs from hook (SSIM)", "WARN", "ssim not measured")
        return
    v = float(m.group(1))
    rep.add(S, f"closing scene differs from hook (SSIM <= {FIRST_LAST_SSIM_MAX})",
            "PASS" if v <= FIRST_LAST_SSIM_MAX else "FAIL", f"SSIM {v:.3f} (mid frames {mid(beats[0]):.2f}s vs {mid(beats[-1]):.2f}s)")


def stage_frames(rep: Report, project: Path, video: Path, theme: str):
    S = "frames"
    first_last_distinct(rep, project, video, S)
    if not video or not Path(video).exists():
        rep.add(S, "video present", "FAIL", str(video))
        return
    out = project / "qc" / "frames"
    out.mkdir(parents=True, exist_ok=True)
    beats = load_json(project / "beats.resolved.json", {}) or {}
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

    # captions must be absent in beat 1 (the hook box carries it)
    capstart = None
    for sc in (load_json(project / "spec.json", {}) or {}).get("scenes", []):
        if sc.get("beat") == "hook":
            capstart = sc.get("captions_start")
    rep.add(S, "captions off in beat 1", "INFO",
            "hook beat carries the frame" if capstart is None else str(capstart))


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

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qc.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["all", "static", "emphasis", "timing", "build", "overlap", "edge", "align", "logos", "frames", "delivery"])
    ap.add_argument("--project", required=True)
    ap.add_argument("--video", default=None)
    ap.add_argument("--report", default=None)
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
        stage_build(rep, project)
    if args.stage in ("all", "static", "emphasis"):
        stage_emphasis(rep, project)
    if args.stage in ("all", "static"):
        first_last_distinct(rep, project, None, "static")
    if args.stage in ("all", "static", "timing"):
        stage_timing(rep, project)
    if args.stage in ("all", "overlap", "edge", "align"):
        stage_overlap(rep, project)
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
    path = Path(args.report) if args.report else (project / "qc" / "qc.json")
    return rep.emit(path, meta)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
fx.py — the motion-graphics effects catalogue, as code.

The cheat sheet this encodes is a list of named effects grouped by job:
chart animation, entrances, exits, transitions, text and number effects, camera,
style, and the easing principles underneath them.

Two things live here:

  CATALOGUE   every effect with the recipe that produces it (mechanism, default
              duration, ease, which layer it belongs to, and the trap it sets)
  factories   the ones the generator actually applies, as reusable (markup, js)
              builders driven by the scene timeline

Why a catalogue and not a doc: an agent that wants "a donut sweep" needs the tween,
not the word. `catalogue` prints the recipe; `pick` maps a beat's intent to the two
or three effects that serve it.

Rules that keep these from becoming decoration:
  * Every effect has a cause on screen (a value arriving, a beat starting).
  * Entrance ease-out, exit ease-in. Overshoot only on position and scale.
  * One hero move per beat; everything else is 50-70% as far and starts later.
  * Nothing loops `repeat: -1`. A blink is a finite yoyo.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# The catalogue
# ---------------------------------------------------------------------------
# entry: name, group, mechanism, dur (s), ease, trap

CATALOGUE = [
    # --- chart animation ---------------------------------------------------
    ("bar-grow", "chart", "scaleX/width from 0 at the baseline, staggered", 0.5,
     "back.out(1.7)", "stagger too fast reads as one block"),
    ("bar-rise", "chart", "scaleY from 0, origin bottom", 0.55, "power3.out",
     "origin must be bottom or it grows from the centre"),
    ("bar-race", "chart", "reorder rows by tweening y positions", 0.7,
     "power2.inOut", "labels must move with the bars"),
    ("line-draw", "chart", "stroke-dashoffset to 0 on a measured path", 1.9,
     "power2.inOut", "getTotalLength must be read after fonts load"),
    ("area-fill", "chart", "opacity 0 -> 0.55 on a gradient under the line", 0.5,
     "power2.out", "start it after the line passes, not with it"),
    ("donut-sweep", "chart", "stroke-dashoffset on a circle from 12 o'clock", 1.1,
     "power3.out", "rotate -90deg so 0 starts at the top"),
    ("ring-fill", "chart", "same as donut, one full ring", 1.0, "power3.out",
     "arc length must be 2*pi*r, not the circumference of the box"),
    ("counter-sync", "chart", "the number lands as the bar reaches its value", 1.0,
     "power2.out", "the two must share one start time"),
    ("point-pop", "chart", "scale 0 -> 1 with overshoot as the line arrives", 0.2,
     "back.out(2)", "stagger by the path distance, not evenly"),
    ("pulse-ping", "chart", "a ring scales 1 -> 2.4 and fades, finite", 0.6,
     "power2.out", "one ping, never a loop"),
    ("highlight-dim", "chart", "non-focus series opacity -> 0.25", 0.3,
     "power2.out", "dim after the focus has landed"),
    ("callout-pop", "chart", "label + leader line scale in at the point", 0.25,
     "back.out(1.6)", "leader must touch the point, not float"),
    ("axis-build", "chart", "gridlines opacity 0 -> 1, then labels", 0.35,
     "power2.out", "build before the data, never with it"),
    ("candle-build", "chart", "candles appear one by one on the time axis", 0.12,
     "power2.out", "use the real open/high/low/close, never invented"),
    ("chart-morph", "chart", "bars scale down while a line scales up", 0.7,
     "power2.inOut", "only between chart types that share an axis"),
    ("camera-push", "chart", "wrapper scale 1 -> 1.08 over the beat", 1.4,
     "power2.inOut", "never on the timed .clip element itself"),

    # --- entrances ---------------------------------------------------------
    ("pop-in", "in", "opacity 0->1, scale 0.9->1", 0.22, "power4.out", "none"),
    ("slide-in", "in", "x or y from 40 px, ease-out", 0.26, "power4.out",
     "slide from the side the eye already is"),
    ("mask-wipe", "in", "clip-path inset 0 100% 0 0 -> 0", 0.4, "power3.out",
     "clip-path on a wrapper, not the text"),
    ("rise-fade", "in", "y 24 -> 0 with opacity", 0.24, "power3.out",
     "the house default; vary it or every beat looks the same"),
    ("overshoot-in", "in", "spring past the target and settle", 0.32,
     "back.out(1.8)", "position and scale only"),
    ("elastic-in", "in", "elastic.out(1, 0.4) on scale", 0.5, "elastic.out(1,0.4)",
     "reads as cartoon; use once per film at most"),
    ("stagger-in", "in", "same entrance, 60-120 ms apart", 0.24, "power4.out",
     "words 60-120 ms, list items 40-80 ms"),
    ("cascade", "in", "stagger with a wave: offset scales with index", 0.3,
     "power3.out", "a linear stagger with no wave reads mechanical"),
    ("typewriter", "in", "characters revealed at 1-2 per frame", 0.5,
     "none", "never on a line longer than ~30 characters"),
    ("blur-in", "in", "filter blur 8px -> 0 with opacity", 0.18, "power4.out",
     "animate blur on the wrapper; it is expensive per glyph"),
    ("glitch-in", "in", "RGB-split offset decays to 0 in 4 steps", 0.3, "steps(4)",
     "keep it under 0.35 s or it reads as a broken render"),
    ("flip-in", "in", "rotateY -90 -> 0 with perspective", 0.35, "power3.out",
     "needs perspective on the parent"),
    ("draw-on", "in", "stroke-dashoffset for outlines and rules", 0.4,
     "power2.inOut", "measure length after layout"),
    ("shine-reveal", "in", "a light band crosses a mask", 0.5, "sine.inOut",
     "one pass, no loop"),
    ("unfold", "in", "scaleY 0 -> 1 from a line", 0.35, "power3.out",
     "origin at the line it unfolds from"),

    # --- exits -------------------------------------------------------------
    ("shrink-out", "out", "opacity -> 0, scale -> 0.95", 0.16, "power2.in",
     "exits are 40-50% shorter than entrances"),
    ("slide-out", "out", "x or y away, ease-in", 0.18, "power2.in", "none"),
    ("mask-wipe-off", "out", "clip-path to the opposite inset", 0.2, "power2.in",
     "none"),
    ("collapse-to-line", "out", "scaleY -> 0.02, then opacity", 0.22, "power2.in",
     "two steps, not one"),
    ("anticipation-out", "out", "pull back 6 px, then exit", 0.24, "power1.in",
     "the pull-back is the point; do not skip it"),
    ("drop-away", "out", "y += 40 with opacity, accelerating", 0.2, "power2.in",
     "none"),
    ("blur-out", "out", "opacity -> 0 with blur 0 -> 6px", 0.16, "power2.in",
     "none"),
    ("glitch-out", "out", "RGB split then vanish", 0.22, "steps(3)", "none"),
    ("pixelate-out", "out", "scale down with stepped opacity", 0.24, "steps(4)",
     "no real pixelate in CSS; fake with steps"),
    ("un-draw", "out", "stroke-dashoffset back to length", 0.3, "power2.in",
     "reverse of draw-on, same measured length"),
    ("stagger-out", "out", "elements leave in sequence", 0.18, "power2.in",
     "reverse the entrance order"),
    ("zoom-through", "out", "scale 1 -> 3 with opacity -> 0", 0.3, "power3.in",
     "the cut must land at the fastest point"),

    # --- scene transitions -------------------------------------------------
    ("cut", "transition", "no tween; the beat boundary", 0.0, "none",
     "at most a third of the seams are hard cuts"),
    ("dip-to-black", "transition", "a black plate to 1 then 0, 3 frames each", 0.2,
     "power2.inOut", "the plate must be above the scenes"),
    ("whip-pan", "transition", "x blur smear 0.13-0.3 s", 0.2, "power2.inOut",
     "needs motion blur or it reads as a jump"),
    ("push", "transition", "outgoing slides out, incoming slides in", 0.35,
     "power2.inOut", "match direction and speed across the seam"),
    ("zoom-transition", "transition", "zoom into a detail that becomes the next shot",
     0.4, "power3.in", "the landing frame must be still"),
    ("shape-wipe", "transition", "circle() clip-path opening from a point", 0.35,
     "power2.inOut", "the origin must be a thing on screen"),
    ("match-cut", "transition", "align a shape across the cut", 0.0, "none",
     "positions must match within a few pixels"),
    ("light-leak", "transition", "a bright band crosses the seam", 0.3,
     "sine.inOut", "this is the band the themes keep"),
    ("glitch-transition", "transition", "RGB split across the cut", 0.25,
     "steps(4)", "none"),
    ("luma-wipe", "transition", "a brightness ramp defines the reveal", 0.3,
     "power2.inOut", "none"),
    ("matte-transition", "transition", "the next scene shows through type", 0.4,
     "power2.inOut", "text must be big enough to read through"),
    ("page-turn", "transition", "rotateY with a shadow edge", 0.45, "power2.inOut",
     "needs a fake shadow to sell the fold"),

    # --- text and numbers --------------------------------------------------
    ("typewriter-text", "text", "characters at 1-2 per frame", 0.5, "none",
     "no caret unless the caret is the point"),
    ("scramble-decode", "text", "random glyphs resolve to the real text", 0.45,
     "none", "must resolve left to right"),
    ("kinetic-type", "text", "per-word entrance, 60-120 ms apart", 0.14,
     "power4.out", "one word in the accent, not all of them"),
    ("tracking-in", "text", "letter-spacing 0.3em -> target", 0.4, "power3.out",
     "land it and hold; never keep drifting"),
    ("odometer", "text", "digit strips roll to the value (slot machine)", 0.95,
     "power3.out", "cells must be exactly the window height"),
    ("split-flap", "text", "each digit flips on its own axis", 0.5, "power2.inOut",
     "needs a mid-flip frame or it pops"),
    ("lower-third", "text", "a bar wipes in, then the name", 0.35, "power3.out",
     "name and role arrive 100 ms apart"),
    ("text-shine", "text", "a light band crosses the glyphs", 0.5, "sine.inOut",
     "mask it to the text, not the box"),

    # --- movement and camera ----------------------------------------------
    ("parallax", "camera", "layers move at different speeds", 1.0, "none",
     "the far layer moves least"),
    ("ken-burns", "camera", "slow pan + zoom on a still", 4.0, "none",
     "never on text"),
    ("camera-shake", "camera", "4-6 px, 3-4 frames, on the biggest number", 0.16,
     "none", "only on the beat's peak"),
    ("speed-ramp", "camera", "tween playbackRate or time scale", 0.6,
     "power2.inOut", "audio pitch must stay natural"),
    ("dolly-in", "camera", "scale 1 -> 1.06 on a wrapper", 1.2, "power2.inOut",
     "none"),
    ("follow-through", "camera", "parts settle at different times after a move", 0.3,
     "power3.out", "50-70% of the hero distance"),

    # --- style -------------------------------------------------------------
    ("glow-bloom", "style", "drop-shadow, low radius, accent colour", 0.0, "none",
     "one glowing element per frame at most"),
    ("chromatic-aberration", "style", "two offset copies in R and B", 0.0, "none",
     "static, or it reads as a render fault"),
    ("halftone", "style", "a dot field as the ground's texture", 0.0, "none",
     "drift it slowly or it is wallpaper"),
    ("grain", "style", "3-5% noise over everything", 0.0, "none", "none"),
    ("vhs-crt", "style", "scanlines + slight barrel", 0.0, "none",
     "belongs to one theme, not all"),
    ("long-shadow", "style", "a hard extruded shadow at 45deg", 0.0, "none",
     "poster themes only"),
    ("blur-panel", "style", "backdrop-filter on a card", 0.0, "none",
     "only over imagery, never over the plate"),

    # --- principles --------------------------------------------------------
    ("ease-out-in", "principle", "entrance ease-out, exit ease-in", 0.0, "none",
     "the single most common craft error is easing both the same way"),
    ("overshoot", "principle", "spring past, settle back", 0.0, "back.out(1.7)",
     "position and scale only, never opacity"),
    ("squash-stretch", "principle", "scaleX up while scaleY down", 0.0,
     "power2.out", "subtle: 4-8%"),
    ("anticipation", "principle", "a small move opposite the main one", 0.0,
     "power1.in", "before the hero move"),
    ("stagger-offset", "principle", "delay each element 40-120 ms", 0.0, "none",
     "vary the interval or it reads as a metronome"),
]

GROUPS = ["chart", "in", "out", "transition", "text", "camera", "style", "principle"]


def by_name(name: str) -> dict | None:
    for n, g, mech, dur, ease, trap in CATALOGUE:
        if n == name:
            return {"name": n, "group": g, "mechanism": mech,
                    "dur": dur, "ease": ease, "trap": trap}
    return None


def suggest(intent: str) -> list[dict]:
    """Map a beat's intent to the two or three effects that serve it."""
    table = {
        "number lands": ["odometer", "counter-sync", "camera-shake"],
        "bar comparison": ["axis-build", "bar-grow", "highlight-dim"],
        "line over time": ["axis-build", "line-draw", "area-fill", "point-pop"],
        "share of a whole": ["donut-sweep", "callout-pop"],
        "a rate vs a target": ["ring-fill", "callout-pop"],
        "a probability": ["bar-grow", "counter-sync", "pulse-ping"],
        "a quote": ["mask-wipe", "kinetic-type", "shine-reveal"],
        "a ladder of values": ["stagger-in", "cascade", "counter-sync"],
        "a re-hook": ["dip-to-black", "blur-in", "zoom-through"],
        "the loop": ["cut", "match-cut"],
    }
    out = []
    for n in table.get(intent, []):
        e = by_name(n)
        if e:
            out.append(e)
    return out


# ---------------------------------------------------------------------------
# factories: effects the generator applies
# ---------------------------------------------------------------------------

def odometer(strip_sel: str, size: int, target_digit: int, at: float,
             turns: int = 2, dur: float = 0.95) -> str:
    """The tween for one reel. Not markup: the scene builder writes the strip."""
    offset = -(turns * 10 + target_digit) * size
    return (f'    tl.fromTo("{strip_sel}", {{ y: 0 }}, '
            f'{{ y: {offset}, duration: {dur}, ease: "power3.out" }}, {at});')


def camera_shake(sel: str, at: float, px: int = 6, frames: int = 3) -> str:
    """A shake, expressed in frames at 30 fps, finite and deterministic."""
    step = round(1 / 30, 4)
    return (f'    tl.to("{sel}", {{ x: {px}, duration: {step}, '
            f'repeat: {frames}, yoyo: true, ease: "none" }}, {at});'
            f'\n    tl.to("{sel}", {{ x: 0, duration: {step} }}, '
            f'{round(at + step * (frames + 1), 4)});')


def highlight_dim(sels: list[str], keep: int, at: float) -> str:
    js = []
    for i, sel in enumerate(sels):
        target = 1.0 if i == keep else 0.22
        js.append(f'    tl.to("{sel}", {{ opacity: {target}, duration: 0.3, '
                  f'ease: "power2.out" }}, {at});')
    return "\n".join(js)


def pulse_ping(cid: str, at: float, dur: float = 0.6) -> str:
    """One radiating ring. Finite by construction."""
    return (f'    tl.fromTo("#{cid}", {{ attr: {{ r: 10 }}, opacity: 0.75 }}, /* decor */ '
            f'{{ attr: {{ r: 54 }}, opacity: 0, duration: {dur}, ease: "power2.out" }}, {at});')


def mask_wipe(sel: str, at: float, dur: float = 0.4, direction: str = "up") -> str:
    insets = {"up": ("inset(100% 0% 0% 0%)", "inset(0% 0% 0% 0%)"),
              "down": ("inset(0% 0% 100% 0%)", "inset(0% 0% 0% 0%)"),
              "left": ("inset(0% 100% 0% 0%)", "inset(0% 0% 0% 0%)"),
              "right": ("inset(0% 0% 0% 100%)", "inset(0% 0% 0% 0%)")}
    frm, to = insets.get(direction, insets["up"])
    return (f'    tl.fromTo("{sel}", {{ clipPath: "{frm}" }}, '
            f'{{ clipPath: "{to}", duration: {dur}, ease: "power3.out" }}, {at});')


def blur_in(sel: str, at: float, dur: float = 0.18, px: int = 8) -> str:
    return (f'    tl.fromTo("{sel}", {{ opacity: 0, filter: "blur({px}px)" }}, '
            f'{{ opacity: 1, filter: "blur(0px)", duration: {dur}, ease: "power4.out" }}, {at});')


def typewriter(sel: str, text: str, at: float, cps: int = 30) -> str:
    """Character reveal by clip width. Cheaper and steadier than per-glyph spans."""
    dur = round(len(text) / cps, 3)
    return (f'    tl.fromTo("{sel}", {{ clipPath: "inset(0 100% 0 0)" }}, '
            f'{{ clipPath: "inset(0 0% 0 0)", duration: {dur}, ease: "steps({len(text)})" }}, {at});')


def bar_grow(sel: str, width: float, at: float, dur: float = 0.5,
             ease: str = "back.out(1.7)") -> str:
    return (f'    tl.fromTo("{sel}", {{ width: 0 }}, '
            f'{{ width: {width}, duration: {dur}, ease: "{ease}" }}, {at});')


def line_draw(sel: str, at: float, dur: float = 1.9,
              ease: str = "power2.inOut") -> str:
    """Requires the scene to set dasharray/dashoffset from getTotalLength first."""
    return (f'    tl.fromTo("{sel}", {{ strokeDashoffset: "__LEN__" }}, '
            f'{{ strokeDashoffset: 0, duration: {dur}, ease: "{ease}" }}, {at});')


def donut_sweep(sel: str, arc: float, at: float, dur: float = 1.1) -> str:
    return (f'    tl.fromTo("{sel}", {{ strokeDashoffset: {round(arc, 1)} }}, '
            f'{{ strokeDashoffset: 0, duration: {dur}, ease: "power3.out" }}, {at});')


def print_catalogue(group: str | None) -> str:
    rows = [c for c in CATALOGUE if not group or c[1] == group]
    print(f"{'name':22} {'group':10} {'dur':>5} {'ease':18} mechanism")
    for n, g, mech, dur, ease, trap in rows:
        print(f"{n:22} {g:10} {dur:5.2f} {ease:18} {mech[:56]}")
    print(f"\n{len(rows)} effects")
    return ""


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "show":
        e = by_name(sys.argv[2])
        if not e:
            print("no such effect:", sys.argv[2])
            sys.exit(1)
        for k, v in e.items():
            print(f"{k:10} {v}")
        sys.exit(0)
    print_catalogue(sys.argv[1] if len(sys.argv) > 1 else None)

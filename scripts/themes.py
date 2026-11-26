#!/usr/bin/env python3
"""
themes.py — three motion-graphics systems for the same data.

A theme is not a palette swap. Each one changes what the decoration is, how data is
drawn, how type behaves, and what the guaranteed motion is. The beat plan, the
timings, the safe rect, the source lines and the captions contract are identical, so
three cuts of the same story can be compared on craft rather than on content.

    broadcast  editorial news desk: tinted plates, light sweeps, filled bars
    terminal   data terminal: scanlines, a scrolling ticker, segmented readouts
    poster     kinetic poster: rotated slabs, oversized numerals, halftone

Every theme exposes the same three surfaces:

    css(accent)                  extra styles for the scene
    energy(scene, beat, accent)  (markup, js) decoration + guaranteed motion
    bars_css(accent)             how a bar chart is drawn in this theme

`scenes.py` calls them; adding a fourth theme means adding one entry to THEMES.
"""

from __future__ import annotations

INK = "#FFFFFF"

THEME_NAMES = ("broadcast", "terminal", "poster")


# ---------------------------------------------------------------------------
# A. broadcast — the editorial default
# ---------------------------------------------------------------------------

def _broadcast_css(accent: str) -> str:
    return f"""
    .theme-mark {{ display: none; }}
    .bars-seg {{ display: none; }}
"""


def _broadcast_energy(scene, beat, accent):
    """Two light sweeps, addressed by id.

    `:nth-of-type` counts elements of the same *tag*, not of the same class, so
    `.sweep:nth-of-type(2)` matched the second <div> in the scene, not the second
    sweep. That is the bug this replaces: an id is unambiguous.
    """
    dur = float(beat["duration"])
    markup = (
        '  <div class="sweep" id="bsweep1" data-layout-ignore></div>'
        '\n  <div class="sweep" id="bsweep2" data-layout-ignore></div>'
    )
    js = (
        f'    tl.fromTo("#bsweep1", {{ x: -300, opacity: 0 }}, '
        f'{{ x: 1500, opacity: 1, duration: 1.5, ease: "sine.inOut" }}, 0.1);'
        f'\n    tl.to("#bsweep1", {{ opacity: 0, duration: 0.2 }}, 1.6);'
        f'\n    tl.fromTo("#bsweep2", {{ x: -300, opacity: 0 }}, '
        f'{{ x: 1500, opacity: 1, duration: 1.5, ease: "sine.inOut" }}, {round(dur * 0.55, 2)});'
        f'\n    tl.to("#bsweep2", {{ opacity: 0, duration: 0.2 }}, {round(dur * 0.55 + 1.5, 2)});'
    )
    return markup, js


# ---------------------------------------------------------------------------
# B. terminal — a live data readout
# ---------------------------------------------------------------------------

TICKER = [
    "NASDAQ 22,713 -4.30", "S&P 500 6,991 -2.92", "SOX 7,842 -7.63",
    "NVDA 141.61 -14.2", "KOSPI 4,697 -6.16", "TAIEX 27,410 -4.80",
    "BTC 58,400 -25.0", "CORE PCE 3.3", "FEDWATCH 97.8", "SPX27 8,150",
]


def _terminal_css(accent: str) -> str:
    return f"""
    .theme-mark {{ display: none; }}
    /* scanlines: a fixed texture over the plate, drifting upward */
    .scan {{
      position: absolute; inset: -10%; z-index: 1; opacity: 0.20; pointer-events: none;
      background: repeating-linear-gradient(
        to bottom, rgba(255,255,255,0.16) 0 1px, transparent 1px 4px);
    }}
    /* the ticker strip: the guarantee that the frame is never still */
    .ticker {{
      position: absolute; left: 0; right: 0; top: 1268px; height: 44px; overflow: hidden;
      border-top: 1px solid rgba(255,255,255,0.14);
      border-bottom: 1px solid rgba(255,255,255,0.14); z-index: 2;
    }}
    .ticker-track {{ position: absolute; top: 0; left: 0; white-space: nowrap;
      font-family: "Inter", sans-serif; font-weight: 700; font-size: 26px;
      letter-spacing: 0.10em; line-height: 44px; color: {accent}; opacity: 0.85; }}
    .ticker-track span {{ padding-right: 44px; }}
    /* corner brackets */
    .brk {{ position: absolute; width: 34px; height: 34px; border-color: {accent};
      border-style: solid; border-width: 0; z-index: 2; opacity: 0.8; }}
    .brk.tl {{ left: 96px; top: 190px; border-left-width: 2px; border-top-width: 2px; }}
    .brk.tr {{ right: 96px; top: 190px; border-right-width: 2px; border-top-width: 2px; }}
    .brk.bl {{ left: 96px; bottom: 640px; border-left-width: 2px; border-bottom-width: 2px; }}
    .brk.br {{ right: 96px; bottom: 640px; border-right-width: 2px; border-bottom-width: 2px; }}
    /* a block cursor that blinks on the beat line */
    .cursor {{ position: absolute; background: {accent};
      z-index: 4; opacity: 0.9; border-radius: 1px; }}
    /* readout strip under the beat line */
    .readout {{ position: absolute; left: 126px; top: 400px; width: 648px; z-index: 3;
      font-family: "Inter", sans-serif; font-weight: 700; font-size: 24px;
      letter-spacing: 0.14em; color: rgba(255,255,255,0.5); }}
    .readout b {{ color: {accent}; font-weight: 800; }}
    /* segmented bars: data as discrete cells, not a smooth fill */
    .bartrack {{ background: transparent !important; }}
    .barfill {{ background-image: repeating-linear-gradient(
      to right, {accent} 0 16px, transparent 16px 22px) !important;
      background-color: transparent !important; }}
    .barcap {{ background: {accent} !important; width: 4px !important; }}
    .beat-text {{ font-family: "Inter", sans-serif !important; font-weight: 800 !important;
      letter-spacing: 0.02em !important; text-transform: none !important;
      /* the prompt glyph gets its own column, so the blinking caret that follows it
         can never land on a letter */
      padding-left: 76px !important; }}
    /* the hook gets the same gutter: prompt 126-166, caret 172-188, copy from 202 */
    .hook-band {{ padding-left: 76px; }}
    /* the prompt is drawn, not part of the copy: it is decoration with a fixed box */
    .prompt {{ position: absolute; left: 126px; top: 296px; width: 40px;
      font-family: "Inter", sans-serif; font-weight: 800; font-size: 52px;
      line-height: 1.05; color: {accent}; z-index: 4; }}
    .src {{ font-family: "Inter", sans-serif; letter-spacing: 0.04em; }}
    .src::before {{ content: "// "; color: {accent}; }}
    """


def _terminal_energy(scene, beat, accent):
    dur = float(beat["duration"])
    strip = "".join(f"<span>{t}</span>" for t in TICKER * 2)
    markup = f"""
  <div class="scan" id="scan" data-layout-ignore></div>
  <div class="ticker" data-layout-ignore><div class="ticker-track" id="ticker">{strip}</div></div>
  <div class="brk tl" data-layout-ignore></div><div class="brk tr" data-layout-ignore></div>
  <div class="brk bl" data-layout-ignore></div><div class="brk br" data-layout-ignore></div>
  <div class="prompt" id="prompt" data-layout-ignore>&gt;</div>
  <div class="cursor" id="cursor" style="left:172px; top:292px; width:16px; height:62px"></div>
"""
    # The ticker scrolls for the whole beat and loops seamlessly because the list is
    # doubled: by the time the first copy leaves, the second is in its place.
    js = f"""
    tl.fromTo("#ticker", {{ x: 0 }}, {{ x: -1560, duration: {round(dur * 0.9, 2)}, ease: "none" }}, 0);
    tl.fromTo("#scan", {{ y: 0 }}, {{ y: 40, duration: {round(dur, 2)}, ease: "none" }}, 0);
    tl.fromTo("#cursor", {{ opacity: 0.95 }}, {{ opacity: 0, duration: 0.24, yoyo: true, // decor
      repeat: {max(1, int(dur / 0.48))}, ease: "steps(1)" }}, 0);
"""
    return markup, js


# ---------------------------------------------------------------------------
# C. poster — oversized, rotated, printed
# ---------------------------------------------------------------------------

def _poster_css(accent: str) -> str:
    return f"""
    .theme-mark {{ display: none; }}
    /* halftone dots, drifting: texture with visible motion */
    .dots {{
      position: absolute; inset: -15%; z-index: 1; opacity: 0.16;
      background-image: radial-gradient(#FFFFFF 1.2px, transparent 1.3px);
      background-size: 18px 18px;
    }}
    /* big ghost numerals behind the content */
    .ghost {{
      position: absolute; z-index: 0; font-family: "Barlow", sans-serif; font-weight: 900;
      font-size: 460px; line-height: 0.8; color: {accent}; opacity: 0.10;
      letter-spacing: -20px; white-space: nowrap;
    }}
    /* rotated accent bars: the poster's signature */
    .pbar {{ position: absolute; z-index: 1; background: {accent}; opacity: 0.85; }}
    .beat-text {{
      font-size: 58px !important; line-height: 1.0 !important;
      letter-spacing: -2.0px !important; text-shadow: 0 4px 0 rgba(0,0,0,0.45);
    }}
    /* a filled block behind every bar, poster style */
    .bartrack {{ height: 46px !important; background: rgba(255,255,255,0.10) !important; }}
    .barfill {{ height: 46px !important; }}
    .barcap {{ height: 60px !important; top: -7px !important; width: 10px !important; }}
    .barval {{ font-size: 82px !important; }}
    .src {{ letter-spacing: 0.02em; }}
"""


def _poster_energy(scene, beat, accent):
    dur = float(beat["duration"])
    ghost = scene.get("ghost") or "24"
    markup = f"""
  <div class="dots" id="dots" data-layout-ignore></div>
  <div class="ghost" id="ghost" style="left:-40px; top:640px" data-layout-ignore>{ghost}</div>
  <div class="pbar" id="pbar1" data-layout-ignore style="left:-160px; top:1268px; width:1500px; height:54px;
       transform:rotate(-8deg)"></div>
  <div class="pbar" id="pbar2" data-layout-ignore style="left:-160px; top:1352px; width:1500px; height:16px;
       transform:rotate(-8deg); opacity:0.45"></div>
"""
    js = f"""
    tl.fromTo("#dots", {{ y: 0 }}, {{ y: 54, duration: {round(dur, 2)}, ease: "none" }}, 0);
    tl.fromTo("#ghost", {{ y: 40, opacity: 0 }}, {{ y: -40, opacity: 0.10,
      duration: {round(dur, 2)}, ease: "none" }}, 0);
    tl.fromTo("#pbar1", {{ x: -420, skewX: 0 }}, {{ x: 60, duration: 0.7,
      ease: "power3.out" }}, 0.05);
    tl.to("#pbar1", {{ x: 150, duration: {round(max(dur - 0.7, 0.4), 2)}, ease: "none" }}, 0.75);
    tl.fromTo("#pbar2", {{ x: 300 }}, {{ x: -120, duration: {round(dur, 2)}, ease: "none" }}, 0);
"""
    return markup, js


THEMES = {
    "broadcast": {"css": _broadcast_css, "energy": _broadcast_energy,
                  "label": "Editorial news desk"},
    "terminal": {"css": _terminal_css, "energy": _terminal_energy,
                 "label": "Live data terminal"},
    "poster": {"css": _poster_css, "energy": _poster_energy,
               "label": "Kinetic poster"},
}


def get(name: str) -> dict:
    if name not in THEMES:
        raise SystemExit(f"themes: unknown theme '{name}' (have: {', '.join(THEMES)})")
    return THEMES[name]

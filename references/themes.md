# Themes — three motion-graphics systems for one story

A theme is not a palette swap. It changes what the decoration is, how data is drawn,
how the type behaves, and which motion is guaranteed. The beat plan, the timings, the
safe rect, the source lines and the caption contract are identical across themes, so
three cuts of the same script can be compared on craft instead of content.

```json
// spec.json
{ "theme": "broadcast" }   // broadcast | terminal | poster
```

```bash
python scripts/scenes.py --spec spec.json --beats beats.resolved.json --out .
```

## The three

### A. broadcast — editorial news desk

The house default. Dark tinted plate per beat, light sweeps crossing the frame,
filled bars with a live white cap, a progress rail under the story.

| Element | Behaviour |
|---|---|
| Ground | a tinted plate per beat (`#1A0710` red, `#04150F` mint, `#170F05` amber, `#08101F` blue, `#120A1E` violet) |
| Guaranteed motion | a light sweep every ~1.9 s |
| Data | solid fills that overshoot and settle (`back.out`) |
| Type | Barlow 900, tight tracking |
| Reads as | a broadcast package: calm, authoritative, legible |

### B. terminal — live data readout

A market terminal. Scanlines over the plate, a scrolling ticker of instrument levels,
corner brackets, a blinking cursor, and bars drawn as discrete segments.

| Element | Behaviour |
|---|---|
| Ground | near-black, scanlines drifting upward |
| Guaranteed motion | the ticker scrolls continuously; a cursor blinks on the beat |
| Data | segmented fills (16 px on, 6 px off) so a value reads as cells |
| Type | Inter 800, sentence case, prefixed `> ` |
| Reads as | a live feed: busy, technical, current |

### C. poster — kinetic poster

Print. Halftone dots drifting, a giant ghost numeral behind the content, rotated
accent bars slicing the lower third, oversized numerals.

| Element | Behaviour |
|---|---|
| Ground | near-black with a halftone dot field |
| Guaranteed motion | two rotated bars counter-travel for the whole beat; the ghost numeral drifts |
| Data | tall filled blocks (46 px) with a thick cap |
| Type | Barlow 900 at 58-62 px, hard shadow |
| Reads as | a designed poster: bold, graphic, loud |

## What every theme must obey

These are not negotiable, and `themes.py` cannot opt out of them:

- **The safe rect.** `x 126..780`, `y 288..1248`. Decoration may bleed; text may not.
- **The caption band.** `y 1116..1240` belongs to the captions. A theme's decorated
  elements start below `1268` or stay above `1116`.
- **The brand bug.** Top-right, `top 214`. A theme that puts a strip at `y 232` (the
  terminal ticker did, once) collides with it.
- **Contrast.** WCAG on every text/background pair. A red `#FF4D4D` on an amber slab
  measured 2.95:1 and failed by 0.05 — the fix is a brighter red on decoration, not a
  dimmer rule.
- **Determinism.** No `Date.now()`, no timers, no `Math.random()`. Every tween is a
  function of timeline time.
- **One decoration pass.** A theme adds markup and tweens; it never re-times a scene.

## Adding a fourth theme

1. Add three functions to `scripts/themes.py`: `_<name>_css(accent)`,
   `_<name>_energy(scene, beat, accent)`, and an entry in `THEMES` with a `label`.
2. `css()` returns styles only. `energy()` returns `(markup, js)`; the js is appended
   to the scene timeline, so use absolute seconds inside the beat.
3. Put every decorative element on `data-layout-ignore`. The layout audit treats any
   text it can see as content it must protect; a ticker is texture, not copy.
4. Run `check` until `layout`, `contrast` and `runtime` are all zero errors.
5. Render 12 s and measure: `python measure_energy.py` should show motion above 1.4
   and colour above 2%.

## Measuring "is it engaging"

`measure_energy.py` reports, per second, the mean absolute frame difference and the
share of coloured pixels. Calibrate against a known-dynamic clip:

| Clip | motion mean | colour |
|---|---|---|
| a dense synthetic test pattern | 2.81 | 99% |
| broadcast | 1.59 | 2.8% |
| poster | 1.68 | 7.1% |
| terminal | 1.79 | 4.1% |
| the first austere cut (rejected) | 0.15 | 1.5% |

The first cut scored 0.15 with 76 of 77 seconds effectively still. That is what "not
engaging" looks like as a number. A moving graphic short wants motion above ~1.4 and
no run of more than about 1 s without a change.

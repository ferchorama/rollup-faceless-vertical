# Themes — four skins for one story

A theme changes what the decoration is, how the type behaves, and which motion is
guaranteed. It does **not** change the running order or the arrangement: the sections come
from the `format` ([formats.md](formats.md)), what is visually in charge comes from the
`treatment`, and how a graphic is drawn comes from the `variant`.

That split is deliberate. A theme can only restyle the parts a scene already has, so four
themes over one beat plan used to produce four versions of the same film. Structure now
lives in three places a theme cannot touch, which is what makes two cuts of one script
differ without changing a word.

```json
// spec.json
{ "theme": "broadcast" }   // broadcast | terminal | poster | harvest
```

```bash
python scripts/build_film.py --spec 4-cuts/FINAL/film-settings.json --beats 2-voice/beats.json --out .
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

These are not negotiable, and a theme cannot opt out of them:

- **The safe rect.** `x 126..780`, `y 288..1248` (the numbers every component uses and
  `qc.py overlap`/`edge` measure). Decoration may bleed; text may not.
- **The caption band.** `y 1116..1240` belongs to the captions. A theme's decorated
  elements start below `1268` or stay above `1116`.
- **The brand bug.** Top-right, `top 214`. A theme that puts a strip at `y 232` (the
  terminal ticker did, once) collides with it.
- **Contrast.** WCAG on every text/background pair. A red `#FF4D4D` on an amber slab
  measured 2.95:1 and failed by 0.05 — the fix is a brighter red on decoration, not a
  dimmer rule.
- **Determinism.** No `Date.now()`, no timers, no `Math.random()`. Every tween is a
  function of timeline time.
- **One decoration pass.** A theme adds markup and style; it never re-times a scene and never
  moves content.

## Adding a fourth theme

1. Add the name in two places: `THEME_NAMES` in `scripts/build_film.py` and `ThemeName` in
   `remotion/src/lib/types.ts`.
2. Add its `Look` to `LOOKS` in `remotion/src/themes/looks.ts` (bar fill, cap, track, value
   and source styling), and its decoration to `remotion/src/themes/ThemeDecor.tsx` as pure
   functions of `t`.
3. Put every decorative element on `data-layout-ignore`. The layout audit treats any
   text it can see as content it must protect; a ticker is texture, not copy.
4. `npx tsc --noEmit` in `remotion/`, then `python scripts/qc.py overlap --project .` for the
   safe zone and `python scripts/qc.py static --project .` for the name.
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

### D. harvest — warm seasonal card

A warm look for holiday and seasonal stories. An amber wash over the photo, twelve
CSS leaves falling at different speeds, a plaid table runner under the caption rail
(`y 1290`) that travels sideways, an accent underline under every beat line and
rounded gradient bars.

| Element | Behaviour |
|---|---|
| Ground | the beat photo under a warm wash; keep beat grounds in the amber/red family |
| Guaranteed motion | leaves fall continuously; the runner travels; never a looping light band |
| Data | rounded bars with an amber-to-orange gradient |
| Type | Barlow 900 in warm white with a brown drop shadow |
| Reads as | a warm, friendly holiday card |

### Spec-driven ticker

The terminal ticker reads `spec.ticker` (a list of short strings such as
`"TG21 $57.3K"`). Feed it the story's own series; the built-in instrument list is only a
fallback. `qc.py static` takes the known theme names from the same tuple in
`build_film.py`, so a new theme is recognised as soon as it is registered in both files.

### Terminal gutter

The terminal draws a `>` prompt and a cursor at `x 126-188` beside the beat line, and
its beat text is wider (Inter 800, a 76 px indent). Give terminal a smaller
`text_scale` (about 0.82) when beat lines run to three lines, keep the hook source line
to one line, and leave the closing card without the prompt (the closer has no beat line).

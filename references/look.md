# Look — colour, type, motion, and the grid

Every number here is a decision taken back from a default. Change them
deliberately, not by accident.

## The ground

Near-black `#0B0B0F`, a 40 px grid at 4% white, 3% film grain. Flat: no gradient, no
glow, no vignette on the plate. The plate exists so white type has somewhere to sit,
not to look expensive.

## Colour

| Role | Hex | Where it may appear |
|---|---|---|
| Ground | `#0B0B0F` | everywhere |
| Ink | `#FFFFFF` | every word that is not a role below |
| Muted | `#9AA0A6` | labels, credits, source lines |
| Highlight | `#FFED00` | line 1 of the hook, the active caption word, the brand accent |
| Decline | `#FF4D4D` | a negative number and nothing else |
| Gain | `#2EE6A6` | a positive number, a target, the before-line |
| Neutral bar | `#3A3F4A` | the empty part of a bar, rails, tracks |
| Macro / same-day | `#FFB020` | amber chips for a release or a policy event |

One accent per frame does the work. If a frame has red, mint *and* amber competing,
it has no focal point.

**Contrast is measured, not judged.** `check` fails a text/background pair under 3:1
for large type and 4.5:1 for body. `#FF4D4D` on `#3A3F4A` is 2.99:1 and fails by
0.01 — that is why the decline red is `#FF4D4D` and not `#FF3B3B`, and why a number
never sits on a bar track.

## Type

Barlow for everything a viewer reads as news; Inter for labels, credits, numbers in
a table.

| Use | Family | Weight | Size (1080x1920) | Tracking |
|---|---|---|---|---|
| Hook line | Barlow | 900 | 84 px | -2.4 px |
| Beat text | Barlow | 900 | 56 px | -1.4 px |
| Captions | Barlow | 800 | 76 px (floor 72) | -1 px |
| Big number | Barlow | 900 | 46-62 px | 0 |
| Label | Inter | 700 | 28 px | 0.02 em |
| Credit / source | Inter | 600 | 28 px | 0 |
| Chip | Inter | 800 | 28-30 px | 0.06 em |

**No reading text under 28 px.** That is 2.6% of the short side, the floor `check`
enforces with `text_below_floor`. A source line at 22 px is unreadable on a phone and
the CLI will tell you so. Numbers use `font-variant-numeric: tabular-nums` so a count
does not jitter.

## Motion

A new visual beat every 3-5 s. Within a beat, one hero move and nothing else that
competes with it.

| Event | Move | Timing |
|---|---|---|
| A card or row arrives | `y 24 -> 0`, opacity 0 -> 1, `power4.out` | 0.22 s |
| A bar grows | width 0 -> value, `power3.out` | 0.42-0.5 s |
| A headline number lands | scale 1.0 -> 1.07 -> 1.0 | 0.16 s out, 0.16 s back |
| A stamp lands | scale 1.45 -> 1.0, rotate -14 -> -8, `power4.out` | 0.26 s |
| A line draws | traveling head on the real path, `power2.inOut` | 1.2-1.9 s |
| A chart fills | area opacity 0 -> 0.22 | 0.45 s |
| The re-hook | hard cut to a near-empty frame, then the question | 0 |

Rules that keep it from looking generated:

- **A landed title is dead still.** The motion moves to the next element.
- **No breathing, floating or pulsing loops.** A pulse is a single 0.15 s accent on a
  word that is being said, not a permanent heartbeat.
- **Exits are 40-50% shorter than entrances.**
- **Cuts land on the fastest frame of a move**, not between two static frames.
- **Springs only on position and size**, never on opacity or colour.
- **One move per beat.** Two competing moves look cheap.

## Frame 0 is special

Frame 0 is the thumbnail and the loop target. It has to be:

- the complete hook — box, chart, chip, stamp, all legible;
- free of captions (the box carries it);
- **complete at t=0**, with no element still arriving, or the loop has a seam.

Motion in the first three seconds comes from things that do not change the layout: a
head traveling along the line, an area filling under it, a stamp landing on top. A
rewatch still matches.

## The grid

```
y   96 .. 288     nothing (top chrome)
y  288 ..  840    hook box, beat text, chart top           x 120 .. 888
y  840 .. 1040    chart bottom, ladder, stack              x 120 .. 780
y 1040 .. 1096    source line                              x 120 .. 780
y 1096 .. 1248    captions                                 x 120 .. 780
y 1248 .. 1824    nothing (caption bar, handle, action rail)
```

The brand bug sits top-right at `width 280, top 214, right 96` (floor 270; 170 read too small, 2026-11-25), 90% opacity, visible
for the whole VO and off for the outro.

## Things this look must not become

- a black void with small elements floating in its middle (the grid and the type
  scale exist to prevent this);
- three cards in a row, or a KPI grid;
- a title over a dimmed screenshot;
- a purple or blue mesh gradient;
- everything centred, everything fading in at once;
- text that keeps moving after it lands;
- corner brackets and HUD readouts as decoration.

## Background photo (required, 2026-11-25)

Every beat has a real downloaded photo of what is being said (the person, the building, the
place, the object) behind everything, with a black tint of 60-75% (default 70%), a 3 px blur
and a slow 1.0 -> 1.08 push-in. The theme stays dominant: the photo sits at z-index 0 under
the theme's grounds, columns, ghost numerals and bars. Library: `backgrounds/` (see its
README). Gate: `qc.py emphasis` "background photo on every beat".

Topic match: pick each photo from the beat's own VO words. Year beats get the thing the year
is about (Tesla's factory for "2021, Tesla", a bear sculpture for a drawdown), not a generic
bitcoin photo. Tag the scene with `bg_topic` (spoken words the photo shows) and `bg_why`
(one line); `qc.py emphasis` checks the words are spoken in that beat, and the project's
SOURCES.md lists every segment's background with that line.

## Size floors

* Captions >= 72 px (default 76, Barlow 800, max 3 words per page; captions.py measures
  each word pill, padding + stroke included, so a page never wraps into the source line).
* The Rollup bug >= 270 px wide (default 280 at top 214, right 96), parked top-right for
  the whole film.

Caption tooling and alignment options: see tools.md section 3. Their 42-48 px caption size
is ALT only; our floor stays 72 px.

Beat headlines use `text-wrap: balance`, so a two-line headline never leaves one orphan word
("NVDA: RECORD DAY, HALF / GONE" becomes "NVDA: RECORD DAY, / HALF GONE").

## Hook chart geometry

`HOOK_PLOT_LEFT = 150`, `HOOK_PLOT_W = 600` (x 150-750, centred in the lower safe band
120-780), `HOOK_PT_INSET = 40` (first and last points 40 px inside the plot, so the dots, the
head's glow and the day labels never touch an edge). The day labels sit under their points,
and the chip is clamped to the plot (`w - 210`).

## Labels on marks

A tick label is centred on its tick: the tick is a zero-width anchor at `x_of(value)`,
the line is centred on it (`left: -w/2`), and the label is `left: 0; transform:
translateX(-50%)`. All labels of a scale share one baseline (`bottom: 100% + 22px`); a
second row is used only when two labels would overlap (greedy rows by estimated
width). Mark them `data-align-to` / `data-baseline-group` so `dom_audit.mjs` measures it.
The gauge track is 740 x 112 px so it fills the safe width instead of floating small.

## Highlight, not dim

With `"emphasis": "highlight"` the spoken item pops 1.08x with an accent glow and
brightness, then eases back; nothing is ever dimmed. Full-width rows get an accent ring
instead of a scale (no room inside the safe zone). Chart SVGs are never stretched:
viewBox = pixel size, so point markers stay round.

## Highlighter sweep (default highlight)

A translucent accent bar wipes in behind the spoken number/label (30 %, skewed, rounded,
0.3 s, left to right) with a small brightness lift, then wipes back out. Never an
outline or border on a highlight; never a big scale. `"highlight_strength": "strong"` keeps the 1.08 pop plus glow for films that want it.

## Logo anchoring

A logo is part of the data it names, so its position comes from that element, never
from free coordinates. The default layout (spec `"logo_layout": "hero"`) makes the
brand a card is about the anchor of that card, the way an icon leads a news card:

| Element the logo names | Slot (`data-slot`) | Role | Geometry |
|---|---|---|---|
| a step frame | `lead` | hero | in a left column of the frame (`data-col` = widest logo of the beat), centred in the column and on the whole frame (label + value + note); every frame of the beat is indented by column + 24 px, and the value type is fitted to the narrower text column |
| a counter row | `header` | hero | heads the row: left edge on the label's left edge, bottom 18 px above the label; the rows below move down by the logo's height |
| the stack (blocks) | `header` | hero | the stack's first line, in flow, left edge on the blocks' left edge, 18 px above the first block |
| the quote card | `header` | hero | the card's first line, in flow, 48 px above the quote mark (its glyph rises above its box) |
| a stat chip (the hook's "357 BTC FOR $100") | `left-of` | secondary | right edge 16 px left of the chip, centred on it |

Older cuts use `"logo_layout": "line"`: small marks on the label line (`row-end`, right
edge on the row's right edge, centred on the label line; `below`, under a quote credit;
roles `row`/`attribution` 92 px, `chip` 64 px). A hero logo never uses `row-end`.

* The row is picked by the spoken word: the frame, item or block whose `say` matches
  the logo's `logo_say`; `logo_row` picks one explicitly (CME on the "Top" row).
* The logo is written inside its host element (the row, the chip or the credit) and
  placed by CSS only. It moves with its row's entrance and lands exactly on its slot;
  no layout script, so every renderer puts it on the same pixel. Label line boxes are
  fixed (`.steplab` 34 px, `.clab` 36 px) for the same reason.
* **Optical size by role.** The box has a fixed area per role:
  sqrt(width x height) = 160 px for `hero` (Tesla 160x160, the El Salvador flag
  196x131, Mt. Gox 234x109, FTX 288x89, CME Group 408x63, CoinShares 418x61) and 112 px
  for `secondary` (the Bitcoin coin beside the hook chip). A square mark and a 6.5:1
  wordmark then carry the same weight. Never size logos by height alone. Floors:
  hero 150, secondary 100.
* **Several logos in one beat** use the same rule, so they form one column (Tesla and
  the El Salvador flag centred in one lead column on their two frames) or a row on one
  centre line. Never a scatter.
* **Entrance:** the mark flies in toward its slot (40 px, scale 0.6, a few degrees of
  rotation, `back.out`) on its spoken name and settles at x 0, scale 1, rotation 0.
* A lead column narrows the frame's text: keep step labels to about 22 characters
  and values to about 8 so the fitted value stays near 70 px or more. A stack or card
  that already names the brand in type is reworded so the mark carries the name.
* `qc.py logos` checks all of this from the rendered geometry (references/qc.md).

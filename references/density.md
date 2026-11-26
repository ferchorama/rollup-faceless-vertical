# Visual density — filling the frame, and the mistakes that cost a day

This file exists because the first several cuts of this pipeline were technically
correct and visually wrong. Every rule here is a defect that shipped at least once.

## The empty-frame problem

The measured safe rect is `x 126..780, y 288..1248` — 654 × 960. A beat that draws one
chart in the top third leaves the bottom 40% of the frame as black. On a phone that
reads as an unfinished slide, and it is the single most common criticism a faceless
short gets.

Fill the band, in this order of preference:

1. **Make the graphic bigger.** A bar row grows to 46 px tall with a 64 px cap. A
   2-row bar set uses a 330 px gap, not 146. A reel is 150 px, not 118.
2. **Add the elements the beat implies.** A line chart gets its axis, its area fill,
   a ping on the peak, and its source. A value beat gets the number, the label, the
   mark, and the context chip.
3. **Move content up.** Beat text at y 292, chart from 560, logo at 942, source at
   1064, captions from 1116. Every band is used.
4. **Never fill with decoration behind text.** A background bar that looks like a
   data series is worse than empty space: it makes the real chart unreadable.

## The skyline mistake

A "skyline" of tall accent bars behind a bar chart reads as a **second data series**.
A viewer cannot tell which bars are the measurement. That shipped once.

Rules that came out of it:

- Decoration behind content must be **blurred (≥6 px), low-opacity (≤0.18), and
  short** — a texture at the very bottom, never full-height columns behind a chart.
- No decorative shape may share a visual language with a data mark. Bars behind bars
  is the failure; a dot field or a drifting disc is not.
- If the decoration has an axis-like baseline, it will be misread as a chart.

## The looping diagonal band mistake

A bright diagonal band crossing the frame every 1.6 s, for the whole film, is a
screensaver. It also crosses the reading area on every pass.

What replaced it:

- The cross-frame band is a **transition**, not a texture. One at a beat entry, at
  most.
- Continuous motion comes from things that are *supposed* to move: a camera push, a
  drifting field, an orbiting light, the progress rail.
- If you can predict when the next piece of decoration will cross the screen, it is
  too regular.

## The camera mistake

A push on the element that holds the text moves the text out of the safe rect. The
layout audit failed it correctly, three times before the cause was obvious.

The fix, now permanent:

- `.bg` (scenery) carries the camera. `.stage` (content) does not move.
- Content is measured where it is drawn, so a push can never push a headline under
  the platform chrome.

## Logos: when a brand is named, its mark is on screen

A brand mentioned in the voice or the beat line **must** show its logo on that beat.
This is not decoration; it is the difference between a package and a slideshow.

The rules, all enforced in `logo_block()`:

| Rule | Why |
|---|---|
| Resolve the file at build time | a missing file becomes its text label, never a broken image |
| Fall back to the label at the same box | the layout does not shift between the two |
| **Never change the mark's shapes or brand colours** | a single dark ink may be set to white (the reversed colourway); a light chip only when that is impossible |
| One band of its own | `y 942`, below the chart, above the source line |
| Uniform scale, `object-fit: contain` | never stretched |
| Height 46 px inside a 74 px chip | reads as a mark, not a headline |

A dark NVIDIA wordmark on `#0B0B0F` is invisible. The answer is the white chip, not a
white version of the logo you drew yourself.

## Captions from the first word

The hook beat used to run caption-free because the hook box "carried it". It does not:
a muted viewer loses the most important sentence in the film.

- Captions start at `0.0` and run to the loop frame.
- The hook box lives at `y 292`; the captions at `y 1116`. They do not compete.
- Every word still has to match the script, digits as spoken words.

## The counter is a slot machine, not a blur

A count-up is arithmetic on screen; an odometer is a decision landing.

- One reel per digit, `0-9` repeated 12 times so a two-turn spin wraps seamlessly.
- The window and the cell are **the same px**. An `em` cell in a `px` window lands
  the strip between two digits and the number becomes unreadable.
- Stagger the reels left to right, 45 ms apart.
- A 6 px recoil on landing is the mechanical click, in motion.

## The gauge that could not be read

An arc gauge failed three ways at 9:16: tick labels collided, the needle pointed away
from its own value, and the arc fill overshot the marker.

`build_gauge()` is now a horizontal measure:

- the track is the scale, with a labelled tick at each reference point
- the fill stops exactly at the value; the marker sits on its edge
- tick labels alternate rows so two near ticks never collide
- the value is a big number under the track, where there is room for it

## Density checklist before a render

- [ ] No band of the safe rect is empty for a whole beat.
- [ ] The biggest graphic is at least 40% of the frame's height.
- [ ] Every named brand shows its mark or its label.
- [ ] Captions are present from the first spoken word.
- [ ] Motion never stops: camera, field, discs, rail, and a finite emphasis per beat.
- [ ] No decoration resembles a data mark.
- [ ] No decoration crosses the frame on a predictable metronome.

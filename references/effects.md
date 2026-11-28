# Effects — the catalogue, and what each beat uses

Every named effect, with the recipe that produces it in this template. The catalogue lives
in `scripts/fx.py` as a **reference list** an agent can look up — name, group, mechanism,
duration, ease, trap. It is not code that runs: the picture is React, rendered frame by
frame, so an effect is a function of `useCurrentFrame()`, not a tween someone starts.

```bash
python scripts/fx.py                 # everything
python scripts/fx.py chart           # one group
python scripts/fx.py show odometer   # one effect: mechanism, duration, ease, trap
```

Groups: `chart`, `in`, `out`, `transition`, `text`, `camera`, `style`, `principle`.

## Pick by intent, not by novelty

```python
import fx
fx.suggest("number lands")   # -> odometer, counter-sync, camera-shake
```

| The beat says | The effects that serve it |
|---|---|
| a number lands | odometer, counter-sync, camera-shake |
| bar comparison | axis-build, bar-grow, spoken-order emphasis |
| a line over time | axis-build, line-draw, area-fill, point-pop |
| a share of a whole | donut-sweep, callout-pop |
| a rate vs a target | ring-fill, callout-pop |
| a probability | bar-grow, counter-sync, pulse-ping |
| a quote | mask-wipe, kinetic-type, shine-reveal |
| a ladder of values | stagger-in, cascade, counter-sync |
| a re-hook | dip-to-black, blur-in, zoom-through |
| the loop | cut, match-cut |

## What this pipeline ships

The beat's `type` decides which scene component draws it; the beat's `variant` decides the
arrangement; the beat's `treatment` decides what is visually in charge. Effects follow from
those three, so the same data can be drawn six different ways.

| Scene type | Variants | Effects actually applied |
|---|---|---|
| `hook` | — | axis-build, line-draw with a travelling head, area-fill, point-pop (staggered), pulse-ping on the peak, stamp landing, chip pop |
| `bars` | `rows`, `columns`, `lollipop` | track fade-in, grow with overshoot, live cap, camera-shake on the worst row, spoken-order emphasis |
| `counter` | `rows`, `hero`, `split` | odometer reels (2 turns, staggered, recoil); `hero` fits one number to the band |
| `step` | — | rail build, staggered rise with dot pop |
| `gauge` | — | track build, fill to value, marker ride, tick stagger, finite emphasis |
| `prob` | — | bar grow, stripe sweep, chip pop |
| `stack` | — | staggered block landing with scale |
| `quote` | — | mask-wipe, credit rise, mark pulse |
| `closer` | — | brand lockup, forward-looking card |
| all beats | — | camera push on scenery (breathes with the voice), drifting field, orbiting discs, entry flash, progress rail |

## The traps that matter here

- **Everything is a function of the timeline.** `useCurrentFrame()` is the only clock. A
  `setTimeout`, a CSS transition or a timer means the frame is not reproducible, and the
  renderer seeks frames out of order: the effect either never appears or appears in the
  wrong place.
- **No `Math.random()`.** The renderer may evaluate a frame more than once. Use `rnd(i, seed)`
  from `lib/anim.ts`, which is deterministic.
- **Two animations on one property silently fight.** If an entrance and a highlight both write
  `transform`, the later one wins for the whole frame. Compose one string per property.
- **Animate `transform` and `opacity`, not layout.** Width, height, top and left force a
  reflow per frame and are measurably slower at 1920x1080.
- **Blur is expensive per glyph.** Blur a wrapper, never every character span.
- **Type never moves after it lands.** The motion moves on to the next element; a title that
  keeps drifting after it lands is the most-cited tell of a generated video.
- **Audio reactivity is decoration only.** The camera, the glow and the light may breathe
  with the voice (`lib/audio.ts`); text position may not, or the layout audit measures a
  box that no longer exists.
- **A landed element must have a finite accent.** No `repeat: -1`, no permanent pulse: one
  accent on the word that is being said, then it stops.

## Adding an effect

1. Append a tuple to `CATALOGUE` in `scripts/fx.py`: `(name, group, mechanism, dur, ease, trap)`.
2. Implement it in the scene component that needs it, as a pure function of `t`
   (`remotion/src/lib/anim.ts` has `tween`, `lerp`, `clamp01`, `power3Out`, `backOut`).
3. Run `python scripts/fx.py <group>` to confirm the entry lists.
4. Run `npx tsc --noEmit` in `remotion/`, then `node scripts/stills.mjs --at <t>` and look at
   the frame. A tween that typechecks can still be invisible.

## Spoken-order emphasis

Every dim, un-dim and highlight of text or objects follows the dialogue. An item lights up
on the word the voice says it on and steps back (opacity 0.35) when the narration moves to
the next item, in spoken order. Times come from transcript word timings, never typed seconds.

* `build_film.py` `emphasis_items()` decides the selector per scene type — `#bar0`, `#crow1`,
  `#step2`, `#sb1`, `#gtick0`, `#gvalue` — and `resolve_emphasis()` strips the `#` and
  resolves each to a word. The components receive the bare id (`bar0`, `crow1`, …), so a new
  variant **must keep the same id on the element that holds the item's label** or emphasis
  silently stops working.
* Default anchor: the first word of the item label. Override per item with `"say": "word"`
  (`"word#2"` for the 2nd occurrence, `"word@end"` for its end), or `"say": null` for an item
  the VO never says.
* The beat headline lands on the beat's first spoken word.
* `build_film.py` writes `emphasis.json`; `qc.py emphasis` fails unanchored items, times off
  the word by more than a frame, and out-of-order words.

# Effects — the catalogue, and how to use it

Every named effect from the motion-graphics cheat sheet, with the recipe that produces
it. The catalogue lives in `scripts/fx.py` so an agent can look up the tween instead of
guessing the name.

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

| Beat type | Effects actually applied |
|---|---|
| `hook` | axis-build, line-draw with a travelling head, area-fill, point-pop (staggered), pulse-ping on the peak, stamp landing, chip pop |
| `bars` | track fade-in, bar-grow with overshoot, live cap, camera-shake on the worst row, spoken-order emphasis |
| `counter` | odometer reels (2 turns, staggered, recoil) |
| `step` | rail build, staggered rise with dot pop |
| `gauge` | track build, fill to value, marker ride, tick stagger, finite emphasis |
| `prob` | bar grow, stripe sweep, chip pop |
| `stack` | staggered block landing with scale |
| `quote` | mask-wipe, credit rise, mark pulse |
| all beats | camera push on scenery, drifting field, orbiting discs, entry flash, progress rail |

## The traps that matter

- **Two tweens on one property must not overlap.** `check` reports
  `overlapping_gsap_tweens`, and the later tween silently discards the earlier one.
  Chain them: entrance ends where the breath begins.
- **Never target an element a scene does not have.** `console_warning` is a FAIL in
  this pipeline for that reason: `GSAP target #logo not found` means a broken tween
  shipped.
- **`:nth-of-type` counts tags, not classes.** `.sweep:nth-of-type(2)` matched the
  second `<div>` in the scene, not the second sweep. Address by id.
- **Cells must match their window.** An `em` cell inside a `px` window lands the reel
  between two digits.
- **Draw-on needs a measured length.** `getTotalLength()` must be read after fonts
  load, or the dasharray is wrong and the line is already "drawn".
- **Blur is expensive per glyph.** Animate `filter: blur` on a wrapper, not on every
  character span.
- **A landed title is dead still.** Motion moves to the next element; a title that
  keeps drifting after it lands is the most-cited tell in the catalogue.

## Adding an effect

1. Append a tuple to `CATALOGUE`: `(name, group, mechanism, dur, ease, trap)`.
2. If the generator should use it, add a factory beside the others and call it from
   the scene builder.
3. Run `python scripts/fx.py <group>` to confirm it lists.
4. Never add an effect whose mechanism needs a timer or `Math.random`: the render is
   frame-seeked, so anything time-independent is invisible or non-deterministic.

## Spoken-order emphasis (2026-11-25)

Every dim, un-dim and highlight of text or objects follows the dialogue. An item lights up
on the word the voice says it on and steps back (opacity 0.35) when the narration moves to
the next item, in spoken order. Times come from transcript word timings, never typed seconds.

* `scenes.py emphasis_js()` covers bars rows, counter items, step frames, stack blocks and
  gauge ticks (the value tick also lights #gvalue and #gmarker). Default anchor: the first
  word of the item label. Override per item with `"say": "word"` (`"word#2"` for the 2nd
  occurrence, `"word@end"` for its end), or `"say": null` for an item the VO never says
  (it dims with the rest). `scene.emphasis: [{sel, say}]` sets any selectors explicitly;
  stack uses `block_say: [...]`.
* Hook chip/stamp/headline pulse and logos: `chip_say`, `stamp_say`, `pulse_say`,
  `logo_say` resolve to the `_at` times. A logo enters on its spoken name and pulses once.
* The beat headline lands on the beat's first spoken word (the old mid-beat
  "re-assert" from opacity 0.25 held it dimmed for half the beat).
* Dims target the item's children (`#bar0 > *`) so a later entrance on the item itself
  cannot undo them.
* If list order and spoken order differ, reorder the list in the spec (content unchanged).
* Each emphasis tween is tagged `// say:<word id>`; decorative loops are tagged `// decor`.
  scenes.py writes `emphasis.json`; `qc.py emphasis` fails unanchored items, times off the
  word by more than a frame, out-of-order words, and any untagged partial-opacity or
  scale-pulse tween.

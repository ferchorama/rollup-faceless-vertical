# Sound-effects library

Real recordings, one folder, every video. Source: **https://www.myinstants.com** —
treated as free to use for this pipeline.

No synthesized or generated substitutes. If a sound is not here, it is not in the
film: the skill says so rather than filling the gap with a tone.

## Files

```
assets/sfx/
  manifest.json     key, file, source page, licence, measured duration and peak
  <key>.wav         48 kHz stereo, measured to a common peak
```

## The manifest is the point

Every entry records the page it came from and its licence, so one sound can be traced,
replaced or removed later without re-auditing the library. It also records the
**measured peak**: `sfx.py` normalises every download to −6 dBFS, so the `volume` in a
spec is a mix decision and not a guess about how loud the source happens to be.

## Using it

```bash
python scripts/sfx.py list
python scripts/sfx.py search boom -n 8
python scripts/sfx.py add boom --url https://www.myinstants.com/media/sounds/cinematicboom.mp3
python scripts/sfx.py resolve boom whoosh        # non-zero if missing
python scripts/sfx.py verify
```

## Placement rules

- **Only where something happens on screen.** An effect with no visible cause reads as
  a template.
- **Peak lands one frame after the picture.** Light arrives before sound.
- **Rotate takes.** The identical whoosh on every cut is the most common tell.
- **Three or four uses per film**, not one per beat.
- **A short, sharp sound for a number landing.** A 2 s tick fired three times 0.26 s
  apart is mud; a 0.08 s click is the sound of a number landing.
- **Nothing over the voice.** If an effect competes with a word, the effect loses.

## What is in it today

| Key | Source | Length | Peak |
|---|---|---|---|
| `impact` | Sudden Impact | 0.73 s | −4.6 dBFS |
| `boom` | Cinematic Boom | 4.43 s | −4.6 dBFS |
| `whoosh` | Swoosh | 1.38 s | −4.6 dBFS |
| `riser` | Cinematic Suspense Riser | 8.78 s | −4.6 dBFS |
| `pop` | Cartoon Pop | 0.37 s | −4.6 dBFS |
| `ui-click` | UI click one | 0.08 s | −4.6 dBFS |
| `tick` | Clock tick | 3.11 s | −4.6 dBFS |
| `tape-stop` | Tape Stop | 0.53 s | −4.6 dBFS |
| `click` | Instant click | 1.98 s | −4.6 dBFS |

`ui-click` is the one for a number or chip landing; `tick` is a clock, useful only
when a countdown is the point.

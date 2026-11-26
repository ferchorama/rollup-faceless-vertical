# Performance — where the time goes, measured

A 77 s film takes about **2.5 minutes** of wall clock on the reference machine
(RTX 3060, Ryzen-class CPU, FFmpeg 8, Node 24). This file records the actual split,
the two bottlenecks worth fixing, and the settings that were tested rather than
assumed.

## The budget

Measured on one project (`variants/A_broadcast`, 2322 frames, 77.4 s):

| Stage | Time | Share | Notes |
|---|---|---|---|
| `render` (delivery) | 80-100 s | **~65%** | capture dominates |
| `check` | 16-20 s | ~13% | browser launch + craft pass |
| `snapshot` (4 stills) | 10 s | ~7% | one Chrome start |
| `qc all` (4 stages) | 30 s | ~20% | runs `check` again |
| `lint` only | **3.5 s** | 2% | no browser |
| `compositions` | 2.8 s | 2% | no browser |

Inside the render, from the CLI's own trace:

| Phase | Time | Verdict |
|---|---|---|
| **capture** | **74-76 s** | the real bottleneck: 2322 frames through Chrome |
| **audio** | **7.6-32 s** | fixable — see below |
| compile | 1.5 s | fine |
| setup / probe / assemble | <2 s | fine |
| encode | 0.0-0.3 s | already free; it runs during capture |

## Bottleneck 1 — the audio pass (fixed)

The CLI conforms every audio source at render time. An **mp3 at 44.1 kHz mono** VO
plus eight 48 kHz stereo WAVs cost **32.3 s** in the audio stage.

Pre-conforming the VO to the project's own format removes almost all of it:

```bash
ffmpeg -i assets/vo.mp3 -ar 48000 -ac 2 -c:a pcm_s16le assets/vo/vo48.wav
# then spec.json: "vo": "assets/vo/vo48.wav"
```

**Measured: 32.3 s → 7.6 s**, same film, same quality. That is 25 s of every render.

The cost is disk (14 MB for 77 s of WAV instead of 1.2 MB of mp3). Keep the mp3 as
the source of truth and the WAV as a build artefact.

## Bottleneck 2 — capture (partly fixed)

`screenshot` capture mode is the slow path: each frame is a full-page screenshot
through Chrome. Two things measurably help:

| Change | Result |
|---|---|
| default workers | 93.6 s |
| `-w 8` | **86.3 s** (~8% faster) |
| `-w 4` | 91.7 s |

`-w 8` is worth having on this machine; above 8, each worker is another Chrome at
~256 MB and the returns flatten. Do not raise it blindly on a smaller box.

The remaining 74 s is the frame count: 2322 frames at ~31 frames/s of capture. The
only real levers are fewer frames (a shorter film or 24 fps) or a cheaper frame. The
themes are already deliberate about this: `broadcast` has the lightest decoration and
captures fastest; `poster` writes the most pixels and is the slowest.

## What was tested and rejected

| Idea | Result |
|---|---|
| `check --samples 3` (fewer layout samples) | 17.1 s vs 17.9 s — sampling is not the cost |
| `check --at 0` (one sample) | 16.4 s — browser launch and the craft pass dominate |
| `check --budget 30s` | no change; the pass finishes before the budget |
| `check --cache` (default) | 18.9 s — the cache did not hit across these edits |
| GPU encode (`h264_nvenc`) | slower at 1080p; see `hardware.md` |

## The order of operations that saves the most

Most of the waste in a real session is not the render, it is **re-rendering because a
gate was run too late**. Run them cheap to expensive:

```bash
python scripts/qc.py static --project .        # 0.2 s   timings, counters, captions
npx remotion lint                           # 3.5 s   structural errors, no browser
python scripts/qc.py build --project .         # 18 s    the full check
npx stills.mjs --at 0,30,60          # 10 s    look at it
npx render.py --quality draft         # 90 s    motion and pacing
python scripts/qc.py frames --project . --video draft.mp4
npx render.py --quality delivery      # 95 s    only after draft looks right
python scripts/qc.py delivery --project . --video master.mp4
```

A defect caught by `static` costs a tenth of a second. The same defect caught after
the delivery render costs two minutes plus a re-render.

## When to skip a render

- A text or timing edit: `check` plus `snapshot` at the changed beat is enough.
- A colour or decoration edit: one `snapshot --range` around the beat.
- Only a new film, or a change the stills cannot show (motion, pacing), needs the
  full render.

## Recording your own numbers

```bash
python scripts/timings.py --project . --video out/master.mp4 \
    --stages check,snapshot,qc --append
```

It writes `qc/timings.json` with a history, so a change that makes the pipeline
slower is visible instead of remembered.

## Bottleneck notes (mid-range NVIDIA GPU, ~84 s finals)

| Stage | Time | Note |
|---|---|---|
| build_film.py, static QC | <1 s each | never the bottleneck |
| remotion lint | ~3.5 s | |
| qc.py overlap (dom_audit.mjs, 0.1 s step) | ~5-8 s per variant | cheap; run it before every render instead of judging stills |
| qc.py build | ~27 s per variant | skip on a re-render when only CSS positions changed |
| delivery render, -w 8 --browser-gpu | A 109 s, B 117 s, C 131 s (capture 96-116 s) | capture dominates; scanline/halftone themes cost ~10-20% more |
| render audio pass | 8-9 s | |
| outro concat (-c copy) + delivery QC | 5-7 s | |

Where the wall-clock time actually goes:

1. Iterating on overlaps by eye (render -> still -> look -> fix). The DOM overlap gate
   does this in seconds; run it first.
2. Logo sourcing (Wikimedia 429 rate limits, wrong-brand library entries). Cap logo
   hunting at about 5 minutes per job; log gaps and move on.
3. Full re-renders. Use stills.mjs --at <t>` (about 10 s) to confirm a fix
   before committing to a full render. Always snapshot the moments you changed first.
4. dom_audit.mjs must load fonts over http; with file:// it falls back to system fonts
   and can miss a two-line wrap.
5. Killing a render by name ("remotion") also kills its chrome-headless-shell
   workers; that is expected.
6. Wikimedia: API and thumbs rate-limit (429) quickly. Retry with 8/16/24 s back-off,
   and wait 3 s between files.

Render-speed options (`--workers auto`, `--gpu`, `--experimental-fast-capture`, draft
quality, smaller images, `remotion doctor`): see tools.md section 6. All UNPROVEN
here except `--browser-gpu`.

## Notes from a three-variant build (86 s VO, 2585 frames)

| Step | Time |
|---|---|
| `make_variants`-style rebuild of 3 variants (captions, audio_prep, scenes) | ~60 s |
| `qc.py static` + `overlap` + `build`, per variant | ~75 s |
| `qc.py emphasis` + `timing` + `edge` + `align`, per variant | ~50 s |
| stills.mjs, 21 stills | ~40 s per variant |
| `render --quality delivery -w 8 --browser-gpu` | 205-215 s render, 211-228 s wall, per variant |
| ending-none trim + `frames` + `delivery` | ~20 s per variant |
| `qc.py all --video` on the final | ~82 s per variant |
| `qc.py logos` (dom_audit.mjs, one seek per beat) | ~8 s per variant |

* The bottleneck before rendering is `check` (inside `qc.py build`, ~60 s each). Run
  `static` and `overlap` first and only run `build` once they pass.
* A snapshot pass over three variants can exceed a single tool call. Run it in the
  background and read the sheet when it finishes.
* Render the variants one after another in one background script that also trims,
  fades and runs `frames` and `delivery`; three GPU renders in parallel compete for the
  same encoder and are not faster.

# Building the scenes (Remotion)

The picture is a Remotion project in `remotion/` (React + TypeScript). It is a pure function
of one props file, `film.json`, which `scripts/build_film.py` writes into the cut folder. Do
not hand-edit scenes per video: change `spec.json`, re-run `build_film.py`, render.

```
plan.json + spec.json + beats.json + words.json + captions.json + audio-envelope.json
        -> build_film.py -> film.json + public/ (fonts, logos, backgrounds, vo, music, sfx)
        -> remotion render (scripts/render.py) -> renders/master.mp4
```

## Template map (`remotion/src`)

| File | Role |
|---|---|
| `Film.tsx`, `Root.tsx` | `TransitionSeries` of scenes, global grain/vignette, captions, brand bug, SFX, VO, the music bed. `calculateMetadata` clamps the duration to `film.total` |
| `scenes/*.tsx` | hook, bars, counter, quote, step, gauge, prob, stack, closer. `bars` and `counter` render three arrangements each |
| `lib/treatments.ts` | the shot grammar: `chart-led`, `type-led`, `photo-led`, as layout tokens |
| `lib/audio.ts` | loudness and onsets -> camera breath, glow, music gain |
| `components/Backdrop.tsx` | background photo, 2.5D parallax camera (breathes with the voice), glows, motion blur |
| `components/Emph.tsx` | spoken-order emphasis: dim / un-dim / highlight, every event timed to a transcript word |
| `components/Logos.tsx` | large logos anchored to their data element (hero 160 px, secondary 112 px) |
| `components/SkillCaptions.tsx` | karaoke captions from `2-voice/captions.json` (2-4 words a page) |
| `components/Sfx.tsx` | SFX placement and the budget (impact once, any other file twice, 6 dB under the VO) |
| `components/BeatText.tsx` | kinetic type, fitted to one line, sized by the treatment |
| `components/Grain.tsx`, `LightLeaks.tsx` | film grain, vignette, warm ink, light leaks on dramatic beats |
| `themes/looks.ts`, `ThemeDecor.tsx` | the four skins |
| `components/BoxProbe.tsx` | `[data-box]` rect logging for `qc.py overlap` / `logos` (audit mode only) |

## The three things that make a scene

A beat is decided in three independent places, and keeping them independent is what stops
every film looking alike:

1. **`type`** — which component draws it (bars, counter, gauge, …).
2. **`variant`** — the arrangement inside that component (`bars`: `rows` | `columns` |
   `lollipop`; `counter`: `rows` | `hero` | `split`). `build_film.py` rejects a variant that
   does not belong to the type, and a `split` counter that does not have exactly two items.
3. **`treatment`** — what is visually in charge of the beat (`chart-led` | `type-led` |
   `photo-led`), set per beat or as `spec.default_treatment`. `photo-led` needs a `bg` or the
   build refuses it.

## Rules that carry over unchanged

* The voice is the clock: every beat, emphasis, logo pulse, leak and SFX starts on a
  transcript word (`build_film.py` resolves them; `emphasis.json` lists the result).
* Geometry: text only inside the safe rect in SKILL.md; content column `left 126, width 654`.
* Real photo background on every beat, no food photos unless asked; captions >= the size floor.
* Only `opacity`/`transform` animate; everything is driven by `useCurrentFrame()`.
* Audio reactivity may move decoration only. Text never moves after it lands.

## Commands

```bash
python scripts/build_film.py --spec 4-cuts/FINAL/film-settings.json --beats 2-voice/beats.json --out .
cd remotion && npx remotion studio src/index.ts      # optional, uses src/lib/stub.ts props
node scripts/stills.mjs --project . --at 0,3,12,30   # look before rendering
python scripts/render.py --project . --out renders/master.mp4
```

## Adding a scene type

1. A component in `scenes/`, registered in `scenes/SceneView.tsx` (`BY_TYPE`).
2. The `type` added to the union in `lib/types.ts` **and** to `SCENE_TYPES` in
   `scripts/build_film.py` (the build refuses an unknown type).
3. If it carries per-item data that the voice names, add its selector to
   `emphasis_items()` in `build_film.py` — `#<id><i>` per item — and put the bare id on the
   element that holds the item's label.
4. `npx tsc --noEmit` in `remotion/`, then `python scripts/qc.py overlap --project .` on a
   couple of stills: a new scene type is the easiest way to clip the safe zone.

Adding an **arrangement** to an existing type is cheaper and often better: branch inside the
component on `scene.variant`, keep the ids, and add the name to `VARIANTS` in `build_film.py`.

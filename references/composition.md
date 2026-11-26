# Building the scenes (Remotion)

The picture is a Remotion project in `remotion/` (React + TypeScript). It is a pure function of one props file,
`film.json`, which `scripts/build_film.py` writes next to the project's `spec.json`. Do not hand-edit scenes per video:
change `spec.json`, re-run `build_film.py`, render.

```
spec.json + beats.resolved.json + transcript.json + skill_captions.json
        -> build_film.py -> film.json + public/ (fonts, logos, backgrounds, vo, sfx staged by relative path)
        -> remotion render (scripts/render.py) -> renders/master.mp4
```

## Template map (`remotion/src`)

| File | Role |
|---|---|
| `Film.tsx`, `Root.tsx` | `TransitionSeries` of scenes, global grain/vignette, captions, brand bug, SFX, VO. `calculateMetadata` clamps the duration to `film.total` |
| `scenes/*.tsx` | hook, bars, counter, quote, step, gauge, prob, stack, closer. One file per scene type, same specs as before |
| `components/Backdrop.tsx` | background photo, 2.5D parallax camera, glows, motion blur on camera punches |
| `components/Emph.tsx` | spoken-order emphasis: dim / un-dim / highlight, every event timed to a transcript word |
| `components/Logos.tsx` | large logos anchored to their data element (hero 160 px, secondary 112 px, slots per element type) |
| `components/SkillCaptions.tsx` | karaoke captions from `skill_captions.json` (2-4 words a page, word-accurate) |
| `components/Sfx.tsx` | SFX placement and the budget (impact once, any other file twice, 6 dB under the VO) |
| `components/BeatText.tsx` | kinetic type, fitted to one line |
| `components/Grain.tsx`, `LightLeaks.tsx` | film grain, vignette, warm ink, light leaks on dramatic beats |
| `themes/looks.ts`, `ThemeDecor.tsx` | broadcast, terminal, poster, harvest looks |
| `components/BoxProbe.tsx` | `[data-box]` rect logging for `qc.py overlap` / `logos` (audit mode only) |

## Rules that carry over unchanged

* The voice is the clock: every beat, emphasis, logo pulse, leak and SFX starts on a transcript word (`build_film.py` resolves them; `emphasis.json` lists the result, `qc.py emphasis` fails any unanchored item).
* Geometry: text only inside the safe rect in SKILL.md; logos large and anchored (`look.md`, "Logo anchoring").
* Real photo background on every beat, no food photos unless asked; captions >= the size floor; brand bug >= its width floor.
* Frame 0 is also the last frame (loop); the closing scene differs from the hook (SSIM gate).
* Only `opacity`/`transform` animate; everything is driven by `useCurrentFrame()` (no CSS transitions, no timers).

## Commands

```bash
python scripts/build_film.py --spec spec.json --beats beats.resolved.json --out .
cd remotion && npx remotion studio src/index.ts      # optional, uses src/lib/stub.ts props
node scripts/stills.mjs --project . --at 0,3,12,30   # look before rendering
python scripts/render.py --project . --out renders/master.mp4
```

Add a scene type: a component in `scenes/`, a case in `scenes/SceneView.tsx`, the spec fields in `lib/types.ts`, and a builder branch in `build_film.py`.

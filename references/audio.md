# Audio — the voice, the captions, the mix

## The voice is the clock

Everything downstream is derived from the VO. Which means the VO has to be final
before the picture exists.

**Recording comes from outside this pipeline** (ElevenLabs, or a person). Do not
synthesize the host voice inside the render: `remotion tts` is available for a
scratch read, but a delivered short uses the approved voice file.

Delivery notes for the reader: serious market explainer, steady, a little dry, not
alarmed. Stress the number in the first line and drop the energy on "gone". A short
pause tag (`<break time="0.2s" />`) works on Multilingual v2 / Turbo / Flash; on v3
rely on punctuation.

Pronunciation list, because these are the ones that break:
"Nvidia" = en-VID-ee-uh, "Jensen Huang" = JEN-sen HWAHNG, "KOSPI" = KOS-pee,
"PCE" = P-C-E, "S&P 500" = S and P five hundred, "2027" = twenty twenty seven.

## The 81-second gate

```
VO duration  ->  61-81 s   PASS
over 81 s                  STOP: report it, do not time-stretch, do not cut the outro
```

Measure it, do not estimate:

```bash
ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 assets/vo.mp3
```

## Transcription

```bash
npx transcribe.mjs assets/vo.mp3 --model small.en --json
```

- `small.en` is right for a clean 60-90 s read of English and took 24.5 s for 77 s of
  audio on the reference CPU. `medium.en` if there is music under the voice.
- Never pass a non-`.en` model for English: `small` translates.
- The transcript is timings you trust and text you do not. Whisper heard "3," where
  the script says "three", and it drops periods. That is what `align_script.py` is
  for.
- **Then force-align** (`scripts/align_vo.py`). Whisper word times were
  196 ms off on average and 661 ms at worst against the real onsets, mostly around
  numbers ("6.5%" read as "six and a half percent") and pauses. The aligner keeps the
  transcript text, re-times every word from the audio (wav2vec2 CTC, 20 ms frames), and
  prints low-confidence words so a mis-read number gets an `align_overrides.json` entry.
  Gate: `qc.py timing`, caption drift max <= 80 ms (target 50).
- Check for `♪` or replacement characters. More than a token or two means it failed;
  re-run with a larger model.

## Captions

Word-timed, karaoke style, generated from the force-aligned transcript (align.json) so they cannot drift: each word lights on its real onset, each page opens <= 40 ms before its first word.

| Property | Value |
|---|---|
| Face | Barlow 800, uppercase |
| Size | 76 px (floor 72, qc.py emphasis) |
| Stroke | 5 px black, `paint-order: stroke fill` |
| Inactive | white on the ground |
| Active | black on `#FFED00`, **stroke removed** |
| Band | left 120, width 660, top ~1116, height ~124 |
| Page | 2-4 words, break on a sentence end or a 0.55 s pause |
| Position | one page visible at a time, hard-killed after its exit |

Three rules that matter more than the styling:

1. **Never end a page on a comma.** A page whose last word is `Wednesday,` reads as
   unfinished and the viewer waits for a word that is not coming. `captions.py` breaks
   early rather than page on a comma, and strips a trailing comma from the display
   text as a fallback (so `$58,000` keeps its internal comma while `2027,` shows as
   `2027`).
2. **Drop the stroke on the active word.** Black glyphs on the highlight pill are
   already maximum contrast; an outline on top closes the counters of A and O and the
   word becomes a blob. Tween `webkitTextStrokeWidth` to `0px` with the background.
3. **No captions over beat 1.** The hook box carries it. Captions start on the first
   word of beat 2 and stop on the VO's last word.

Absolute times, not group-relative: the captions are one composition with one
timeline, so every `tl.set` is in seconds from 0. A group-relative time is the bug
that makes every highlight fire at the start.

## Sound effects

Only where something happens on screen, and only sounds from the library. Since 2026-12-08 (user)
the library is generated offline with Earshot (`scripts/earshot_sfx.py`, see assets/sfx/README.md); the
music bed rules below are unchanged.

### Density is the whole game

> **Updated 2026-11-25 (user):** whooshes go on every scene transition and big entrance,
> rotated across at least six different whoosh files (none more than twice), and
> `impact.wav` is used **exactly once** (the hook). Everything else in this section still
> applies to the non-whoosh accents. Gate: `qc.py timing` (impact 1, others 2, >= 6 dB under VO).

**6-8 accent effects in a 60-90 s film** (plus the transition whooshes). Not sixteen. An effect on every beat is the
clearest signal that a template made the video: the viewer stops hearing the sound
and starts hearing the pattern. One effect every 10-14 s is the ceiling.

| Constraint | Value | Why |
|---|---|---|
| Total effects | 6-8 per 60-90 s film | one every 10-14 s |
| Same key | never twice inside 12 s | a repeated identical hit reads as a stock library |
| Any one key | at most 2 uses in the film | rotate the impact family, or drop one |
| Hook | exactly one hit | the hook is one move |
| Chart/read beats | may carry none | silence over a chart is a choice |

A film that uses `impact` three times and a click six times has a soundtrack that
says "template" louder than any frame does. The fix is not a quieter effect; it is
fewer of them.

### The palette

| Sound | Only on | Level |
|---|---|---|
| whoosh-a..f | every scene transition, ~0.12 s before the cut (six Earshot whoosh takes from assets/sfx) | 0.28-0.36 |
| impact | **once per film**, the hook slam | 0.46 |
| pop | a chip or label arriving | 0.34 |
| ui-click | one block completing a set | 0.44 |
| riser | **the single lift in the film**, into the re-hook | 0.36 |
| tape-stop | a bed cut dead into a question | 0.40-0.42 |
| boom | a scene-level impact, at most once | 0.40 |

- **Place the peak one frame after the picture.** Light arrives before sound; a sound
  slightly early feels wrong sooner than one slightly late.
- **Do not stack.** Three 2 s ticks 0.26 s apart is mud, not a roll. A 0.08 s click is
  the sound of a number landing.
- Levels are measured to a common peak by `sfx.py` (−6 dBFS), so the number in the
  spec is a mix decision, not a guess about the source.

## The voice drives the picture too

The transcript makes the voice the *clock*. `scripts/audio_analysis.py` makes it the
*energy*, from the same recording:

```bash
python scripts/audio_analysis.py --project .     # -> 2-voice/audio-envelope.json
```

ffmpeg decodes to mono f32 (no scipy, no librosa, no new dependency); numpy computes a
per-frame RMS curve at the film's fps and a spectral-flux onset list. `build_film.py` copies
it into `film.json`, and `remotion/src/lib/audio.ts` exposes `energyAt`, `onsetPulse`,
`energyWindow` and `musicVolume`.

What uses it:

| Consumer | Uses | Effect |
|---|---|---|
| `Backdrop` camera | `energyAt`, `onsetPulse` | the dolly breathes with the loudness and gets a small kick on an onset |
| `Backdrop` glow | both | an accent radial that lifts on the stressed syllable |
| `Film` music bed | `energyWindow` | the bed ducks under the speech |
| text | nothing | **type never moves after it lands** — audio may not touch a text transform |

Gates: the envelope must cover the voice (frames >= 0.98 x VO seconds) and must actually
move (`std >= 0.02`). A flat read cannot make a film react, and the report says so.

## The mix

| Element | Level |
|---|---|
| Voice | unity, untouched |
| Music bed (`spec.music`) | `music_gain` 0.14 across the whole film, ducked to 45% while the voice speaks (driven by the envelope, not a guess), faded in over 0.8 s and out over 0.9 s |
| One-shot SFX | 3-6 dB over the bed |
| Outro audio | exactly as in its file |

Measured on the reference film: **−14.9 LUFS integrated, −1.0 dBTP true peak, zero
clipping** — inside the −16 to −14 LUFS social target with headroom. Verify with:

```bash
npx remotion audio final.mp4 --json | jq '.loudness'
```

If a build is loud enough to clip, lower the VO by the measured overshoot; never
raise the rest to match it.

## Silence

Silence inside a beat is a defect unless it is at a punctuation boundary. `audio
--json` lists every silence longer than 0.34 s; read the list and decide, rather than
assuming the voice is continuous.

Alignment alternatives (ElevenLabs `/with-timestamps`, WhisperX, stable-ts, MFA) and the
-14 LUFS / -1 dBTP loudnorm target: see tools.md sections 3 and 5.

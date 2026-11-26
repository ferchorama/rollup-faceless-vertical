---
name: rollup-faceless-vertical
description: Build a faceless 9:16 news short (1080x1920, 60-90s) from a topic, a sourced script and a voiceover, ending on an unchanged Rollup outro. Use when asked to make or fix a vertical/faceless/data-driven news short, a TikTok/Reels/Shorts explainer, a triple-hook market video, or to turn a researched story plus a VO into a rendered master. Covers the daily topic scan, sourcing and honesty rules, the script, word-timed karaoke captions, the beat plan snapped to the voice, the scene set, verification gates and the delivery encode. Runs on Remotion (React, rendered frame by frame) and works in any agent harness.
---

# The Rollup — faceless vertical short

Turn one researched story into a 60-90 s vertical short: motion graphics, charts and
typography only, one voice, karaoke captions, a triple hook in the first three
seconds, a frame 0 that is also the last frame, then the Rollup outro unchanged.

Built for **Remotion** (React + TypeScript, rendered frame by frame, template in `remotion/`,
driven by one `film.json`) and the motion craft in **iart.ai's motion-skills**. It is harness-agnostic: every step is a shell
command or a file, so any agent harness or a plain terminal can
run it.

- Remotion: https://www.remotion.dev
- Motion skills (short-form craft, data animation): https://github.com/iart-ai/motion-skills
- Marketing skills (hooks, AI tells, pacing): https://github.com/coreyhaines31/marketingskills

Those two repositories are optional craft references, not runtime dependencies.
Do not ask the user to install them. The pipeline runs from this folder after setup.

## The one law

**The voice is the clock.** No scene starts on a number you typed. Every beat, every
caption word and every sound starts on a word from the transcript. A hand-typed
`5.5s` is the defect this skill exists to remove: it survives one edit and then
silently desynchronises the whole film.

The second law: **a real asset with a known source, or nothing.** No invented logo,
no stock photo of a person, no synthesized sound standing in for a recording, no
number without a line on screen saying where it came from.

## Read in this order

| When | Read |
|---|---|
| Always, first | this file |
| Why a viewer stays, and what loses them | `references/engagement.md` |
| Choosing and sourcing the story | `references/research.md` |
| Writing the script and the hook | `references/script.md` |
| The look, the grid, the type scale | `references/look.md` |
| **Filling the frame, and the mistakes that cost a day** | `references/density.md` |
| The effects catalogue, and what each beat uses | `references/effects.md` |
| Three motion-graphics systems | `references/themes.md` |
| Building the scenes | `references/composition.md` |
| Captions, SFX, the mix | `references/audio.md` |
| The delivery encode, GPU or CPU | `references/hardware.md` |
| Before you report a file | `references/qc.md` |
| Where the time goes, and what to run first | `references/performance.md` |


## Setup (run this first)

The agent installs the toolchain itself into this folder. Do not ask the user to
install Node, Python, uv, ffmpeg, or a browser.

```bash
# Windows
powershell -ExecutionPolicy Bypass -File .\setup.ps1

# macOS / Linux
./setup.sh
```

Setup is idempotent and stays inside `.tools/`, `.venv/` and `remotion/node_modules/`. It
installs portable Node into `.tools/node`, runs `npm ci` in `remotion/` (lockfile-pinned Remotion 4.0.547)
and downloads Remotion's own headless Chrome (`remotion browser ensure`). It needs no admin rights and does not change the system PATH. Involve the user only
when something strictly requires them, and say exactly why:

- An API key (copy `.env.example` to `.env` and fill `ELEVENLABS_API_KEY`) when
  this job will call that service. Setup itself does not need a key.
- An admin or UAC prompt, only if no user-space install exists (this setup
  should not need one).
- A license acceptance the vendor requires a person to click.

After setup, load the local tools before any other command:

```bash
# Windows PowerShell
. .\.tools\env.ps1

# macOS / Linux
source .tools/env.sh
```

`scripts/tooling.py` also resolves them automatically. Do not assume `node`,
`ffmpeg`, or `python` are on the system PATH.

## Pipeline

```
1  topic        research.md      scan + score + pick, 7-day dedupe
2  research     research.md      primary sources, every number dated
3  script       script.md        195-215 words, triple hook, loop line
4  voice        audio.md         the VO you were given, or TTS; 61-81 s gate
5  transcribe   transcribe.mjs    whisper.cpp via Remotion -> transcript.json
6  beats        beats.py          every scene snapped to its anchor word
7  captions     captions.py       word-timed pages -> skill_captions.json (SkillCaptions.tsx)
8  film         build_film.py     spec + beats -> film.json + public/ (Remotion props)
9  check        qc.py build       tsc + film.json integrity
9b overlap      qc.py overlap     dom_audit.mjs: [data-box] audit on real stills
10 stills       stills.mjs        look at the frames before rendering
11 render       render.py         remotion render --gl=angle + yuv420p CRF re-encode
12 outro        ffmpeg            append the outro unchanged, letterboxed
13 encode       encode.py finish  outro append, verified output
14 qc           qc.md             the gates, with the numbers in the report
```

## Quick start

```bash
# 0. setup (the agent runs this once per machine; see Setup above)
#    powershell -ExecutionPolicy Bypass -File .\setup.ps1
#    . .\.tools\env.ps1

# 1. a project
mkdir -p work/short && cd work/short
#    you supply: assets/vo.mp3, script.txt, spec.json (see references/)

# 2. voice -> timings
node <skill>/scripts/transcribe.mjs --audio assets/vo.mp3 --out transcript.json --model small.en

# 2b. real word onsets: forced alignment of the VO
python <skill>/scripts/align_vo.py --audio assets/vo.mp3 \
    --transcript transcript.json --out align.json --apply transcript.json

# 3. the clock
python <skill>/scripts/beats.py --transcript transcript.json --beats beats.json --out .
python <skill>/scripts/align_script.py --transcript transcript.json --script script.txt --out fixes.json
python <skill>/scripts/captions.py --transcript transcript.json --out . --config capcfg.json

# 4. audio once, in the render's own format (saves ~25 s per render)
python <skill>/scripts/audio_prep.py --project .

# 5. the picture
python <skill>/scripts/build_film.py --spec spec.json --beats beats.resolved.json --out .

# 6. verify, look, render
python <skill>/scripts/qc.py static --project .        # 0.2 s: timings, counters, captions, closing != hook
python <skill>/scripts/qc.py timing --project .        # 2 s: caption drift vs align.json, SFX budget
python <skill>/scripts/qc.py build --project .         # tsc + film.json integrity
python <skill>/scripts/qc.py overlap --project .       # element-box collisions, logo anchoring (real stills)
node <skill>/scripts/stills.mjs --project . --at 0,3,12,30,58,76
python <skill>/scripts/render.py --project . --draft --out out/draft.mp4
python <skill>/scripts/qc.py frames --project . --video out/draft.mp4
python <skill>/scripts/render.py --project . --out renders/master.mp4   # --gl=angle, concurrency, CRF re-encode

# 7. outro + delivery + the last gate
python <skill>/scripts/encode.py finish --src renders/master.mp4 --out final.mp4
python <skill>/scripts/qc.py delivery --project . --video final.mp4
```

`<skill>` is this folder. `render.py` and `stills.mjs` take the project folder (film.json + public/).

## Runtime gates

| Gate | Value | Why |
|---|---|---|
| Voiceover | **61-81 s** (`ending: designed`), **61-89 s** (`ending: none`) | hard stop above the limit; never time-stretch. With no outro the VO is the film, so it may run to 89 s and the total stays under 90 s |
| Total with outro | **> 60 s and < 90 s** | platform window; target max 89 s |
| Script length | 195-215 words | measured at 69-79 s of VO |
| Aspect / fps | 1080x1920, 30 fps | vertical, platform native |
| Codec | H.264 + AAC, yuv420p, +faststart | social-safe |
| Beats | a new visual every 3-5 s | retention |
| Captions | word-accurate, 2-4 words a page | muted viewing |
| Motion energy | mean frame difference **> 1.4** | below this the film reads as a slideshow |
| Colour | **> 2%** of pixels chromatic | below this it reads as grey |

If the VO comes in over its limit (81 s with an outro, 89 s with `ending: none`): **stop and report it**. Do not speed it up, do not cut
the outro, do not trim words you did not write.

## The geometry you must use

Measured on 1080x1920 — these are the numbers `qc.py overlap` enforces, not preferences. The three platforms' safe areas do not agree, and the
intersection is far tighter than the "top 180 / bottom 384" rule of thumb:

```
x  120 .. 888   (upper band, y 288 .. 840)   w 768
x  120 .. 780   (lower band, y 840 .. 1248)  w 660
y  288 .. 1248  is the only band any text may occupy
```

- `y < 288` is the Shorts/TikTok top chrome. Nothing readable there.
- `y > 1248` is the caption bar, handle and action rail. Nothing readable there.
- `x > 780` below y 840 is the like/comment rail.
- Caption band: `left 120, width 660, top ~1100, height ~112` when a disclaimer sits under it
  (`top ~1116, height ~124` without one).
- Beat text starts at `top 300`: Barlow's line box rises about 6 px above its `top`, so
  `top 292` measures 286 and trips the Shorts top edge.
- An always-on disclaimer (`spec.disclaimer`) sits at `top 1216`, 28 px Barlow Condensed,
  30 px line, one line, under the caption band and above the 1248 floor. 28 px is the
  phone type floor; the condensed face is what keeps a 60-character line inside 660 px.

A hook box may sit at y 292; a chart may run to y 1040; a source line at y 1032; the
caption band below that. Use `data-layout-allow-safe-zone` only when a deliberate
full-bleed graphic is meant to sit under the chrome, and say why in the report.

**Decorative layers sit outside the content bands.** A theme's ticker, slab or bar
goes at `y > 1268` (under the caption rail) or `y < 288`; the brand bug occupies
`top 214`, so a strip at `y 232` collides with it. Bands cross the frame; they never
cross the words.

## Three motion-graphics systems

Pick one theme per film with `"theme"` in `spec.json`. Each changes what the
decoration is, how data is drawn and which motion is guaranteed — not just colour.

| Theme | Guaranteed motion | Data as | Reads as |
|---|---|---|---|
| `broadcast` | a light sweep every ~1.9 s | solid fills, live cap | a broadcast package |
| `terminal` | a scrolling ticker, a blinking cursor | segmented cells | a live market feed |
| `poster` | two counter-travelling rotated bars | tall printed blocks | a designed poster |
| `harvest` | falling leaves, a travelling plaid runner | rounded gradient bars | a warm seasonal card |

Build all three from one spec, then watch each and keep the one that earns the second
look. Details and the fourth-theme recipe: `references/themes.md`.

## What the short is made of

**Triple hook, all three saying the same thing.** One on-screen box (two lines, line 1
highlight, line 2 accent), one spoken line that adds rather than repeats, and one
visual that makes the topic obvious before a word is read. Frame 0 has all three at
full size, so frame 0 is both the thumbnail and the loop target.

**Beats that pay the hook off**, 3-5 s each, each one number and one picture: a bar
set, a price ladder, a gauge, a probability bar, a quote card, a stacked unit count.
One idea per beat. Nothing on screen that the voice is not saying at that moment.

**A loop.** The last beat of the voice section is the frame-0 component, pixel for
pixel. The VO's final line closes the loop's sentence.

**The outro**, unchanged, letterboxed, hard cut, no logo or text over it. The brand
bug is on for the whole VO and off for the outro.

## House rules that are not style preferences

- **No faces, no photos of people.** Names appear as type. A person is a credit line.
- **A named brand shows its logo**, or its text label at the same box, on a
  transparent background that reads on the dark plate: the brand's own reversed file; failing that, the downloaded mark with its
  single dark ink (a black or near-black wordmark) set to white, which is the reversed
  colourway brands use on dark surfaces. Shapes and brand-colour parts never change,
  and the edit is recorded in the manifest `notes`. A light chip
  is the fallback only when neither exists.
- **No causal claims.** Two things on the same day are joined with "same day" or
  "and". Never draw an arrow from an event to a price.
- **Honest labels.** A 4% down day is a selloff, not a crash. Forecasts get a dashed
  outline and the word FORECAST. Client assets are not the firm's own money.
- **Digits on screen, words in the voice.** "six and a half percent" is spoken;
  `+6.5%` is shown. `align_script.py` treats the pair as equal, not as an error.
- **Every chart carries its source and time**, bottom-left of the chart area,
  `Source: Yahoo Finance, Nov 25 2026 11:18am ET`.
- **No em dashes, no hashtags, no handles on screen.**
- **No spoken call to action.** The outro is the call to action.
- **Every logo is anchored to the data it names, at hero size.** The brand a card is
  about is a hero mark (optical size 160 px: Tesla 160x160, CME 408x63) that leads its
  step frame from a left column or heads its counter row, stack or quote card; a second
  mark beside a chip is secondary (112 px). Never a small mark tacked onto the end of a
  text line. One slot rule per element type, one optical size per role, a shared column
  or edge for several logos in a beat (`references/look.md`, "Logo anchoring").
  `qc.py logos` fails a logo that is unanchored, off its slot by more than 4 px,
  misaligned with its beat's other logos by more than 4 px, more than 10% off its role's
  size, under its role floor (hero 150, secondary 100) or a hero on a line end.
- **Logos are transparent, and the reversed file beats a chip.** Prefer the brand's
  own transparent SVG/PNG that reads on the dark plate (its white/reversed version);
  then the same downloaded mark with its single dark ink set to white (a new `-white`
  or `-light` key, the original kept); then a transparent dark mark on a light chip;
  a file with a solid background last.
  `node scripts/logo_audit.mjs --write` records `transparent` / `on_dark` in the
  manifest, `logos.py resolve` ranks by it, and `build_film.py` places `on_dark` marks
  bare. Only the one-ink-to-white change is allowed; removing a solid background from a downloaded
  file is a last resort, only when the cut is clean, and it is noted in the manifest.
- **Logos must be downloaded, never created.** Never draw, trace, approximate or
  generate a brand mark, and never stretch a real one or change its shapes or brand colours. Fetch it from the
  brand's own press kit, or from Wikimedia Commons, and record the URL. If no file can
  be obtained, the beat renders the brand's *name* in type and says so. This is not a
  preference: a hand-made logo is a false claim about someone else's trademark, and it
  is the defect this skill refuses to produce.
- **Sound effects only where something happens on screen**, and only real recordings.

## Assets that persist across jobs

| Library | Tool | Rule |
|---|---|---|
| Logos | `scripts/logos.py` | `resolve` or fall back to the text label; `verify` re-measures ink boxes |
| Sound effects | `scripts/sfx.py` | myinstants is the source; every file records its page and licence |
| Fonts | `assets/fonts/` | self-hosted `@font-face`; the CLI only resolves its own bundled names |

Both libraries keep a `manifest.json` next to the files. `resolve` exits non-zero when
something is missing, so a render cannot quietly ship a placeholder.

## Files

```
SKILL.md
scripts/
  beats.py          transcript -> every scene snapped to its anchor word
  captions.py       transcript -> word-timed karaoke captions composition
  align_script.py   spoken script vs ASR -> auditable text fixes, timings untouched
  build_film.py     spec.json -> film.json + public/ (Remotion template in remotion/)
  encode.py         measured CPU/GPU delivery encode, with output verification
  logos.py          the persistent logo library (manifest, ink measurement)
  sfx.py            the persistent SFX library (manifest, licences, levels)
  themes.py         three motion-graphics systems (broadcast / terminal / poster)
  measure_energy.py is the frame moving, and is there colour in it
references/
  research.md  script.md  look.md  composition.md
  audio.md     hardware.md  qc.md  engagement.md  themes.md
assets/
  fonts/             Barlow 800/900, Inter (OFL, self-hosted)
  brand/             the white Rollup bug
  sfx/               the sound library + manifest
logos/               the logo library + manifest
```

## When to stop and ask

Only these are worth a question, and each has one obvious answer:

1. The VO is over 81 s, or the drive/folder you were told to write to is missing.
2. A number in the script has no source you can reach.
3. A claim needs an adjective you cannot support ("crash", "collapse", "record").
4. The outro file is not where it was said to be.
5. An API key or a license click is required (see Setup). Say exactly which key
   or license, and why this job needs it.

Everything else: state the assumption in the report and build it. Do not ask the
user to install Node, Python, ffmpeg, or a browser — run setup instead.

## House rules

* **Dims follow the dialogue, or do not dim at all.** Every dim, un-dim and highlight
  is snapped to the spoken word (transcript timings) and runs in spoken order. Use
  `say` keys in the spec, never typed seconds. Gate: `qc.py emphasis`. See
  references/effects.md "Spoken-order emphasis".
* **Default emphasis is highlight, not dim.** `spec.json` `"emphasis"` is
  `"highlight"` (default), `"dialogue"`, or `"none"`.
  - `"highlight"`: nothing ever dims. When the VO says an item, a highlighter
    sweep runs behind its key number or label and the text lifts slightly.
  - `"dialogue"`: dim the others, un-dim the spoken item, in spoken order.
  - `"none"`: no dims and no highlights; every element stays at full opacity
    after its entrance.
  `qc.py emphasis` proves no dims in none/highlight, and in highlight mode checks
  every effect is on its word and in spoken order. Overlap/edge QC samples the peak.
* **Highlight style has no outlines.** The highlight effect itself must not use
  outlines or borders (caption stroke, timeline dot rings, chart markers, gauge
  ticks and other design outlines stay). `spec.json` `"highlight_strength"` is
  `"subtle"` (default) or `"strong"`.
  - `subtle` (default): a translucent accent bar (30% opacity, skewX -10deg,
    rounded) wipes left-to-right behind the item's key number or label (`::before`,
    0.30 s in, 0.25 s out) and the text lifts (brightness 1.15). No scale on text;
    a mark with no text (gauge marker, logo) gets the lift and at most 1.02.
    Full-width bars get only the sweep behind their value text.
  - `strong`: a 1.08 pop plus accent glow, no rings.
  Word-synced and no dimming either way. `qc.py emphasis` FAILS any `// say:` or
  `// release` highlight tween that uses boxShadow, outline or border.
* **Captions are at least 72 px** (default 76, max 3 words per page, width measured
  per word pill).
* **The Rollup bug is at least 270 px wide** (default 280 at top 214, right 96).
* **A topic-related background photo with a black tint is always required** on every
  beat: real and downloaded (never generated), source recorded in
  `backgrounds/manifest.json`, 60-75% black tint, slight blur, slow push-in, under
  the theme layers. Spec key `bg`.
* **The background must match the segment's spoken topic**: the photo shows what that
  beat says (the company, the place, the event, the market move it names), not a generic
  subject photo reused for a year (an ATM behind "2021, Tesla, El Salvador" is off-topic).
  Spec keys `bg_topic` (the spoken words the photo depicts) and `bg_why` (one line);
  `qc.py emphasis` fails a beat whose `bg_topic` words are not spoken in it. List every
  segment's background with its reason in the project's SOURCES.md.
* **No food photos as backgrounds unless the user asks** (turkey, pie, dinner tables,
  spreads, harvest produce), even on a holiday topic: show the holiday through a place
  or object instead (Plymouth Rock, the Mayflower II) or what the beat says (a $100 bill,
  a market chart). `qc.py emphasis` fails a food background unless the spec sets
  `"food_bg_ok": true`.
* **Logos are anchored to the dialogue**: a logo enters on its spoken name
  (`logo_say`) and pulses once; it is transparent (on-dark file preferred, chip
  only for dark marks).
* **Overlap QC stays at 0 FAIL** (`qc.py overlap`); one-frame slide-in touches are WARN.
* **Variants are new folders.** Never rebuild over a delivered variant: copy it to a
  new folder and work there; old renders keep a suffix.
* **Captions are timed from the audio, not from ASR.** `scripts/align_vo.py`
  force-aligns the known transcript to `assets/vo.mp3` (torchaudio wav2vec2
  `WAV2VEC2_ASR_BASE_960H`, 20 ms frames) and rewrites the transcript times;
  numbers are spoken out, and where the script reads a number differently
  (`6.5%` = "six and a half percent", `8,150` = "eight thousand one fifty") put
  it in `align_overrides.json`. Re-run `beats.py`, `align_script.py` (fixes match
  on start time) and `captions.py` after it. `qc.py timing` FAILS if any karaoke
  word is more than **80 ms** from its aligned onset (target 50 ms; on-frame
  quantisation adds up to 33 ms) or a page opens late / more than 100 ms early.
* **Labels sit on their marks.** A label that names a tick, marker or point carries
  `data-align-to="#mark"` and is centred on it with `left: x; transform: translateX(-50%)`
  from the same value-to-x function as the mark; labels of one scale share one
  baseline (`data-baseline-group`) and only move to a second row when they would
  collide. `dom_audit.mjs` checks 3 px centring, 4 px shared edge (`data-align-group`),
  3 px baseline (`qc.py overlap`/`align`). Numbers that roll use `tabular-nums`.
* **Gauge is big**: 740 x 112 px track, 40 px tick labels, 168 px value.
* **Whooshes on transitions, one impact.** Every scene change gets a real whoosh
  from the skill library, rotated across at least 6 different files so none plays
  more than twice; `impact.wav` plays exactly once, on the hook. Every SFX sits
  at least 6 dB under the VO. `qc.py timing` counts uses per file (impact 1,
  others 2) and the level.
* **The closing scene is not the hook.** No loop-back of the opening graphic: the
  last scene is a forward-looking "what's next" card (decision date, level to
  watch) with its own graphic type and its own background photo. `qc.py static`
  compares type, bg and text; `qc.py frames` FAILS when the hook and closing
  mid-frames have SSIM > 0.60.
* **Closing step card** may use `"size": "big"` (108 px values, 32 px labels,
  226 px pitch) with a one-line source so it fills the safe zone.
* **Chart markers are circles.** A chart SVG's viewBox is its real pixel size with
  a preserved aspect ratio; never stretch an SVG that carries point markers
  (`preserveAspectRatio="none"` turns dots into ovals). `qc.py overlap` FAILS any
  visible SVG circle whose box is not square within 1 px.
* **Timeline rail and dots share one centre x** (`STEP_CX` in build_film.py): rail
  `left = cx - railW/2`, dot `left = cx - dot/2` (border-box). The rail runs from
  the first dot's centre to the last dot's centre only, so it never crosses the
  source line. Dots carry `data-align-to="#steprail" data-align-tol="1"`;
  `qc.py overlap` FAILS a dot more than 1 px off the rail. Highlighted steps pop
  around their dot centre so the dot stays on the rail.
* **Nothing clips at the frame edges.** The bounding box of every content element
  (text, logos, chips, and chart points, lines, markers and point labels) stays
  inside the frame and the safe zone (y 288-1248; x 120-888 above y 840,
  x 120-780 below), with padding. Gate: `qc.py edge` (also part of `overlap` and
  `all`). The hook chart is 600 px wide at x 150-750, centred in the lower safe
  band, with its end points 40 px inside the plot.

## Tools and sources

See **references/tools.md** for recommended sources and tools: logos, background
photos, word alignment, seekable charts, QC, render speed and related skills.
Each item there is marked VERIFIED, UNPROVEN or ALT. House rules above win on
conflicts.

## Ending is optional

Set `"ending"` in spec.json:

* `"designed"` (default): an outro or end scene is appended after the VO. A
  placeholder outro is a stop-and-ask case.
* `"none"`: there is no outro and no end scene. The film stops 0.3-0.5 s after
  the last VO word (the master already ends at `vo_total`, about 0.35 s after
  `vo_end`). Skip the concat. Make the final with `-c:v copy` and
  `afade=t=out:st=<vo_end>:d=<tail>` on the audio so there is no click.
  `qc.py static` checks the tail is 0.3-0.5 s (`ending none: tail`).

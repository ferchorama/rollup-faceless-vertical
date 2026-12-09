---
name: rollup-faceless-vertical
description: Build a faceless 9:16 news short (1080x1920, 60-90s) from a topic, a sourced script and a voiceover, ending on an unchanged Rollup outro. Use when asked to make or fix a vertical/faceless/data-driven news short, a TikTok/Reels/Shorts explainer, a triple-hook market video, or to turn a researched story plus a VO into a rendered master. Covers the daily topic scan and sourcing rules, choosing one of six script formats, the plan that states how this film differs from the last, the script, word-timed karaoke captions, the beat plan snapped to the voice, the look (dark broadcast, or the separate white paper look from 2026-11-27), the shot grammar (treatment, variant), audio-reactive motion, a ducked music bed, verification gates, the delivery encode and the folder layout. Runs on Remotion (React, rendered frame by frame) and works in any agent harness.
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

**Both libraries are required, not optional.** Every film is checked against them:

- **`github.com/coreyhaines31/marketingskills`** before the script is locked: `copywriting`
  for the hook and the no-AI-tells rules, `copy-editing` when tightening an existing draft,
  `social` for the first line, `video` for pacing.
- **`github.com/iart-ai/motion-skills`** whenever a beat animates data or type. Read
  `data-animation-skills/skills/chart-animation` for line/area reveals, bar races, count-up
  tickers and batch charts; `animated-infographic` for stat cascades, icons and connectors;
  `tiktok-video-skills` for vertical pacing and safe areas. A data beat that was not checked
  against them is not finished.

Read them on the web: do not ask the user to install anything, and they are never runtime
dependencies. Where a library and this skill disagree, this skill wins.

## Where your files go

Never inside this skill's folder. Pick the project folder in this order:
1. **A folder the user names** for this job: use it.
2. **Otherwise `vertical_root`** in `~/.rollup-local.json`, the one per-machine settings file every Rollup
   skill reads (also `ROLLUP_VERTICAL_ROOT` as an environment variable).
3. **Still unknown:** ask the user once where vertical films should live, then save the answer so no
   later session asks again:
   `python -c "import json,os,sys;p=os.path.expanduser('~/.rollup-local.json');d=json.load(open(p)) if os.path.exists(p) else {};d['vertical_root']=sys.argv[1];json.dump(d,open(p,'w'),indent=2)" "<their folder>"`

That root is the `<workspace>` of `references/naming.md`, whose layout (date folders, finished
cuts delivered into the date folder, versions that only go up) applies inside it.
Venvs, model caches and toolchains go in the project folder too, never in the skill or the user profile.
Say the folder you used in your reply.

## The one law

**The voice is the clock.** No scene starts on a number you typed. Every beat, every
caption word and every sound starts on a word from the transcript. A hand-typed
`5.5s` is the defect this skill exists to remove: it survives one edit and then
silently desynchronises the whole film.

The third law: **a named person is a quotation.** When the voice says a person's name, that
beat is a quotation in the house format — kicker, attribution, serif quote with its key phrase
on an accent block, a stat pill, and the person's portrait cut out over the lower half. Never a
plain card in body type, never a stock face. `references/quoting.md` is the format.

The second law: **a real asset with a known source, or nothing.** No invented logo,
no stock photo of a person, no downloaded sound without a licence trail (sound effects are Earshot renders), no
number without a line on screen saying where it came from.

## Read in this order

| When | Read |
|---|---|
| **Layout, cut-out and frame-checking lessons that have bitten** | the four sections below |
| **Before you draw a single element: borders, pills, emoji, dimming, type size** | this file, "Screen hygiene" |
| **Any chart or bar: the two arithmetic traps that clip it** | this file, "Charts, and the arithmetic that clips them" |
| **A second host, or a new voiceover take** | this file, "Two hosts, and a new take" |
| Always, first | this file |
| **Choosing the shape of the film, and proving it is not the last one** | `references/formats.md` |
| Why a viewer stays, and what loses them | `references/engagement.md` |
| Choosing and sourcing the story | `references/research.md` |
| Writing the script and the hook | `references/script.md` |
| **Checking the script against the marketing copy rules before it locks** | `references/script.md`, and the marketingskills library below |
| The look, the grid, the type scale | `references/look.md` |
| **The paper (white) look: its own parameters, from vertical/2026-11-27** | `references/theme-paper.md` |
| **Quoting a person: the one format, and when it is mandatory** | `references/quoting.md` |
| **Filling the frame, and the mistakes that cost a day** | `references/density.md` |
| The effects catalogue, and what each beat uses | `references/effects.md` |
| Themes, and how they differ from treatments and variants | `references/themes.md` |
| Building the scenes | `references/composition.md` |
| Captions, SFX, the mix, the music bed | `references/audio.md` |
| The delivery encode, GPU or CPU | `references/hardware.md` |
| **Where every file goes, and what it is called** | `references/naming.md` |
| Before you report a file | `references/qc.md` |
| Where the time goes, and what to run first | `references/performance.md` |


## Choose the look: dark (default) or paper (white)

Every film is built in one of two looks. They are **separate concepts**, not one design in two
colours. Ask the user which one when the brief does not say; it is a whole-film choice made before
layout.

| | **dark** (default) | **paper** |
|---|---|---|
| What it is | a broadcast package | a printed broadsheet that turns its pages |
| Parameters | the house rules below (2026-12-02 and 2026-12-03) | the parameters found in `vertical/2026-11-27` (Fed Hike "A skill" v6), plus the user's 2026-12-03 additions (host byline, generous `#F7931A`, icons, diagrams and motion), all in `references/theme-paper.md` |
| Reference | `vertical/2026-12-03/the-lock-project`, `vertical/2026-12-02/dry-forest-project` | parameters: `vertical/work/2026-11-27-fed-hike-a2` (composition `FedHikeA2`); full film: `vertical/2026-12-03/the-lock-paper` (white v3 = current default) |
| Kit | `src/lib/ui.tsx` of the reference projects | `remotion/themes/paper/` (components, motion kit, and the worked example `example-the-lock/`) |

The dated house-rule sections below define the **dark** look. They do not carry over to a paper
film: no photo behind every beat, no glass, no yellow karaoke box, no 36 px override of the paper
type scale. The host still appears: the paper look has its own byline (top-left, opposite the masthead). A paper film follows `references/theme-paper.md` and nothing
else for its look.

## House rules added 2026-12-02 (Dry Forest) — dark look; these win over older lines below

Registered at the user's request after the 2026-12-02 short. Where an older line in this file
disagrees (caption size, the 2-4-word karaoke page, the no-portrait default), this section wins.

**1. Captions are the `rollup-karaoke-captions` style, scaled to portrait.** Same look as
`../rollup-karaoke-captions/references/style-spec.md`, every number a ratio of cap height
(`cap = 0.04537 x 1920 = 87 px`): Barlow **Bold** caps (not Condensed, not Montserrat), white
fill, black outline 0.061 x cap, no shadow, no scrim, no animation; the spoken word is black on a
**`#FEEB02`** box with square corners and padding 0.327 / 0.184 / 0.122 x cap (top / bottom / x).
One centred line per page; a page breaks on a >0.55 s gap, at sentence end (`. ? !`), at a scene
cut, at 8 words, or at 86% of frame width. The type is static per page; only the box hops, and it
cuts (no easing). Only a single word wider than the line may shrink. Baseline y 1606 (box
1491-1622), above the platform chrome. Reference implementation:
`remotion/src/components/KaraokeCaptions.tsx` (measures with canvas after the font loads).

**2. Every beat has a background photo of what is being said, moving slowly.** Real, downloaded,
recorded in `backgrounds/manifest.json`; matched to the spoken words of that beat (3D printer under
"3D printing", cracked earth under "drought", the US Capitol under "the stablecoin law", 50 Hudson
Yards under "BlackRock"). Motion is one slow move per beat: scale 1.04 -> 1.14 plus a 30 px drift,
3 px blur, 70% black tint (stronger at top and bottom for the headline and captions), the faint
120 px grid drifting over it. Never a pulse, never a light sweep. **Only the photo moves:** the content layer (headline, cards, charts, portraits, captions) never zooms, pushes or drifts with it; content moves only through its own entrances. A whole-scene push-in reads as the frame breathing and was rejected by the user on 2026-12-02. Component: `Photo` in the Dry
Forest project (`vertical/2026-12-02/dry-forest-project/src/lib/ui.tsx`).

**3. Icons are Lucide** (`https://github.com/lucide-icons/lucide`, npm `lucide-react`, ISC).
One stroke family on a 24 grid, stroke 1.6-2.2, recoloured per beat in white or grey (yellow
only if that beat's accent is yellow). No emoji, no hand-drawn icon when Lucide has one.

**4. Up to two portraits per film, of people the voice names** (three or more when three or more are named: rule 11). Black and white with an 8 px white
keyline, made with `scripts/cutout.py` (resize to final height -> ISNet segment -> keyline ->
desaturate last; base and the sides where shoulders leave the source frame are dissolved).
Usage: `python scripts/cutout.py <src> <out.png> <height_px> <project>/.rollup-env/faceless-vertical/cache/models/isnet-general-use.onnx [l,t,r,b crop fractions]`; pass `u2net.onnx` as the model for the fallback. Pick a source photo whose subject
separates from its background: a dark suit on a dark set loses a shoulder in both models (the
2022 Saylor video still failed; the 2016 studio portrait works). Placement: head and shoulders
upper right, at least 500 px tall, **anchored behind the top edge of the person's quote card**
(the card overlaps the dissolved base by ~90 px) — never floating beside a card, never cut by the
frame edge (`left + width <= 960`). Flies in from its edge, unrotates, settles, slow drift.
Library copies: `logos/photos/*-cutout.png` (licences in `logos/photos/README.md`).

**5. Real brand logos, downloaded.** Commons or the brand's press kit (`logos/manifest.json`), or
Simple Icons (CC0, npm `simple-icons`) for crypto marks. Single dark ink set to white for the dark
plate, brand colours unchanged (Strategy keeps its orange B). Anything with no obtainable file is
set in type in a rectangular tag and listed in the report.

**6. Yellow is rationed, and so is the italic serif.** Yellow text only for: the hook number, at
most one payoff number per act (900X -> 10X, 15 YEARS), the spark, the karaoke box, a THEORY
dashed outline if it is the beat's only accent. Everything else is white or grey; dissent beats use
amber. The Instrument Serif italic keyword appears in **five headlines at most** (hook, open loops,
the closer); every other headline is plain Barlow Condensed caps.

**7. The identity lockup is on for the whole film**, top-left at y 104-230, as in the 2026-11-30
cuts: the Rollup mark at **>= 270 px wide** | divider | 96 px avatar in a yellow ring | name +
handle (e.g. Robbie @robbieklages) | role line. Headlines start at y 250 under it.

**8. Getting assets when the shells cannot reach the web.** The sandbox shells (cloud and the
desktop VM) are proxied and refuse Wikimedia and most sites; npm, PyPI and GitHub work. Use the
Claude built-in browser: open commons.wikimedia.org, query the API from the page
(`prop=imageinfo&iiurlwidth=2400&iiextmetadatafilter=LicenseShortName|Artist`), fetch the blob and
save it with an `<a download>` click (files land in Downloads, named `rollup-*`); ask the user to
move them into the project folder, then stage them. Record page, licence and artist in the manifest.

**9. Encode on the user's computer.** All delivery encodes run on the user's machine, not the cloud
workspace: move the render master to the project folder and run ffmpeg there. The desktop shell is
a Linux VM without the GPU (`h264_nvenc` fails with "Cannot load libcuda.so.1"), so it encodes
libx264 on the user's CPU; for NVENC, give the user the Windows command (`-c:v h264_nvenc -cq 19
-preset p5`) or run it through a Windows-side tool when one is available. Render Remotion with
`--concurrency=1` on Linux Chrome 158: at 2, about 1 frame in 4 came back tiled; scan the master
for repeated tiles before delivering.

## House rules added 2026-12-03 (The Lock) — dark look; these win over older lines above and below

Learned on `vertical/2026-12-03/the-lock-project` (8 tech giants' post-quantum statement, Andy +
Robbie cuts). Where an older line disagrees (the two-portrait cap, monogram avatars on X cards),
this section wins.

**10. A quoted X post shows the handle's real profile picture.** Never a glass monogram, even if
the brief asks for monograms. Fetch each quoted handle's current picture per video:
`curl -sSL -A "RollupVerticalBuild/1.0 (asset fetch)" -o public/avatars/<handle>.jpg "https://unavatar.io/x/<handle>?fallback=false"`
(lower-case file names, 3 s between requests, 400 x 400 jpg). Look at the contact sheet before
use: the picture is whatever the account shows today (a rocket, a cartoon, laser eyes), and that
is correct. Use it on every card that stands for the post, including reprises (cards that crumble
later). Record handle, URL and date in the manifest. A monogram stays only for a quote that is
not an X post (a podcast, an interview). Helper: `pfp(handle)` in
`the-lock-project/src/components/Cards.tsx`, `Avatar` takes `src`.

**11. Three or more people named means three or more portraits.** The two-portrait cap in rule 4
does not apply when the voice names three or more people with free photos: give each a
portrait-led beat (cut-out upper right, card anchored over its base). When the only free photo is
low resolution, use a 320 px B&W circle crop centred on the face instead of a cut-out. Check that
a `photo` field spread in from `data.json` does not override the circle (`{...V.x, photo:
undefined, circle: ...}`): it rendered one face full size.

**12. Ration the hero prop.** A film about "the lock" drew a padlock in every beat and the user
called it overused. The hero prop gets at most four beats (hook, one mid-film turn, finale);
every other beat uses a Lucide icon, a real logo, a portrait or a data card. The background
photos must not repeat the prop either (no padlock photos behind a padlock scene).

**13. Type floor 36 px for anything read on a phone.** Tags, dates, handles, titles, labels and
roster chips are >= 36 px at 1080 wide (the qc gate's 24 px is a floor, not a target). The identity
lockup keeps its house sizes. When a line would wrap at 36 px (handle + title beside an avatar),
put the second part on its own line; never shrink it.

**14. A group of signatory logos is a grid of square tiles.** Not wide wordmarks in a row: they
cannot share a height, so they never align. Use each brand's square mark (Simple Icons, CC0, or
the brand's app icon), all in identical tiles (196 x 196, 104 px mark, the name in Barlow
Condensed 36 caps below), on a 4 x 2 grid with equal gaps, aligned to the 60 px margin. **Anthropic's
real mark is the "A\" glyph** (Simple Icons `anthropic`); never typeset "A\" or use a lookalike.
Multi-colour marks (Google G, Microsoft squares) keep their colours; single-ink marks go white.

**15. The VO never repeats the hook at the end.** If the script's last line restates the opening
line, cut it from the VO in the silence after the real last line (0.12 s fade, keep the uncut
take as `vo-full.wav`) and fix the script source too, so the next voice is generated without it.
The loop already returns to the hook; saying it again doubles it.

**16. Hand over a TTS-ready script.** When asked for the script for another voice, give the
`.md`'s VO text as plain paragraphs with `<break time="0.6s" />` after each paragraph (the
user's format; check `references/audio.md` for which models honour break tags), and save it next to
the brief as `vo-script.txt`.

**17. Wikimedia Commons rate limits: slow down, never disguise.** On HTTP 429, honour
`Retry-After` (else back off 15 s x attempt), pace 3-4 s between requests and ask for standard
thumbnail widths (`iiurlwidth` 1280). Never switch to a browser User-Agent to get round it: the
permission classifier blocks that as unauthorised access. Keep the honest UA
`RollupVerticalBuild/1.0 (asset fetch)`.

**18. Whisper on a new take: clean the tail.** faster-whisper large-v3-turbo added tokens after
the last spoken word (hallucinated in trailing silence) and split tokens (`U .S.`, `co -CEO`).
Truncate after the known last word, merge splits, fix name spellings, then run `align_vo.py`
(wav2vec2) on the cleaned list. Set the last word's end from `silencedetect -40 dB`, not the
aligner, so the loop hold starts after the voice.

**19. Delivery encode on the Windows box (RTX 3060).** Remotion renders with `--gl=angle` (GPU).
The raw is full-range `yuvj420p` and the mix is about -12 LUFS; the delivery pass fixes both:
`-vf "scale=in_range=full:out_range=tv,format=yuv420p" -c:v h264_nvenc -preset p5 -rc vbr -cq 19 -b:v 0 -profile:v high -color_range tv`
with two-pass `loudnorm=I=-14:TP=-1.5:LRA=11:<measured>:linear=true`, AAC 256k 48 kHz,
`+faststart`. Under Git Bash the per-project `scripts/make.sh andy|robbie|both [--stills t,...]`
is the bash twin of `make.ps1`: it flips `variant.ts`, type-checks, renders, measures, encodes,
verifies, and leaves the switch on `andy`. Per take, `scripts/timing.py` keeps its own leading
trim and measured speech end (`TAKES[...]`), writing `timing.<who>.ts`.

## The script is checked against marketingskills before it is locked

Every script is run past **https://github.com/coreyhaines31/marketingskills** before the voice
is cut, and the result is written into the delivery report. Read
`skills/copywriting/SKILL.md` for the rules that apply to a short, and `skills/copy-editing`
when tightening an existing draft; `skills/social` and `skills/video` are useful for the first
line and the pacing. What to check, at minimum:

- **No AI tells**: contrast reveals ("it's not X, it's Y"), negation lists ("no X, no Y"),
  trailing pile-ons after a finished claim, self-answered questions ("The result? 3x faster"),
  stock openers ("here's the thing", "in today's world").
- **Ration the punch**: one or two lines get to land; the rest are plain and specific.
- **Claims must be supportable.** A qualifier that the evidence requires is not a tell and is
  not removed to sound confident: if no lab has confirmed a break, the script says so.
- **Could a competitor say this sentence?** If yes it is not saying anything; rewrite from the
  facts or cut it.

Record in the report which lines changed and why, or that the script already passed. This is a
craft reference, like the motion-skills link: do not ask the user to install anything, and never
invent a statistic to satisfy a rule.


## Layout arithmetic that has bitten

Each of these shipped as a visible defect. They are arithmetic, not taste:

- **A numeral must be clamped to its column.** A "big date" at a fixed font size overflows into
  whatever sits beside it (`HAWK`, `NOW`, `CIRG`, `TODAY` all did). Size it as
  `min(cap, column_width / (0.62 * characters))`, and never let a long label inherit the size of
  a two-digit number.
- **Columns start inside the frame.** A timeline whose label box is 90 px wider than its marker
  pushes the first column off the left edge; lay out `x = firstX + i * pitch` with `firstX`
  chosen so `firstX - labelHalfWidth >= 60`.
- **A card and a portrait never share a column.** When a beat has both, the card takes the left
  column and the figure takes the right; hiding the week strip in that layout is cheaper than
  finding space for it.
- **A portrait sits inside the visual panel, upper right** — not bleeding off the bottom edge and
  not parked in the middle. Its bottom must stay above the caption band.
- **A background photo needs the plate to be transparent.** An opaque ground drawn after the
  photo hides it completely; this looked like "the photo is not loading" for an hour.

## Assets: the cut-out order, and real logos

- The person cut-out is produced in this order and no other: **resize to final pixel height ->
  segment -> draw the keyline in final pixels -> desaturate last**. Resizing after drawing the
  line softens it; desaturating before compositing leaves colour on the antialiased edge; a
  bbox crop after masking makes every portrait land at a different scale.
- A cut-out with a hard cut edge needs its base dissolved (a bottom mask) or the edge reads as a
  pasted rectangle.
- Portraits animate in — fly from their edge, unrotate, settle, then drift. A figure that appears
  fully placed reads as a sticker.
- **Brand marks must be real files.** If the library has no mark for an organisation the voice
  names, render the name in type and say so in the report. Never invent a logo, and never show a
  brand the sentence does not name.

## Check the frame before you render

`qc.py` knows the old card geometry, not these zones, so it will pass a frame with a collision in
it. Before a full render, take a still at the midpoint of **every** shot and look at all of them.
A shot that was only checked at its first frame is not checked: elements land on springs, and the
collision appears 0.4 s later.

## Palette: one accent per act

Keep a fixed accent set and assign one accent per act — headline, card border, chapter rule,
rail and progress bar all follow it. A single accent for the whole film is the reason a cut reads
as one long graphic rather than five movements.

## Setup (run this first)

The agent installs the toolchain itself into this folder. Do not ask the user to
install Node, Python, uv, ffmpeg, or a browser.

```bash
# Windows
powershell -ExecutionPolicy Bypass -File .\setup.ps1

# macOS / Linux
./setup.sh
```

Setup is idempotent and stays inside `<project>/.rollup-env/faceless-vertical/`, never
inside this skill folder. It installs portable Node into `.rollup-env/.../tools/node`,
runs `npm ci` in `remotion/` (lockfile-pinned Remotion 4.0.547) and downloads Remotion's
own headless Chrome (`remotion browser ensure`). Run it from the project folder; if the
current folder is the skills library it stops and asks for `-Work <project>`. It needs no
admin rights and does not change the system PATH. Involve the user only
when something strictly requires them, and say exactly why:

- An API key (copy `.env.example` to `.env` and fill `ELEVENLABS_API_KEY`) when
  this job will call that service. Setup itself does not need a key.
- An admin or UAC prompt, only if no user-space install exists (this setup
  should not need one).
- A license acceptance the vendor requires a person to click.

After setup, load the local tools before any other command (the path is printed at the
end of setup; it points into the project's `.rollup-env`):

```powershell
# Windows PowerShell
. <project>\.rollup-env\faceless-vertical\tools\env.ps1

# macOS / Linux
source <project>/.rollup-env/faceless-vertical/tools/env.sh
```

`scripts/tooling.py` also resolves them automatically. Do not assume `node`,
`ffmpeg`, or `python` are on the system PATH.

## Pipeline

```
0  shelf        formats.py       pick one of six structures, never the last one used
1  plan         plan.json        theses + how this film differs from the previous
2  topic        research.md      scan + score + pick, 7-day dedupe
3  research     research.md      primary sources, every number dated
4  script       script.md        195-215 words, one section per plan beat, triple hook
5  voice        audio.md         the VO you were given, or TTS; 61-81 s gate
6  transcribe   transcribe.mjs   whisper.cpp via Remotion -> 2-voice/words.json
7  align        align_vo.py      forced alignment into 2-voice/words-aligned.json
8  beats        beats.py         every scene snapped to its anchor word
8b assign       assign.py        pick each beat's arrangement + treatment away from the last films
9  captions     captions.py      word-timed pages -> 2-voice/captions.json
9b energy       audio_analysis   the voice's loudness + onsets -> audio-envelope.json
10 film         build_film.py    spec + beats + energy -> film.json + public/
11 check        qc.py static     plan, format, variety, timings, captions, geometry
12 look         stills.mjs       look at the frames before rendering
13 render       render.py        remotion render --gl=angle + yuv420p CRF re-encode
14 outro        ffmpeg           append the outro unchanged, letterboxed
15 deliver      organize.py      layout, READ ME, checks report, history ledger
16 qc           qc.md            the gates, with the numbers in the report
```

## Quick start

```bash
# 0. setup (the agent runs this once per machine; see Setup above)
#    powershell -ExecutionPolicy Bypass -File .\setup.ps1
#    . .\.tools\env.ps1

# 1. a project, in the one layout every project uses (references/naming.md)
python <skill>/scripts/organize.py new --project "work/2026-11-26 bitcoin-thanksgiving"
cd "2026-11-26 bitcoin-thanksgiving"
#    you supply: 2-voice/voice.mp3, 1-script/script.txt

# 2. the shape of the story, before a single scene exists
python <skill>/scripts/formats.py                       # the shelf
python <skill>/scripts/plan.py new --project . --format timeline \
    --thesis "one sentence a person could argue with" \
    --different-from "what this film does that the last one did not"

# 3. voice -> words -> the clock
node <skill>/scripts/transcribe.mjs --audio 2-voice/voice.mp3 --out 2-voice/words.json --model small.en
python <skill>/scripts/align_vo.py --audio 2-voice/voice.mp3 \
    --transcript 2-voice/words.json --out 2-voice/words-aligned.json --apply 2-voice/words.json
python <skill>/scripts/beats.py --transcript 2-voice/words.json --beats beats.json --out .
python <skill>/scripts/captions.py --transcript 2-voice/words.json --out . --config capcfg.json
python <skill>/scripts/audio_analysis.py --project .   # loudness + onsets: the picture reacts
python <skill>/scripts/audio_prep.py --project .

# 4. the picture (one scene per plan section, each carrying its role)
python <skill>/scripts/assign.py --project . --write     # arrangements + treatments, away from the last films
python <skill>/scripts/build_film.py --spec 4-cuts/FINAL/film-settings.json \
    --beats 2-voice/beats.json --out .

# 5. verify, look, render
python <skill>/scripts/qc.py static --project .        # plan, format, variety, timings, captions
python <skill>/scripts/qc.py timing --project .        # caption drift, SFX budget, music duck
python <skill>/scripts/qc.py build --project .         # tsc + film.json integrity
python <skill>/scripts/qc.py overlap --project .       # element-box collisions, logo anchoring
node <skill>/scripts/stills.mjs --project . --at 0,3,12,30,58,76
python <skill>/scripts/render.py --project . --draft --out out/draft.mp4
python <skill>/scripts/qc.py frames --project . --video out/draft.mp4
python <skill>/scripts/render.py --project . --out renders/master.mp4

# 6. outro, delivery, the last gate
python <skill>/scripts/encode.py finish --src renders/master.mp4 --out final.mp4
python <skill>/scripts/qc.py delivery --project . --video final.mp4

# 7. put it where a person can find it, and remember it
python <skill>/scripts/organize.py finish --project . --video final.mp4
```

`<skill>` is this folder. `render.py` and `stills.mjs` take the project folder.

## Runtime gates

| Gate | Value | Why |
|---|---|---|
| Plan | a format on the shelf, a thesis, and a real `different_from_last` | a film with no stated shape inherits the last one |
| **Triple hook** | **frame 0 carries the text band and the visual at full size (opacity >= 0.95); the hook holds >= 3.0 s; a hook is never `photo-led`** | the first three seconds are the only ones every viewer sees |
| Variety | similarity **< 0.72** against the last 5 films (`history.py`) | the anti-repeat gate: it fails a rerun |
| Treatments | **>= 2** of the 3 used in a film of 4+ beats | one treatment everywhere is one look |
| Arrangements | **>= 2** per scene type that appears 3+ times | six layouts exist; use two of them |
| Voiceover | **61-81 s** (`ending: designed`), **61-89 s** (`ending: none`) | hard stop above the limit; never time-stretch. With no outro the VO is the film, so it may run to 89 s and the total stays under 90 s |
| Total with outro | **> 60 s and < 90 s** | platform window; target max 89 s |
| Script length | 195-215 words | measured at 69-79 s of VO |
| Aspect / fps | 1080x1920, 30 fps | vertical, platform native |
| Codec | H.264 + AAC, yuv420p, +faststart | social-safe |
| Beats | a new visual every 3-5 s | retention |
| Captions | word-accurate, 2-4 words a page | muted viewing |
| Audio | envelope covers the VO, loudness std **>= 0.02** | the picture has to react to the voice, not just follow it |
| Music | gain **<= 0.20**, ducked while speaking | a bed that fights the voice is worse than silence |
| Loop **or** closer | `designed`: last voice frame matches frame 0 (SSIM **>= 0.90**). `none`: closer differs (SSIM **<= 0.60**) | one ending, not both |
| Motion energy | mean frame difference **> 1.4** | below this the film reads as a slideshow |
| Colour | **> 2%** of pixels chromatic | below this it reads as grey |

If the VO comes in over its limit (81 s with an outro, 89 s with `ending: none`): **stop and report it**. Do not speed it up, do not cut
the outro, do not trim words you did not write.

## The geometry you must use

Measured on 1080x1920 — these are the numbers `qc.py overlap` enforces, not preferences. The three platforms' safe areas do not agree, and the
intersection is far tighter than the "top 180 / bottom 384" rule of thumb:

```
x  120 .. 888   (hard edge, upper band, y 288 .. 840)
x  120 .. 780   (hard edge, lower band, y 840 .. 1248)
y  288 .. 1248  is the only band any text may occupy
```

Those are the **hard edges** `qc.py overlap`/`edge` fail at. Content is placed 6 px inside
them: the content column is `left 126, width 654` (`126..780`), which is why every scene
component uses those numbers and why a headline placed at 120 measures 120 and trips the
edge gate. When a document says "126", it is naming the content column; when it says "120",
it is naming the edge. Both are correct and neither is a place to type text.

- `y < 288` is the Shorts/TikTok top chrome. Nothing readable there.
- `y > 1248` is the caption bar, handle and action rail. Nothing readable there.
- `x > 780` below y 840 is the like/comment rail.
- Caption band: `left 120, width 660, top ~1100, height ~112` when a disclaimer sits under it
  (`top ~1116, height ~124` without one).
- Beat text starts at `top 300`: Barlow's line box rises about 6 px above its `top`, so
  `top 292` measures 286 and trips the Shorts top edge.
- An always-on disclaimer is **not used**. There is no disclaimer line: the outro and the
  brand bug are the sign-off. A spec that carries `disclaimer` is ignored and the caption
  band reverts to the no-disclaimer geometry (`top 1116, height 124`).

A hook box may sit at y 292; a chart may run to y 1040; a source line at y 1032; the
caption band below that. Use `data-layout-allow-safe-zone` only when a deliberate
full-bleed graphic is meant to sit under the chrome, and say why in the report.

**Decorative layers sit outside the content bands.** A theme's ticker, slab or bar
goes at `y > 1268` (under the caption rail) or `y < 288`; the brand bug occupies
`top 214`, so a strip at `y 232` collides with it. Bands cross the frame; they never
cross the words.

## The look is the rule (the Remotion prompt style)

This is the house system, derived from the production prompts. It is not a per-film option.

**The frame, top to bottom (1080x1920):**

| zone | y | contents |
|---|---|---|
| headline | 250-520 | the claim, Barlow 800, ALL CAPS, 78-110 px, max two lines |
| main visual | 540-1300 | a chart, a diagram or a figure. Never a full-bleed photo as the subject |
| captions | 1330-1520 | karaoke, see below |
| type column | x 60-1020 | everything readable lives inside this |

- Ground `#0B0B0F`, a faint static 120 px grid at ~4% white, and a vignette. No motion in the plate.
- Ink `#FFFFFF`, secondary `#A1A1AA`, accent `#FFED00`, confirm `#22C55E`, deny `#EF4444`.
- Cards: radius 28 px, `#16161D`, 2 px border in the accent, soft shadow. Cards pop on a spring.
- Charts are drawn as SVG: axes, gridlines, a path that reveals with `strokeDashoffset`, dots that
  spring on, labels on their marks. A number on screen comes from data, never from decoration.

**The background is a slow-moving photograph.** Every beat carries a real, topic-matched photo,
tinted near-black, with exactly one slow move: a 1.00 -> 1.08 push across the beat. It is a
background, not an event.

Forbidden, and each has shipped as a defect at least once:

- **no pulsating background** — no rings, breathing glow, throbbing grid or opacity loop;
- **no diagonal light-streak / light-leak sweep** across the frame;
- no gradient mesh, no colour wash behind the type.

**Captions are karaoke, and these are the mechanics** (superseded 2026-12-02 by "House rules added 2026-12-02", rule 1: the rollup-karaoke-captions style). Word-timed from the forced alignment,
2-4 words per page, ALL CAPS Barlow 800 at 72 px in the 1330-1520 band. Inactive words are white
with a 6 px black outline; **the word being spoken is a yellow box with black text**, sitting
slightly proud of the line. The caption never moves to a new page mid-word and never covers the
main visual's axis.

**A named person is a cut-out.** When the voice names someone, that beat carries their portrait:
monochrome, separated from its background, with a baked 8 px white keyline, bottom-anchored
inside the safe zone (right edge at or inside x 1020, bottom at or above y 1300) so the caption
band and the platform chrome stay clear. Source the real photograph, never a stock face, and
record its licence in the project.

**Cut the beats into shots, and take the shot list from the transcript.** A beat is not one held
frame. Build the shots by splitting the voice into its actual sentences (terminal punctuation in
`words.json`), one shot per sentence, splitting any sentence longer than about 6 s at a clause
boundary. A 19-shot cut over 64 s is normal; a 5-shot cut is the defect. Because the durations
come from the voice, they cannot be forced into a neat curve — do not invent a decaying schedule
and then squeeze the audio to fit it. Sequential shot times are **clamped** so a shot can never
start before the previous one ends.

**What the frame says is what the voice says.** Every headline, card and label is lifted from the
sentence being spoken in that window, not written separately:
- a headline uses words from that sentence (`"Nature reported rumors"` -> `NATURE REPORTED /
  RUMORS`);
- a number on screen is a number the voice says at that moment;
- a card never carries a claim from a later or earlier sentence;
- a shot whose sentence has no number gets no number.

When a film is cut in the prompt style, this shot-list rule sets the pacing and the older
fixed-section rhythm does not apply. The sections and roles still describe the STORY; the
shots describe the EDIT.
Write the shot table with a script that reads `words.json`, so this is true by construction and
re-derives itself whenever the voice changes. Hand-written shot tables drift within one edit.

**Every element earns its place with an entrance, and nothing floats.** A portrait flies in from
its edge, unrotates and settles on a spring, then keeps a slow drift; a card pops on its word;
a chart path draws; a number springs up. Anchoring matters as much as motion: a figure is
pinned to a frame edge or to a shared baseline with the card beside it, never parked in the
middle of the composition with air on every side.

**Removed on purpose: no disclaimer line, and no sources or references on screen.** No source
line, no domain, no "Data: …" chip, no footnote, no handle used as a citation. Provenance lives
in the project's `SOURCES.md` and in the delivery report, never in the frame.

**No appended subscribe clip.** The film ends on its own closer — the last beat already carries
the follow/subscribe ask. Never cut an existing vertical subscribe video onto the end, and never
letterbox a landscape one into the frame: bars top and bottom are the fastest way to make a
finished short look like a trailer for something else. `ending: none` is the shipping default.

## Three axes, and what each one decides

A film used to have one decision — the theme — and it restyled everything without changing
anything. There are now four, each answering a different question, and three of them vary
per beat:

| Axis | Key | Decides | Varies per | Values |
|---|---|---|---|---|
| **Format** | `spec.format` + `plan.json` | the sections and their order | film | `anatomy`, `thesis`, `timeline`, `three-numbers`, `one-chart`, `q-and-a` |
| **Treatment** | `treatment` | what is visually in charge of the beat | beat | `chart-led`, `type-led`, `photo-led` |
| **Variant** | `variant` | how the graphic is drawn | beat | `bars`: `rows` \| `columns` \| `lollipop`; `counter`: `rows` \| `hero` \| `split` |
| **Theme** | `spec.theme` | the skin: decoration, type styling, guaranteed motion | film | `broadcast`, `terminal`, `poster`, `harvest` |

`chart-led` is the default and the old behaviour: type above, graphic filling the band.
`type-led` grows the headline and compacts the graphic to the lower band. `photo-led` lets
the photograph carry the beat, drops the type into the lower third and withholds the data
graphic — so it refuses a beat with no `bg`.

Two films can share a format and a theme and still look unrelated, because the treatments
and variants differ. That is the point: structure, subject and skin vary independently.

Themes are described in `references/themes.md`. A new theme costs two entries (the name in
`build_film.py` and `types.ts`) plus a `Look` and some decoration — it is the cheapest of the
four to add and the least powerful, which is why it no longer carries the variety.

## What the short is made of

**Triple hook, all three saying the same thing.** One on-screen box (two lines, line 1
highlight, line 2 accent), one spoken line that adds rather than repeats, and one
visual that makes the topic obvious before a word is read. Frame 0 has all three at
full size, so frame 0 is both the thumbnail and the loop target.

**Beats that pay the hook off**, 3-5 s each, one per section of the plan. Each one number
and one picture: a bar set, a price ladder, a gauge, a probability bar, a quote card, a
stacked unit count — drawn as `rows`, `columns` or a `lollipop`, under a `chart-led`,
`type-led` or `photo-led` treatment. One idea per beat. Nothing on screen that the voice is
not saying at that moment.

**A loop, or a closer — one, not both.** These are different endings and the spec picks one:

- `ending: designed` — the last beat of the voice section **is** the frame-0 component,
  pixel for pixel, then the outro. The loop is the end: `qc.py frames` requires the last
  voice frame to match frame 0 (SSIM ≥ 0.90) and the closing card to be absent.
- `ending: none` — there is no loop. The last beat is a forward-looking "what's next" card
  with its own graphic and its own background, and `qc.py frames` requires it to differ from
  the hook (SSIM ≤ 0.60).

The old rules contradicted each other here (a mandatory loop *and* a mandatory
non-hook closer), which is why delivered films resolved it differently. Pick the ending,
then satisfy that ending's gate.

**The outro**, unchanged, letterboxed, hard cut, no logo or text over it. The brand
bug is on for the whole VO and off for the outro.

## House rules that are not style preferences

- **No faces, no photos of people.** Names appear as type. A person is a credit line. Three exceptions exist: the host's own avatar inside the identity lockup; a named subject's cut-out portrait, shown at the beat that names them and not before; and the real X profile picture on a quoted X post card (house rule 10). A stock face, a look-alike or a generated face is still refused.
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
- **No sources or references on screen.** No source line, no domain, no "Data: …" chip, no
  footnote. Provenance lives in the project's `SOURCES.md` and in the delivery report, never
  in the frame: a viewer never reads a citation in a 9:16 short.
- **No em dashes, no hashtags, no handles on screen** — with one exception: the identity lockup carries the host's handle at 34 px beside his name.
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
- **Sound effects only where something happens on screen**, and only Earshot takes from `assets/sfx` (user 2026-12-08).

## Screen hygiene: no borders, no pills, no emoji, no dimming

- **No side borders.** An element is outlined all round in its own colour, or it has no
  border at all. A thick left rule — on checklist rows, quote cards, source chips, column
  lists — is the tell of a generated layout. `border-left` is banned; the same colour goes
  round the whole box.
- **No pills.** A rounded capsule wrapped around a phrase is the second tell, and five of
  them stacked is a menu, not a graphic. Credits are rectangular tags with a colour rule,
  facts are ruled lines with a square marker, labels are small bars, buttons are boxes.
- **No dimming for emphasis.** Marking the active item by fading its siblings to 55% makes a
  third of the frame unreadable at phone size, and a reviewer reads it as a rendering fault.
  Mark the active item with its outline, its accent and a 1.5% scale; leave the rest at full
  strength.
- **No emoji.** Not in a headline, not in a button, not inside a quoted post. An emoji is a
  different glyph on every device and reads as a placeholder. Draw a line icon instead: one
  stroke weight on a 24x24 grid, recoloured per scene, in one file (`src/components/Icons.tsx`).
  A quoted post that is nothing but emoji is a post worth dropping.
- **One idea per beat.** Two elements that both need reading is one too many. A scene carrying
  a subject, a number and a comparison is three beats, not one panel: the subject dissolves as
  the number lands, and the number gives way to the claim.
- **The mobile floor.** The film is watched at ~400 px wide, so nothing on screen is below
  **30 px at 1080** (about 11 px on a phone). Body 32-42, claims 66-76, hero numbers 250,
  karaoke 64-78. A size that reads correctly in a desktop preview is one third too small.

`qc.py hygiene` enforces this section: it reads the TSX and the plan JSON and fails a side
border, a pill, an emoji, or type under 24 px. A hit in the project's own source is a **FAIL**;
the same hit inside the skill's shared renderer is a **WARN**, because that is library debt and
not a defect in the film being delivered. Keep a deliberate exception by writing
`qc-allow-border-left`, `qc-allow-pill`, `qc-allow-small` or `qc-allow-emoji` in a comment on
that line or the two above it — a digit texture at 21 px, a note's credit line, a verbatim post
that really is emoji. Every marker is a sentence explaining why.

## Charts, and the arithmetic that clips them

- **A graphic fills its zone.** A chart authored against a small panel leaves two thirds of the
  frame empty once it runs at full width: bars 76 px tall, axis years 66, values 54, the
  caption that qualifies them at the foot of the zone.
- **A value label goes inside a wide bar and outside a narrow one.** A label placed at
  `left = barX + barWidth` runs off the frame the moment the bar is long — that is how
  `20,000,000` shipped as `20,00`. If the bar covers more than ~40% of the zone, right-align
  the value inside its end in the contrasting ink; otherwise set it outside the bar.
- **A container's height must equal its slot.** A component that draws into a 760 px slot but
  declares `height: 760` while sitting at `y: 40` loses its last 40 px to the clip, and takes
  the bottom line of the graphic with it. Anchor a bottom row with `bottom`, not `top`, and
  check the row against the slot, not against the component.
- **A label never shares a row with a chip.** The scene tag (`THEORY`, `SPECULATION`) belongs
  in the chapter kicker at the top of the frame, not floating beside the credit chip, where it
  either overlaps it or sits misaligned.

## Two hosts, and a new take

- **One switch, not a fork.** Word timings, caption pages, scene cuts, the identity lockup and
  the voiceover file are all talent state: `src/data/variant.ts` names the talent,
  `src/data/talent.ts` carries name / handle / avatar / voiceover, and `src/data/timing.ts`
  re-exports the active take's table so no component knows which one it is drawing. Copying the
  project per host guarantees the two drift apart.
- **A new take re-times the film; it is never stretched onto the old clock.** Re-derive the word
  timings from the file (`faster-whisper small.en`, `word_timestamps=True`), place each scene
  boundary on the first word of its VO line, and anchor every beat to a spoken word. Two reads
  of one script differ by seconds and by where the stress falls; the difference is visible in
  the first two bars of the waveform, so it must be visible in the cuts.
- **Loudness is measured per take, never hard-coded.** Two ElevenLabs takes of one script
  measured -18.6 and -25.2 LUFS: the fixed `volume=3.2dB` that is right for the first is 7 dB
  quiet for the second. Measure with `loudnorm=print_format=json`, apply the difference, and
  hold the peak with `alimiter=limit=0.84` (-1.5 dBTP).
- **Write ffmpeg numbers with an invariant culture.** On an es-CO Windows, PowerShell's
  `'{0:0.0}dB' -f 3.6` yields `3,6dB`, and ffmpeg rejects the whole filter chain. Format with
  `[System.Globalization.CultureInfo]::InvariantCulture`.
- **Build both cuts from one command.** `make.ps1 -Who andy|robbie|both` flips the switch,
  type-checks, renders, measures the render, encodes to the delivery spec and verifies the
  result; `-EncodeOnly` re-runs just the loudness pass. A design fix therefore reaches both
  films on the next run, which is the point.

## Assets that persist across jobs

| Library | Tool | Rule |
|---|---|---|
| Logos | `scripts/logos.py` | `resolve` or fall back to the text label; `verify` re-measures ink boxes |
| Sound effects | `scripts/earshot_sfx.py` (+ `scripts/sfx.py` to list/resolve) | generated offline with Earshot (user 2026-12-08); every file records its recipe and SHA-256, `earshot_sfx.py verify assets/sfx` re-creates it |
| Fonts | `assets/fonts/` | self-hosted `@font-face`; the CLI only resolves its own bundled names |

Both libraries keep a `manifest.json` next to the files. `resolve` exits non-zero when
something is missing, so a render cannot quietly ship a placeholder.

## Files

```
SKILL.md
scripts/
  organize.py       the project layout: new, check, finish, migrate (references/naming.md)
  paths.py          resolve a project file by role, in either layout
  formats.py        the shelf of six script structures
  plan.py           plan.json: the sections, the thesis, how this film differs
  assign.py         per-beat arrangement + treatment, allocated away from the last films
  history.py        the ledger of delivered films + the similarity score
  cache.py          content-addressed cache for tsc and the DOM audit
  beats.py          transcript -> every scene snapped to its anchor word
  captions.py       transcript -> word-timed karaoke captions composition
  align_script.py   spoken script vs ASR -> auditable text fixes, timings untouched
  align_vo.py       forced alignment of the VO -> real word onsets
  build_film.py     spec.json + beats + energy -> film.json + public/
  audio_analysis.py the voice's loudness curve and onsets (audio-envelope.json)
  audio_prep.py     one audio pass in the render's own format
  encode.py         measured CPU/GPU delivery encode, with output verification
  logos.py          the persistent logo library (manifest, ink measurement)
  sfx.py            the persistent SFX library (manifest, licences, levels)
  fx.py             the effects catalogue, as a lookup (not code that runs)
  measure_energy.py is the frame moving, and is there colour in it
  cutout.py         B&W portrait cut-out with white keyline (ISNet / U2Net, 2026-12-02 rule 4)
references/
  formats.md  naming.md  research.md  script.md  look.md  density.md
  effects.md  themes.md  composition.md  audio.md  hardware.md  qc.md
  engagement.md  performance.md  tools.md
library/
  history.json      one entry per delivered film (anti-repeat memory)
remotion/src/
  lib/treatments.ts chart-led / type-led / photo-led, as tokens
  lib/audio.ts      loudness and onsets -> camera, glow, music gain
  themes/looks.ts   the four skins
  components/KaraokeCaptions.tsx  the rollup-karaoke-captions look for portrait (2026-12-02 rule 1)
assets/
  fonts/            Barlow 800/900, Inter (OFL, self-hosted)
  brand/            the white Rollup bug
  sfx/              the sound library + manifest
  audio/            the music bed library
logos/              the logo library + manifest
```

## When to stop and ask

Only these are worth a question, and each has one obvious answer:

1. The VO is over 81 s, or the drive/folder you were told to write to is missing.
2. A number in the script has no source you can reach.
3. A claim needs an adjective you cannot support ("crash", "collapse", "record").
4. The outro file is not where it was said to be.
5. An API key or a license click is required (see Setup). Say exactly which key
   or license, and why this job needs it.
6. **Which cut is final.** A project with several cuts has no project-level spec until one
   folder is renamed `FINAL`. Never guess from a version number in a filename; ask, or read
   it off the delivered file. Everything downstream (`qc.py --project .`, `organize.py
   finish`) needs that one decision.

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
* **Captions are at least 72 px** (superseded: rule 1 of the 2026-12-02 house rules sets cap 87 px, Barlow Bold, one line, 8-word / 86% pages) (default 76, max 3 words per page, width measured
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
* **The closing scene follows the ending mode.** `ending: designed` loops (last voice frame
  == frame 0, SSIM >= 0.90) and appends the outro; `ending: none` ends on a forward-looking
  "what's next" card that differs from the hook (SSIM <= 0.60). One ending, never both;
  `qc.py frames` checks whichever the spec declares.
* **Closing step card** may use `"size": "big"` (108 px values, 32 px labels,
  226 px pitch) so it fills the safe zone, with no source line under it.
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
  inside the frame and the safe zone (y 250-1570; x 60-1020, captions 1330-1520),
  x 120-780 below), with padding. Gate: `qc.py edge` (also part of `overlap` and
  `all`). The hook chart is 600 px wide at x 150-750, centred in the lower safe
  band, with its end points 40 px inside the plot.

## Tools and sources

See **references/tools.md** for recommended sources and tools: logos, background
photos, word alignment, seekable charts, QC, render speed and related skills.
Each item there is marked VERIFIED, UNPROVEN or ALT. House rules above win on
conflicts.

## Ending is optional

Set `"ending"` in spec.json. It decides which of the two endings you owe, and each has its
own gate:

* `"designed"` (default): the last beat of the voice section **is** the frame-0 component
  (the loop), then the outro is appended unchanged. `qc.py frames` requires the last voice
  frame to match frame 0 (SSIM >= 0.90). A placeholder outro is a stop-and-ask case.
* `"none"`: there is no outro and no loop. The film stops 0.3-0.5 s after the last VO word
  (the master already ends at `vo_total`, about 0.35 s after `vo_end`) on a forward-looking
  closer that differs from the hook (SSIM <= 0.60). Skip the concat; make the final with
  `-c:v copy` and `afade=t=out:st=<vo_end>:d=<tail>` on the audio so there is no click.
  `qc.py static` checks the tail is 0.3-0.5 s (`ending none: tail`).

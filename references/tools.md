# Tools and sources

**Docs only.** Status tags:

* **VERIFIED**: proven in this pipeline.
* **UNPROVEN**: recommended but not yet tried here. Test before relying on it.
* **ALT**: an alternative to one of our verified rules. Our rule wins until it is re-tested.

Where a recommendation conflicts with a verified house rule, the house rule stands and the
recommendation is listed as ALT.

## 1. Logos (see logos/README.md)

Search order: PNG with alpha first, then SVG.

| Source | Use | Status / caveat |
|---|---|---|
| Official press / brand kits | first choice for any company mark | VERIFIED pattern (NVIDIA, Nasdaq from official hosts) |
| svglogos.dev | CC0 SVG marks | UNPROVEN |
| CoinGecko `/coins/{id}` `image` | crypto marks | UNPROVEN; `large` is only ~250 px. Use SVG for big marks |
| spothq/cryptocurrency-icons (GitHub) | crypto icons, CC0 | UNPROVEN; PNG max 128 px, so rasterize the SVG at 2x instead |
| Brandfetch | exchanges, media brands | UNPROVEN; check terms per asset |
| Simple Icons | monochrome marks only | UNPROVEN; never as a substitute for a colour brand mark |
| cryptologos.cc | handy lookup | not a rights grant; trace back to the official source |

Rules (unchanged): never recolour, redraw or fake an official mark. Prefer the reversed
(on-dark) file over a chip. Removing a background is a last resort, and only if the cut is
clean. Audit with `node scripts/logo_audit.mjs --write`.

## 2. Background photos (see backgrounds/README.md)

Our verified source is Wikimedia Commons (API with back-off for 429s).
These alternatives are all UNPROVEN here:

| Source | Licence | Notes |
|---|---|---|
| Pexels API | free commercial use, attribution not required | suggested default; credit the photographer anyway |
| Pixabay API | free commercial use | download to disk; hotlinking is not allowed |
| Unsplash API | Unsplash licence | requires attribution and a ping to `download_location` on every use |
| Openverse (`license_type=commercial`) | mixed CC | verify each file's licence; credit CC BY |

Publicity rights apply to identifiable people (e.g. Jensen Huang, Bill Ackman). Editorial
context only, never an implied endorsement. Record every download in
`backgrounds/manifest.json`.

## 3. Word alignment (captions and dialogue-timed emphasis)

Verified today: `transcript.json` word timings drive captions and the `say` anchors in
scenes.py.

* ElevenLabs `/with-timestamps` (UNPROVEN here) returns character-level timings with the TTS
  audio; group them into words. v3 may drift, so prefer `eleven_multilingual_v2`.
* GSAP SplitText (now free) on a paused timeline, for per-character or per-word reveals.
  UNPROVEN in HyperFrames 0.9.94.
* WhisperX on GPU, or stable-ts, as a fallback or QA aligner. MFA (Montreal Forced Aligner) is
  another option. All UNPROVEN here. If a Python tool is needed, install it in a uv venv inside
  the project.

## 4. Charts and counters must be seekable

HyperFrames seeks the paused timeline frame by frame, so anything driven by
`requestAnimationFrame` or by its own timers renders wrong.

* Use a GSAP number tween with `snap` for counters. Our reel counters are already GSAP and
  VERIFIED.
* Chart.js with `animation: false`, values driven by GSAP and `chart.update('none')` each
  frame. UNPROVEN.
* lightweight-charts for candles (Apache-2.0; keep the TradingView attribution). UNPROVEN.
* NumberFlow and Odometer are **not** seekable. Do not use them.

## 5. QC (see qc.md)

* `npx hyperframes check` first. UNPROVEN in 0.9.94; we use `hyperframes lint` and the build
  checks (VERIFIED).
* Playwright bounding boxes vs the safe zone. Our `scripts/overlap.mjs` (puppeteer-core,
  VERIFIED) already does this densely.
* axe-core colour contrast. UNPROVEN; this is a candidate future gate.
* Loudness: two-pass ffmpeg `loudnorm` to -14 LUFS / -1 dBTP, verified with `ebur128` or
  pyloudnorm. This is ALT/compatible: our gate is -16.5 to -13.5 LUFS with true peak
  <= -0.9 dBTP, so -14 / -1 is a valid target inside it.

### Conflicts kept in our favour

| Topic | Our rule (VERIFIED) | Their recommendation (ALT) |
|---|---|---|
| Caption size | >= 72 px, default 76 (user feedback: 54 too small) | 42-48 px |
| Safe zone | y 288-1248; x 120-888 above y 840, x 120-780 below | Shotcraft conservative margins: top 288 / bottom 672 / left 120 / right 300 (that is x 120-780 everywhere) |

The Shotcraft margins are the same as ours below y 840 and stricter above it. Use them when
a platform UI (e.g. TikTok's right rail) needs extra room.

## 6. Render speed (see performance.md)

VERIFIED: `npx --no-install hyperframes render --quality delivery -w 8 --browser-gpu`
logs "hardware gpu" capture, about 1m 50s to 2m for a 77 s film on a mid-range NVIDIA GPU.

Recommended, UNPROVEN here:

* `--workers auto`.
* `--gpu`: NVENC encode only. Encode is already about 0.5 s for us, so expect little gain.
* `--browser-gpu`: Chrome hardware GL. Always confirm the summary says hardware GPU, not
  SwiftShader.
* `--quality looks` (check the name exists in 0.9.94).
* `--experimental-fast-capture`: unproven on Windows. BeginFrame capture is not available on
  Windows.
* `--quality draft` for iterations. Stay at 30 fps.
* Shrink source images. The backgrounds are 2-4 MB at 2400-3840 px; about 1600 px on the long
  side would be plenty under the blur.
* Cut heavy blur, shadows and masks.
* `npx hyperframes doctor` to check the environment.

## 7. Related skills

Related HyperFrames and craft skills, when they are available on the machine:

| Skill | Use it for |
|---|---|
| hyperframes, hyperframes-cli, hyperframes-registry | composition API, CLI flags, registry blocks |
| media-use | media handling |
| remotion-captions | caption patterns (Remotion-based; borrow ideas, not code) |
| cinematic-ui-ux | motion and layout ideas |
| playwright-skill | browser automation for bbox QC |
| accesslint-scan | accessibility and contrast scans |
| logo-image-design | logo work. Note: we never create or fake brand logos |

Also: github.com/greensock/gsap-skills (GSAP usage patterns, SplitText, timelines). Not
installed locally.

## Forced alignment (in use since 2026-11-25)

`scripts/align_vo.py`: torchaudio wav2vec2 CTC forced alignment in a project-local uv
venv (`torch`, `torchaudio`, `soundfile`, `num2words`, CPU wheels, ~40 s install, ~10 s
for 77 s of audio). Proven in this pipeline. Alternatives not yet tried here: ElevenLabs Scribe v2
word timestamps, whisperX, stable-ts.

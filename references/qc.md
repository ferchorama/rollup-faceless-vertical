# QC — the workflow

The stages, cheapest first. Each is a command, not a judgement, and each catches a
class of defect the next one cannot. A defect caught in stage 1 costs a fifth of a
second; the same defect caught after the delivery render costs two minutes and a
re-render.

## Run it

```bash
python scripts/qc.py static   --project .                      # 0.2 s
npx remotion lint                                           # 3.5 s
python scripts/qc.py build    --project .                      # 18 s
python scripts/qc.py overlap  --project .                      # 5-10 s
python scripts/qc.py frames   --project . --video out/draft.mp4
python scripts/qc.py delivery --project . --video out/master.mp4
python scripts/qc.py all      --project . --video out/master.mp4 --report qc/qc.json
```

Exit code is 0 only when every gate passes. `qc/qc.json` is the artefact that ships
with the film: every gate, its severity, its measured detail, and the contract it was
held to.

Severity:

| | Meaning |
|---|---|
| **FAIL** | ships a broken or dishonest film; must be fixed |
| **WARN** | a judgement call; record the decision in the report |
| **INFO** | a measurement worth keeping |

## Stage 0 — static (0.2 s, no browser)

Reads only project files. Catches every arithmetic and consistency error in the
pipeline before anything is rendered.

| Gate | Fails when |
|---|---|
| voiceover 61-81 s | the VO is outside the window |
| total under 90 s | the film with the outro exceeds the platform window |
| VO slot matches the file | `data-duration` disagrees with the audio by >0.15 s |
| beats tile the voice | a gap or an overlap between consecutive beats |
| first beat starts at 0 | frame 0 is empty |
| spec beats resolved | a scene in the spec has no timing |
| loop frame is last | the last scene is not the loop |
| no page ends on a comma | a caption page ends mid-sentence (WARN: a two-word page cannot avoid it) |
| pages ≤5 words | a caption page is too dense to read |
| no flash frames | a page shows for under 0.4 s |
| caption words == transcript | the captions lost or invented a word |
| counter text == display | a count-up cannot land on the number it promises |
| charts carry a source | a chart beat has no source line |
| sfx density 8-20 | WARN only; transition whooshes are expected since 2026-11-25 |
| timing: caption drift <= 80 ms | karaoke word vs align.json onset (max/mean reported, target 50 ms) |
| timing: pages on word boundaries | a page opens late or > 100 ms early, or closes before its last word |
| timing: sfx per-file budget | impact.wav > 1 or any other file > 2 |
| timing: sfx under VO | an SFX within 6 dB of the VO mean level |
| overlap: align | label not centred on its data-align-to mark (3 px), group without a shared edge (4 px), baseline group off (3 px) |
| static/frames: closing differs from hook | same type/bg/text, or mid-frame SSIM > 0.60 |
| no key used >2x | one effect repeats, so the viewer hears the pattern |
| theme known | the spec names a theme that does not exist |
| no photographic subjects | a face or photo crept into a faceless film |
| hygiene: no side border | a thick `border-left` on a row, a card or a chip |
| hygiene: no pill | a capsule radius on a tag or a button |
| hygiene: no emoji | an emoji in the source or in the plan JSON instead of a drawn icon |
| hygiene: type floor | type under 24 px at 1080 (24-29 is a WARN) |

The hygiene rows read the TSX and the plan JSON, so they catch what the frame checks
cannot: a rule can be obeyed by every screenshot and broken by the next scene. A hit in the
project's own source is a FAIL; the same hit inside the skill's shared renderer is a WARN,
because that is library debt rather than a defect in the film being delivered. An exception
is declared in a comment on the line (or the two above it): `qc-allow-border-left`,
`qc-allow-pill`, `qc-allow-small`, `qc-allow-emoji`.

The counter gate is the one that has already caught real errors: a spec that asked
the count to reach `25` while the beat promised `-25%`, and a second where the
rendered string was `1,472` against a display of `+1,472 PTS`. Both would have
shipped a number that contradicted its own caption.

## Stage 1 — lint (3.5 s, no browser)

```bash
npx remotion lint
```

Structural errors only: a missing timeline registration, a clip that can never
appear, a media element with no id. It is the fastest way to know the file is sane.

## Stage 2 — build (18 s, the full check)

```bash
python scripts/qc.py build --project .
```

Runs `check --json` and reads six sections. Findings are collapsed per code, because
the audit reports a repeated problem once per scene:

| Section | A FAIL means |
|---|---|
| lint | the composition contract is broken |
| runtime | the page threw, or a target does not exist |
| layout | text outside the safe rect, or two blocks overlapping |
| contrast | a text/background pair under WCAG |
| craft | type below the phone floor, a line held too briefly, a dead stretch |
| audio | no sound, or a sound not where the picture is |

House rules layered on top:

- A `[data-box]` element that never reports a rect is **FAIL**, not a warning: the audit
  measured nothing for that scene, so a clean result means nothing.
- `line_unread`, `text_below_floor`, `dead_stretch` are WARN, and each needs a
  decision recorded in the report.

## What stage 1 checks about the *shape* of the film

Beyond timings and captions, `qc.py static` checks that this film is not a rerun of the last
one. These are the gates that did not exist before, and each one exists because a delivered
film failed the thing it measures:

| Gate | FAILs when |
|---|---|
| `plan complete and followed` | `plan.json` is missing or incomplete, or the scene roles do not match its order |
| `first scene is the hook` | the film does not open on a `hook` scene |
| `the hook holds >= 3.0 s` | the first beat is shorter than three seconds |
| `the hook keeps its visual (not photo-led)` | a hook uses `photo-led`, which withholds the chart |
| `frame 0 carries all three hooks` | the audit found `hook-band` or `hook-plot` absent or under 0.95 opacity at frame 0 |
| `plan says how it differs` | `different_from_last` is shorter than a sentence |
| `format known` / `format budgets fit 195-215 words` | the format is not on the shelf, or does not total 190-215 words |
| `shot grammar varied (>=2 treatments)` | a film of 4+ beats uses one treatment throughout |
| `no 3 beats share type + arrangement` | three consecutive beats are drawn identically |
| `<type> beats use >=2 arrangements` | a type that appears 3+ times uses one arrangement |
| `differs from recent films (similarity < 0.72)` | the fingerprint of this film is too close to one of the last five (`library/history.json`) |
| `audio envelope covers the voice` / `is dynamic` | the envelope is missing, shorter than the VO, or flat |
| `music bed sits under the voice` | `music_gain` > 0.20, or no ducking configured |
| `loop closes on frame 0` / `closing scene differs` | the ending does not match the mode `spec.ending` declares |

Every one prints the number it measured, so a FAIL names its own fix.

## Stage 2b — overlap (5-10 s, the gate that sees collisions)

```bash
python scripts/qc.py overlap --project .        # wraps: node scripts/dom_audit.mjs --project . --step 0.1
```

Mounts every beat plus the captions in headless Chrome (Remotion's own browser), seeks the
composition every 0.1 s and at every scene boundary, and measures real glyph boxes from the
`[data-box]` attributes. It flags, as FAIL:

| Kind | Meaning |
|---|---|
| text-text | two text runs touching (headline into a gauge label, credit into source) |
| text-image | a number or label under a logo |
| image-image | two marks touching |
| glyph-decor | the terminal `>` prompt or caret over a letter (both are `data-layout-ignore`, so `check` never sees them) |
| caption | a live caption word touching beat text, a logo or a solid shape |
| brand | beat content under the brand bug |
| safe | beat text outside the platform-safe intersection for 3+ samples |

A touch that lasts under two frames while something slides in is WARN (record it, do
not re-render for it). Why it exists: on 2026-11-25 the 9-sample `check` passed all
three cuts while frames showed the NVIDIA chip over `$141.61`, the `+6.5% MON` chip on
the hook's second line, the terminal caret over the first letter of every headline,
a two-line source line in the caption band and the quote credit on the source line.
`overlap` found all of them in under 10 s per cut. Run it before any render.

## Stage 3 — frames (the only stage that sees the picture)

```bash
python scripts/qc.py frames --project . --video out/draft.mp4
```

Decodes a still at frame 0, at the middle of every beat, and just before the loop
frame, into `qc/frames/`, then:

- **blank detection**: a still where under 1.2% of pixels are above brightness 40 is
  a blank scene, the defect the mount rules exist to prevent. This is how a scene
  that "renders" but shows nothing is caught.
- **loop seam**: a still is taken inside the loop beat, so frame 0 and the ending can
  be compared side by side.

A contact sheet is not enough for a caption. If a word matters, take the frame at
that word's timestamp and read it.

## Stage 4 — delivery (the encoded file)

| Gate | Value | How |
|---|---|---|
| resolution | 1080×1920 | ffprobe |
| frame rate | 30/1 | ffprobe |
| video | h264, yuv420p | ffprobe |
| audio | aac, 48 kHz, stereo | ffprobe |
| duration | over 60 s, under 90 s | ffprobe |
| loudness | −16.5 to −13.5 LUFS | `ebur128` |
| true peak | ≤ −0.9 dBTP | `ebur128` |
| **motion** | mean frame difference **≥ 1.4** | 10 fps sample |
| **colour** | **≥ 2%** chromatic pixels | 10 fps sample |

The last two exist because "it is not engaging" is a measurable claim. The first
austere cut of this film scored **motion 0.15, colour 1.5%** with 76 of 77 seconds
effectively still. The shipped cuts score **1.5-1.8** and **2.6-7.1%**.

## Stage 5 — the parts a machine cannot check

These go in the report as sentences, with the evidence attached.

- [ ] Every on-screen number is on the fact list, with its source and date.
- [ ] The adjective matches the data: selloff not crash; "record" only with the record
      it beat.
- [ ] No causal arrow or "because" between an event and a price.
- [ ] The triple hook agrees with itself: box, first line and visual promise the same
      thing.
- [ ] The last VO line closes the hook's loop.
- [ ] No outlet logos, handles, hashtags or em dashes on screen.
- [ ] No food photo behind any beat unless the user asked for one.
- [ ] Every segment's background shows what that segment says (`bg_topic`/`bg_why` set, listed in SOURCES.md).
- [ ] Logos are from the library or their text label; nothing stretched, no shapes or brand colours changed (one dark ink to white is the allowed reversed colourway).
- [ ] Each logo sits in its anchored slot next to the data it names (`qc.py logos`), in a still, not only in the code.
- [ ] The outro is the current file, unchanged, letterboxed, with no overlay.
- [ ] The sound was **measured, not heard** — say so.

## The report

`qc/qc.json` is the machine record. The human record is this, in the reply:

```
FILE      2026-11-25_market-crash_A_broadcast.mp4
SPEC      1080x1920, 30 fps, h264 + aac, yuv420p, faststart
RUNTIME   VO 77.04 s | master 77.40 s | total 84.44 s with outro
LOUDNESS  -15.3 LUFS, -1.1 dBTP, 0 clipped samples
ENERGY    motion 1.49, colour 2.6%
QC        0 FAIL, 4 WARN (all recorded below), 29 gates
FRAMES    17 stills decoded; no blank frames; loop sampled
SOURCES   14 claims, all on the fact list
WARN      counter display unchecked (4 items with no display string)
WARN      caption page ['Into','2027,'] ends on a comma; two-word page
WARN      craft: line_unread on the Ackman quote (5.1 s beat, needs 6.2 s)
WARN      craft: text_below_floor on two source lines
UNVERIFIED  the mix was measured, not heard
```

Anything you did not check, say you did not check. "Measured, not heard" has saved
more than one delivery.

## Fixing the common failures

| Gate | Usual cause | Fix |
|---|---|---|
| `layout: outside_safe_zone` | text at exactly `x 120` trips a float compare | put content at `126` |
| `layout: content_overlap` | a headline grew into the chart | size the headline by length, not one fixed px |
| `contrast: contrast_aa_failure` | red on an amber slab | brighten the foreground, do not dim the rule |
| `runtime: console_warning` | `:nth-of-type` on a class, or a target a scene lacks | address by id, and guard on the element existing |
| `counter text == display` | prefix/suffix/decimals disagree with the promise | set them so the animated string equals the display |
| `frames: blank` | a scene mounted with no content | check the host id matches the scene's timeline key |
| `delivery: motion` | entry-only animation leaves a static tail | add decoration that travels for the whole beat |

## Stage 1b: emphasis

`python <skill>/scripts/qc.py emphasis --project .` (also runs in `static` and `all`).

| Gate | FAIL when |
|---|---|
| every highlight anchored to a word | emphasis.json lists an item whose `say` word is not in its beat |
| highlights on word timings | a `// say:wN` tween time is more than 1 frame off word N's start/end |
| highlights in spoken order | in time order, the anchoring word ids go backwards inside a scene |
| no untimed dims/pulses | a `tl.to` to opacity 0.x, a scale yoyo pulse, or a `fromTo` starting at opacity 0.x has no `// say:` or `// decor` tag |
| caption size >= 72px | capcfg size under the floor (default 76) |
| brand bug width >= 270px | spec brand width under the floor (default 280) |

Why: the user reported dims "in no specific order": items dimmed on typed seconds, and
headlines sat at 25% opacity for half of every beat.

| background photo on every beat | a scene has no `bg`, or the file is missing |
| background tagged with its spoken topic | WARN: a scene lacks `bg_topic` or `bg_why` |
| no food photos as backgrounds | a beat's background file name or library tags name food (turkey, pie, dinner, table, pumpkin, ...) and the spec does not set `"food_bg_ok": true` |
| background matches the beat's spoken topic | none of a scene's `bg_topic` words is spoken inside its beat (transcript words between the beat's start and end) |

The word match only proves the tag is honest; still look at each still against its VO line and
replace any photo that does not show what is being said.

dom_audit.mjs reads the brand box from spec.json (it used a hard-coded 170 px box before).

Further QC tooling (`qc.py build`, Playwright bboxes, axe-core contrast, two-pass
loudnorm) and the Shotcraft safe-zone ALT: see tools.md section 5.

| ending none: tail 0.3-0.5s | `ending: "none"` and the tail after the last word (vo_total - vo_end) is outside 0.25-0.6 s |

## Stage 2c: edge

`python <skill>/scripts/qc.py edge --project .` (it runs dom_audit.mjs; the result is also
reported by `overlap` and `all`). Feedback that prompted it: the hook chart was "cutting off
to the left".

| Kind | FAIL when (lasting 2+ frames) |
|---|---|
| edge-frame | any visible content box (glyphs, img/.logo, filled divs, SVG circle/path/line/rect/polyline/polygon) leaves the 1080x1920 frame |
| edge-safe | a non-text content box (logos, chips, chart points/lines/markers) leaves the safe zone: y 288-1248, x 120-888 above y 840, x 120-780 below. Text is covered by the "safe" kind |

Slide-in entrances that cross for a frame or two are WARN. Decoration marked
`data-layout-ignore` (backgrounds, poster bars, ghost numerals) is exempt.

| emphasis none/highlight: no dims | a partial-opacity `tl.to` in a scene when dimming is off |
| overlap: chart markers are circles | a visible SVG circle whose bbox width != height (> 1 px) |

| overlap: timeline dot on rail | a step dot's centre x more than 1 px from the rail's (data-align-tol) |

| emphasis: highlight uses no outlines/borders | a say/release highlight tween with boxShadow, outline or border |

## Clearing the build WARNs before the final render

The build stage passes with WARNs, but these three are real defects and are cleared
before rendering:

| WARN | Cause | Fix |
|---|---|---|
| `outside_safe_zone` (Shorts top edge) | beat text at `top 292` measures 286 | beat text at `top 300` |
| `outside_safe_zone` (bottom edge) | a 2-line or tall disclaimer below 1248 | one 28 px condensed line at `top 1216`, 30 px line |
| `text_below_floor` | axis notes, hook date labels, disclaimer under 28 px | 28 px everywhere a viewer reads |
| `line_unread` | a quote, credit, source or closing line shown too briefly | hold for 0.75 x (0.5 s + 0.3 s a word); move the next beat's anchor later, or shorten the text |

`qc.py` runs Remotion through the bundled node and the package entry, not the
Windows `.cmd` shim: the shim looks `node` up on the child's PATH and fails with
`'"node"' is not recognized` under a trimmed environment.

With `ending: none`, the VO gate is 61-89 s (`VO_MAX_NO_OUTRO`).

## Stage 2d: logos (anchoring)

```
python scripts/qc.py logos --project .      # node scripts/dom_audit.mjs --project .
```

Mounts every beat, seeks it to its settled end and measures every `.logo`. It writes
`qc/logos.json` and fails on:

| Check | FAIL when |
|---|---|
| every logo anchored to its data | no `data-anchor`, or the anchor element is missing (a label fallback for a missing file shows up here) |
| logos on their slot | the box is more than 4 px from the slot its rule defines |
| logos of a beat aligned | two or more logos in one beat share no edge, centre or baseline within 4 px |
| logo size per role | sqrt(width x height) of the image is more than 10% off the role's median across the film |
| logos visible when the beat settles | opacity under 0.5 at the end of the beat |
| hero logos lead or head their card | a `hero` logo sits in a `row-end` slot (tacked onto a text line) |
| logo size floor per role | optical size under the role floor: hero 150, secondary 100 (`--min`) |

The slot is pure CSS inside the host element, so the harness and the renderer agree.
Look at a still as well: a logo can be on its slot and still crowd a long label, which
`overlap` reports.

When checking stills copied off a machine, give every copy a new file name: a reused
name can return the previous file.

# The paper look: a printed broadsheet (white version)

Paper is a **separate concept** from the dark look, not a recolour of it. Its parameters are the
ones found in **`H:\THEROLLUPFILES\vertical\2026-11-27`**: the Fed Hike "A skill" cut. Use those
parameters and nothing else. The dark look's house rules (SKILL.md, the sections dated 2026-12-02
and 2026-12-03) do not apply to a paper film.

## Source of truth

| What | Where |
|---|---|
| The target render | `vertical/2026-11-27/2026-11-27 - Fed Hike - A skill v6.mp4` (72.9 s) |
| Earlier renders (v2-v5) | same folder; they still wash a full-frame photo over the page, fixed in v6 |
| The project that made v6 | `vertical/work/2026-11-27-fed-hike-a2/`, composition `FedHikeA2` |
| Design record | that project's `REPORT.md` (sections 2-4) |
| Corrections applied in v6 | `vertical/2026-11-27/QC - A skill v5.md` |
| A full paper film built from this page | `vertical/2026-12-03/the-lock-paper` (The Lock, Andy + Robbie, five acts; white v1, v2, v3) |
| Kit copied into this skill | `remotion/themes/paper/` (see below) |

The 2026-11-27 `REMOTION_PROMPT.md` describes a dark design (`#0B0B0F`, yellow `#FFED00`). That
describes the B cut, **not** the white version. Don't take parameters from it.

The kit in `remotion/themes/paper/` (updated 2026-12-03 from `the-lock-paper`):

| File | What it is |
|---|---|
| `lib/theme.ts` | tokens, zones, type scale; `accentInk` = `#F7931A` (the orange used for type) |
| `lib/anim.ts`, `lib/fonts.ts` | frame-driven easing, count, pop, draw; Barlow, Barlow Condensed (Playfair loaded, unused) |
| `components/Sheet.tsx` | `Sheet` (paper + framed plate + grain), `PlainSheet`, `Panel` |
| `components/Chrome.tsx` | `Masthead`, `ActHead`, `BottomDateline`, `EndCard`. Detached from the Fed data: `AS_OF` comes from `data/timing`, and `EndCard` takes a `recap` prop. The orange top rule, act numeral and foot label are in the file. |
| `components/Bits.tsx` | `Rule`, `VRule`, `Label`, `Num`, `Stamp`, `PullQuote`, `Bar`, `Scale` |
| `components/Byline.tsx` | the host byline (see below) |
| `components/Page.tsx` | page helpers: `Mv` (a movement, cut not faded), `In` (slide-in), `ink` (light ink -> full), `Head`/`Body`/`Small`, `Pfp` (X profile picture, B&W, orange ring), `Mark` (logo at credit size), `StopPress` (a quoted X post: orange border, slides in from the right, view counter ticks) |
| `components/Motion.tsx` | `Ico` (Lucide icon that lands and keeps moving), `DrawPath`, `Ring`, `Travel`, `along`, `views` |
| `components/CaptionsFromWords.tsx` | paper captions built from the forced-aligned word list (`CAPS`); use this one |
| `components/Captions.tsx` | the Fed original (reads `data/captions` from `@remotion/captions`); reference only |
| `components/QuotePortrait.tsx`, `components/Plot.tsx` | Fed originals: silhouette sticker quote, chart plot |
| `public/paper-grain.png` | the grain plate |
| `example-the-lock/` | the full film: `src/acts/Acts.tsx` (five acts, v3), `Main.tsx` (acts, end card, masthead, byline, captions, VO, whooshes), `data/{timing,variant,talent}.ts`, `scripts/make.sh` (both talents), `scripts/stills.mjs`, `README.md` |

Dependencies: Remotion 4.0.547, `@remotion/google-fonts`, `lucide-react` (1.86).
`vertical/work/_deps/node_modules` has all three. Link a new project's `node_modules` to it with
`New-Item -ItemType Junction`; `mklink` from Git Bash fails on the path quoting.

## Tokens (`lib/theme.ts`)

| Token | Value |
|---|---|
| paper | `#F4F1EA` |
| paperDim | `#E8E3D7` |
| ink | `#14100E` |
| ink90 / 70 / 55 / 35 | `rgba(20,16,14, .90 / .70 / .55 / .35)` |
| rule / ruleStrong | `rgba(20,16,14,0.18)` / `0.34` |
| accent | `#F7931A` |
| red (verdicts) | `#B3271E` |
| green (verdicts) | `#1E7A4B` |
| white | `#FFFFFF`, reversed type only |

The only dark block on any frame is the masthead chip. There are no glows, gradients other than the
paper washes, 3-D or neon.

**Accent dose (user, 2026-12-03).** The user liked a version with more orange and asked for it
to be exactly the `#F7931A` of the big numerals, not a darker text orange. Use `#F7931A` for all
orange type and graphics.
Where it went in `vertical/2026-12-03/the-lock-paper` (white v2):
- act numeral and dash, the top rule;
- block labels, the second headline line of each page, the foot act label;
- the byline handle;
- stamps that are not verdicts;
- stop-press borders and profile-picture rings, ledger rules, the playhead, end-card figures.

Verdict red stays red, and the caption pill stays ink.

## Type (`T`, px)

| Role | Size | Face |
|---|---|---|
| kicker | 25 | Barlow 500, caps, letterspaced 0.20em (`smallCaps`) |
| dateline | 24 | Barlow 500, small caps |
| headline | 118 (106-126 fitted by `fitHead`) | Barlow Condensed 800, caps, line-height 0.9, -0.025em |
| deck | 34 | Barlow 500 |
| label | 23 | Barlow 500, small caps |
| body | 32 | Barlow 500 |
| quote | 56 (pull-quotes 42-62) | Barlow 500, **sentence case** |
| attribution | 25 | Barlow 500, small caps |
| caption | 76 | Barlow Condensed 800, caps |
| numerals | 46-250 | Barlow Condensed 800, `tabular-nums` |

There are two families and no italic. Plate captions are 15 px, letterspaced 0.22em.

## Grid and zones (`ZONE`)

Margins are 60 px, with 12 columns of 80 px (live box x 60-1020) and the column rule at x 552.

```
y   40       masthead chip: rollup_white.png 280 px on an ink chip, 16 px pad, right edge x 1020
y  246       rule (2.5 px)
y  262       kicker row: act numeral + section ("III — THE COUNTER") | right: the act's dateline
y  306-508   headline, 1-2 lines
y  528       rule (1 px)
y  548-1290  the data block
y 1266       foot dateline: "ACT n · TITLE" left, "AS OF FRI, NOVEMBER 27, 2026" right
y 1302       rule (1 px)
y 1320-1520  captions (lift to top 872 on a portrait beat, so they clear the sticker's head)
y 1500       photo plate (acts that carry one): x 60, 960 x 268, hairline above, caption line below
```

There is **no disclaimer** on the page in v6: the band is defined in `ZONE` but not mounted. The
`EndCard` sets `@therollupco` as a colophon with the three numbers the page turned on.

**The host's byline is on every frame** (user, 2026-12-03; v6 had none, and that was a miss). It sits
top-left opposite the masthead chip, in the same y 40-148 row, set like a columnist's credit:
- a 100 px B&W portrait circle with a 2.5 px ink keyline;
- the name in Barlow Condensed 800 48 px caps, then the handle in Barlow 500 28 px at ink62;
- `CO-FOUNDER, THE ROLLUP` in 22 px small caps below.

Component: `components/Byline.tsx` (reads `HOST` from `data/talent.ts`, which `variant.ts` switches between
Andy @andyyy and Robbie @robbieklages).

## Structure: five acts

The VO's paragraphs are grouped into five printed acts, each one page with several movements, cut
on the measured onset of its first paragraph:

| Act | Plate |
|---|---|
| I · THE CLAIM | Eccles Building, "THE FED, CONSTITUTION AVENUE" |
| II · THE EVIDENCE | none (paper only) |
| III · THE COUNTER | FOMC meeting, "THE FOMC AT THE ECCLES BUILDING" (none during the portrait beat) |
| IV · THE TEST | none |
| V · THE VERDICT | container port, "THE PORT OF NEW YORK" |

After the five acts comes an end card (about 2.5 s).

## The sheet (`Sheet.tsx`)

The layers, bottom to top:
1. Paper `#F4F1EA`.
2. The plate: a grayscale photo, `contrast(1.04) brightness(0.98)`, confined to the framed window,
   with a 1 px rule at 0.42 above it and a caption line below. It creeps 1.00 -> 1.06 linearly across
   the act and fades in over frames 6-26.
3. `paper-grain.png` in multiply at 0.42.
4. An ink edge vignette (0 -> 0.06).

`plate={false}` gives paper only. Photos come from the skill's `backgrounds/` library, from Commons
with provenance.

## Captions (`CaptionsFromWords.tsx`; Fed original `Captions.tsx`)

- 2-4 words a page, centred in the band, `@remotion/captions` paging.
- Barlow Condensed 800 caps, 76 px, line-height 1.1, -0.5px tracking.
- Inactive words: ink with a 6 px paper stroke (`paint-order: stroke fill`), so they sit in the stock.
- Active word: white on an ink pill (padding 1/8/3 px, radius 2), lifted 4 px.

## The four picture rules (QC v5, applied in v6)

1. **The ground stays white.** A photo is confined to its plate; never full-bleed, never washed
   over the page.
2. **Nothing sits on a picture.** Type has its own ground; captions lift to 872 above a portrait.
3. **One appearance per picture.** A person or mark appears once. The person's card carries the
   approved portrait; a mark is at most a small credit beside the attribution.
4. **No straight-cut silhouettes.** A portrait is a B&W silhouette sticker (`QuotePortrait`) whose
   lower edge runs out of its frame, never a cropped rectangle with a keyline.

## Graphic vocabulary (REPORT.md section 2.5)

| Object | What it is |
|---|---|
| rule | a hairline that draws left to right (`Rule`, `VRule`) |
| measured scale | one `Scale` shared by every bar on the page |
| engraved dial | 180° hairline arc, ticks, current band shaded, accent segment, ink needle |
| playhead | a printed rule that sweeps a chart and parks on the last value |
| marginal note | value + date in the right margin on a hairline elbow (max two open) |
| tape | key values as one line of dated figures under an axis |
| tally | a count as hairline ticks |
| table | column heads, shared scale, a bar per row, a stamp per outcome; rows ink in |
| stamp | letterpress rectangle, 3 px border, -5°, pressed in 6 frames, 94% opacity |
| pull-quote | hanging accent quote mark, sentence-case quote, 30 px accent rule, small-caps attribution |
| ledger | two-row NOW / THEN comparison, right-aligned figures |
| calendar | outlined day cells; the decision day filled accent, a reference day outlined |
| stop-press block | a quoted post set as a bordered block |

## Motion

- Blocks slide 8-14 px on the grid and stop.
- Rules draw; numerals tick in quantised steps.
- Bars wipe open in 14 frames; stamps press in 6.
- The playhead uses `Easing.out(cubic)`.
- No cross-fades and no camera moves other than the plate's creep.
- Only two spring entrances (needle, stamps).
- Every value is a function of `useCurrentFrame()`.

## A busier option: icons, diagrams and motion (white v3, 2026-12-03)

When the user asks for "more graphics, diagrams, motion, icons", the paper look takes them without becoming the dark look.
Reference: `vertical/2026-12-03/the-lock-paper` (white v3), kit file `components/Motion.tsx`:
- `Ico`: a Lucide icon in ink or `#F7931A`, stroke 2. It lands with a damped pop, then keeps moving: sway, float or spin.
- `DrawPath`: a path that draws itself, solid or dashed, with an optional arrowhead.
- `Ring`: a circle that draws itself.
- `Travel`: a spark or icon moving along a path.
- `views`: a view count that ticks up.

Patterns that worked:
- **Process diagrams:** numbered nodes in drawn rings, joined by arrows, with a spark that runs them on the spoken words
  (KEY -> SIGNATURE -> LOCK, with the lock icon swapping to open).
- **Shapes, not data:** an arrow sketching a fall (never fake values), the long way vs a shortcut.
- **Flows:** icons streaming into a container (files into an archive).
- **Charts that move:** a cursor running a timeline, a live tally of the voices quoted.
- **Hits:** a lightning strike with a crack and a shake.
- **Idle motion on every page:** something always moves (a pickaxe swinging, an hourglass flipping, a scan line over redaction bars).

Keep the paper rules: no glow, no glass, nothing on a picture, motion is a function of the frame.

## The white versions so far, and the current default

| Version | Files (`vertical/2026-12-03/`) | What changed | User |
|---|---|---|---|
| v1 | `The Lock v2 WHITE - ANDY/ROBBIE.mp4` | the 2026-11-27 parameters applied to a new story, plus the host byline | "They look great" (after the byline was added) |
| v2 | `The Lock v2 WHITE v2 - …` | more orange in type and graphics, all of it `#F7931A` | asked for it; a deeper `#C25E0A` for type was rejected |
| v3 | `The Lock v2 WHITE v3 - …` | v2 plus Lucide icons, diagrams and continuous motion (section above) | asked for it ("more movement") |

**Default for a new white film:** start from **v3**: the paper page, `#F7931A` used generously, the
host byline, and icons, diagrams and motion on every page. Drop to v1 or v2 restraint only if asked.

## Building a white film: the workflow that worked

1. **Make a new project folder next to the dark one** (e.g. `<story>-paper/`). Copy the kit
   `lib/` and `components/` into it, plus `example-the-lock/` as the skeleton. Link `node_modules`
   to `vertical/work/_deps/node_modules`.
2. **Reuse the voice clock.** Copy the take's `timing.<who>.ts` (word times, scene anchors, `CAPS`) from
   the dark build, or generate it with the same `scripts/timing.py`. `data/timing.ts` groups the scenes into
   five acts (`ACT`), exposes `at(act, t)` (a spoken time as a frame within the act), and sets
   `TOTAL = VO end + 0.35 s + a 75-frame end card`.
3. **One page per act, movements inside it.** Each movement is an `<Mv a b>` that cuts on a spoken word.
   Every element lands on its word (`at(A, W.word)`). Rows that are "coming" sit in light ink and ink in
   when the voice reaches them.
4. **Assets on paper.**
   - Logos: original-colour square marks. Single-ink white SVGs are recoloured to black
     (`fill="#000000"`). Use the transparent Microsoft file, not the one with a white box.
   - Photos: B&W only, one framed plate per act.
   - X posts: the real profile picture, in grayscale.
5. **Review with stills** (`node scripts/stills.mjs t1,t2,…`, half scale, contact sheet) before every render. Then
   `bash scripts/make.sh both`: it flips `variant.ts`, renders on the GPU, encodes with NVENC, runs two-pass
   loudnorm to -14 LUFS, verifies, and resets the switch to `andy`.
6. **Never overwrite an earlier white version.** Each new one gets a new name (`WHITE v2`, `WHITE v3`,
   …), and the previous source is snapshotted to `out/src-white-vN/`. Also never touch the dark
   (regular) cuts or their project.

## Lessons from the white builds (2026-12-03)

- **A motion beat must finish before its page cuts.** The lock-opening spark first ran after
  "key" and landed after the cut on Andy's take. Start the run on an earlier word ("signature") and
  check the landing against the next movement's start on both takes.
- **Watch the right margin on big numerals.** A 230 px `−11%` in the right column ran to the frame edge;
  150-196 px fits a 428 px column.
- **Stamps collide with source lines.** Place a stamp, then move any small-caps source line clear of it
  (the UNLOCKED stamp sat on the CRYPTO.NEWS line).
- **Signatory rows at 76 px ran into the line under them.** Eight rows at 70 px fit y 612-1172.
- **Shapes, not invented data.** An arrow sketching "slid" is fine. Axis values or prices that
  weren't in the sources are not.
- **Counts must be true to the film.** The camp tally counts the voices quoted in this story
  (Drake on the alarm side, from act III), not a poll.

## Sound

- Whooshes only (`whoosh-clean.wav` and kin from the skill's SFX library), 13 events, gain 0.45-0.5,
  on act cuts and movement changes.
- No music, no impacts, no risers.

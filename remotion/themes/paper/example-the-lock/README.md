# The Lock v2 — WHITE (paper) version, Andy + Robbie

The paper look of the rollup-faceless-vertical skill (`references/theme-paper.md`). It is built only to the
parameters of `vertical/2026-11-27` (Fed Hike "A skill" v6) and is a separate design from the dark cuts
(`../the-lock-project`, which is untouched).

Deliverables: `../The Lock v2 WHITE - ANDY.mp4`, `../The Lock v2 WHITE - ROBBIE.mp4`.

## Build
```bash
bash scripts/make.sh andy|robbie|both     # flip src/data/variant.ts, tsc, GPU render, NVENC + two-pass -14 LUFS, verify
bash scripts/make.sh andy --stills 6.8,20.8,44.8   # review stills -> out/stills
```
`node_modules` is a junction to `vertical/work/_deps/node_modules` (Remotion 4.0.547 + google-fonts), as in the Fed project.

## What it is
| Act | Covers (VO) | Page |
|---|---|---|
| I · THE WARNING | "Eight tech giants… Is it broken?" | signatory list (8 marks), Bitcoin −11% with a CNBC ledger, IS IT BROKEN? stamp; plate: data centre |
| II · THE LOCK | plain English; US agencies | 1-2-3 explainer (lock, signature, key); two-column statement, BOTH TRUE stamp, redaction bars |
| III · THE THEORY | reactions; quantum vs AI; mining | X posts as stop-press blocks (real profile pictures); threat table with stamps; Drake pull-quote; signatures vs SHA-256 ledger; plate: IBM Quantum System One |
| IV · THE CAMPS | the four voices | WHO / SAID / CAMP table, rows ink in as each is named |
| V · THE CLOCK | harvest now; 2030; the question | TODAY -> LATER playhead; 2030 deadline on a 2026-2035 scale; ALARM / OTHER SIDE columns; plate: NSA HQ |
| End card | | `@therollupco` colophon with 8 · −11% · 2030 |

Timing: the same aligned word lists as the dark cuts (`src/data/timing.{andy,robbie}.ts`), so every act and movement
cuts on a spoken word for each voice. Captions: the paper style (ink, paper stroke, active word white on an ink pill).
Sound: whooshes only, on page and movement cuts. No disclaimer, no music. The host byline (avatar, name, handle) sits top-left opposite the masthead on every frame.

Code: `src/lib` and `src/components/{Sheet,Bits,Chrome}.tsx` are the skill's paper kit (Chrome detached from the Fed data);
`src/components/{Page,Captions}.tsx` and `src/acts/Acts.tsx` are this film's.
Assets: logos, avatars and backgrounds copied from `../the-lock-project/public` (sources in its `assets-manifest.json`);
Anthropic and Apple marks set to black for the paper; Microsoft uses the transparent file.

## White v2 (more orange)
Delivered as `../The Lock v2 WHITE v2 - ANDY.mp4` / `- ROBBIE.mp4`; the first white cuts stay as `The Lock v2 WHITE - *.mp4`
(their source is snapshotted in `out/src-white-v1/`).
- All orange is the accent `#F7931A`, the colour of the 1-2-3 numerals (user pick; a deeper #C25E0A for type was tried and rejected). `P.accentInk` = the same value.
- Orange: act numeral and dash, the top rule, every block label, the second headline line on each page, the foot act label,
  the byline handle, the signatory index numbers, the stop-press borders and profile-picture rings, the CNBC ledger rule,
  the IS IT BROKEN? / BOTH TRUE / NOT BUILT YET stamps, the TODAY -> LATER playhead, the end-card 8 and 2030.
- Unchanged: ALARM / verdict red, OTHER SIDE ink, the ink caption pill.

## White v3 (more graphics and motion)
Delivered as `../The Lock v2 WHITE v3 - ANDY.mp4` / `- ROBBIE.mp4`. v2's source is snapshotted in `out/src-white-v2/`.
Same paper look, orange `#F7931A`, byline and timing, plus `src/components/Motion.tsx` (`Ico`, `DrawPath`, `Ring`, `Travel`, `views`)
and Lucide icons (`lucide-react` 1.86, ISC; copied into `work/_deps/node_modules`):
- I: signatory rows slide in; a red falling-price arrow draws under −11% (shape only, no invented values); megaphone on the ask; a `?` on the stamp.
- II: KEY -> SIGNATURE -> LOCK diagram (rings draw, arrows draw, an orange spark runs on "signature" and opens the lock just after "key"; UNLOCKED stamp);
  agency/shield icons; redaction bars with a moving scan line and `?` icons.
- III: posts slide in from the right with ticking view counters and laughing icons; spinning ghost atom vs live AI/CPU icons;
  "the long way vs the shortcut" path with a bolt running the shortcut; a flipping hourglass on "within months";
  a bolt strikes and cracks the lock while the pickaxe swings and the hash spins.
- IV: profile rings draw; Siren/Scale icons per camp; a live tally of the voices in this story (Drake counted on the alarm side).
- V: encrypted files stream into an archive, an hourglass rides to the lock, the lock opens and files come out;
  timeline markers with icons and a cursor; the upgrade race line runs on "started"; Siren/Scale columns and a comment icon.

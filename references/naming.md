# Naming — one folder layout, readable by anyone

The test: **a person who has never seen this pipeline opens the folder and finds the
video in under three seconds**, without a README, without asking. Everything below
serves that test. If a name needs explaining, the name is wrong.

## Where a project lives

The workspace root is the user's, and it holds exactly two kinds of folder:

```
<workspace>/
   2026-11-27/                      the job: the voice, script and sources they handed over,
                                    and the finished cut(s) delivered back into it
   2026-11-26/                      one folder per job, named by its date
   work/                            every build this pipeline generates
      2026-11-27 fed-hike/         one project, in the tree below
      2026-11-27-remotion-prompt/  a second build of the same brief, a sibling
      _admin/                      old readmes, guides, reorg journals, parked duplicates
```

The rule: **a date folder is a job, `work/` is the factory, and nothing else lives at the
root.** The finished video is delivered *into the date folder it was built from*, next to
the voice and the script, so a person opens the folder they already know and finds the film.

`organize.py new --project` takes a path and writes wherever it is told: tell it `work/`.
A second build of the same brief is a sibling under `work/`, never a suffix on the input
folder and never a folder of its own at the root. Two identical 6 GB project folders
side by side is the failure this section exists to prevent; if a rename would duplicate a
project, park the old one under `work/_admin/` and say so.

## The tree

Every delivered project is the same shape. No exceptions, no per-project variants.

```
2026-11-26 bitcoin-thanksgiving/
│
├── WATCH THIS.mp4              THE video. One file. Never more than one.
├── READ ME.txt                 What this is, what each folder holds. Regenerated.
│
├── 1-script/
│      script.txt               exactly what the voice says
│      sources.md               every number, its link, its date
│      research.txt             the notes the script came from
│
├── 2-voice/
│      voice.mp3                the narration
│      words.json               every word with its start and end time
│      words-aligned.json       the same words, forced-aligned to the audio
│      word-fixes.json          number pronunciation overrides
│      beats.json               the scene clock (one file, resolved)
│      captions.json            the karaoke pages
│
├── 3-pictures/
│      backgrounds/             the photos this film actually used
│      logos/                   the brand marks this film actually used
│      music/                   the music bed, if there is one
│
├── 4-cuts/
│      FINAL/                   the chosen cut: settings + timeline + renders
│      A-poster/                a cut that was tried and not chosen
│      B-harvest/               (same shape as FINAL)
│      C-terminal/
│
├── 5-checks/
│      report.txt               every gate, PASS or FAIL, plain English
│      stills/                  the frames that were looked at
│
├── 9-old/                      superseded things. Safe to ignore, safe to delete.
│
└── assets/                     shared library the renderer resolves from (machine)
```

`4-cuts/FINAL` is the only cut that matters when reading. The other cut folders stay so
the choice stays auditable, and they are identical in shape so nothing has to be
relearned.

## Naming rules

| Rule | Bad | Good |
|---|---|---|
| Numbered folders, in reading order | `Script`, `timing`, `data` | `1-script`, `2-voice` |
| Lowercase, hyphen, no spaces | `Voiceover audio` | `2-voice` |
| No underscores in human paths | `QC_reports` | `5-checks` |
| ISO date first, on anything dated | `Thanksgiving_final_v2` | `2026-11-26` |
| One date format | `Nov 26`, `26-11-2026` | `2026-11-26` |
| No `v2`, `vC4`, `latest`, `final_final` | `vC5` | `A-poster`, `B-harvest` |
| Letters order alternatives, `FINAL` marks the choice | `A_broadcast`, `vC2` | `FINAL`, `A-poster` |
| A file says what it holds, not what made it | `spec.json` | `film-settings.json` |
| Machine-only folders stay lowercase and unnumbered | — | `assets/`, `public/` |

**One file per idea.** `beats.json` and `beats.resolved.json` side by side is the exact
defect this page exists to prevent: two files, one meaning, and nobody knows which one
the render read. There is one `beats.json`.

**No backslash-escaped spaces in anything the renderer touches.** Human-facing folders
use a hyphen (`1-script`), so a shell command never needs quotes and a `staticFile()`
path never needs encoding.

## A delivery is never overwritten

Every iteration is its own file. A re-cut that changes anything — a level, a word, a frame —
gets a new number, and the previous cut stays exactly as it shipped, so a note about "the one
you liked" still points at something that exists.

```
2026-11-27 - Fed Hike - B prompt v3.mp4    whoosh-electric everywhere
2026-11-27 - Fed Hike - B prompt v4.mp4    the user's whooshes, too quiet
2026-11-27 - Fed Hike - B prompt v5.mp4    the user's whooshes at 0.55/0.45   <- current
```

`FINAL` marks which cut is current; the number marks which cut it is. Both together, never
one instead of the other: `FINAL v5`. Renaming the latest to `FINAL` and deleting the rest is
the failure this section exists to prevent — the moment someone says "go back to the version
before the whooshes", there is nothing to go back to.

## The delivery archive

Finished videos leave the project and land in one place, named so the newest is obvious
and there is never more than one "final".

```
1-FINISHED-VIDEOS/
   2026-11-26 - Bitcoin Thanksgiving - FINAL.mp4      the one to post
   2026-11-26 - Bitcoin Thanksgiving - C harvest.mp4  a different look, not chosen
   2026-11-25 - Jensen Rally - FINAL.mp4
   older-versions/
      2026-11-26 - Bitcoin Thanksgiving - A poster.mp4
```

* One `FINAL` per topic and date. A re-render **replaces** it; it does not become
  `FINAL v2`.
* Everything superseded moves to `older-versions/` and keeps its letter, never the word
  `latest`. `(latest)` in a filename is a promise no one can keep.
* The topic is Title Case with spaces, because a person reads it; the date is ISO,
  because a machine sorts it.

## What never ships

These are deleted, not archived, because a stale copy is worse than no copy:

| Never in a project | Why |
|---|---|
| `__pycache__`, `.uv-cache`, `.torch-cache`, `.venv-align` | caches; safe to delete, will be recreated |
| `.hyperframes/` | state from the retired render engine |
| `index.html`, `compositions/*.html` | the retired HTML compositions |
| `_patch_*.py`, scratch scripts | one-off edits that were already applied |
| `transcript.asr.json`, `transcript.pre_align.json` | intermediate ASR passes, superseded by `words.json` |
| `placeholder_outro.mp4` | a placeholder that reached a delivery once |

If a file might matter later, it goes in `9-old/` with the date it was retired. If it
cannot matter, delete it. "Keep just in case" at the project root is how a delivery
folder ends up with 37 entries and a README that says *do not rename this folder*.

## READ ME.txt

Generated by `scripts/organize.py finish`, never hand-written. Ten lines, no jargon:

```
WATCH THIS - Bitcoin Thanksgiving, 26 November 2026
===================================================
The finished video is "WATCH THIS.mp4" in this folder. Double-click it.

1-script    the words that are spoken, and where every number came from
2-voice     the narration and the word timings the video is cut to
3-pictures  the photos and logos used in this video
4-cuts      the build settings. FINAL is the cut in "WATCH THIS.mp4"
5-checks    the quality checks this video passed
9-old       older versions. you can ignore this folder

Made with rollup-faceless-vertical. The cut was built from 4-cuts/FINAL.
```

## Commands

```bash
python scripts/organize.py new    --project "2026-11-26 bitcoin-thanksgiving"
python scripts/organize.py finish --project .              # assemble + READ ME
python scripts/organize.py check  --project .              # report violations, change nothing
python scripts/organize.py migrate --project OLD_FOLDER    # dry-run unless --execute
python scripts/organize.py undo   --project OLD_FOLDER     # reverse the last migrate
```

`migrate --execute` writes `9-old/migrate-journal.json` before it moves anything, and `undo`
replays it backwards. Nothing is deleted: a folder it does not have a destination for goes
to `9-old/unsorted/`, a collision goes to `9-old/duplicates/`, and caches are only removed
with the explicit `--purge-caches` (a virtualenv is archived, never deleted).

**A multi-cut project has no project-level spec.** `check` therefore fails until you rename
the cut you actually delivered to `FINAL` — one rename, and every command that takes
`--project .` then works again.

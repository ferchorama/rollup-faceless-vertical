# Sound-effects library

Every sound here is **generated offline with Earshot** (github.com/Leonxlnx/earshot) by
`scripts/earshot_sfx.py`: procedural synthesis, no third-party recordings, free for any use
without credit. Replaced the myinstants.com downloads on 2026-12-08 (user request); the
originals are kept outside the skill (a dated `_sfx-replaced-2026-12-08/` folder beside the tools).

## Files

```
assets/sfx/
  <key>.wav           48 kHz stereo 16-bit; same keys as before, so specs and code are unchanged
  sfx_manifest.json   the recipe per key (design id, seed, args, gain) + SHA-256 + peak time
  sfx_timing.json     {key: {peak_t, dur}}: where each sound's loudest moment is
  manifest.json       the library manifest sfx.py reads (licence "earshot (generated)", shippable)
```

Each file was scaled to the sample peak of the recording it replaced, so every `volume` in an
existing spec still means the same loudness.

## Using it

```bash
python -I scripts/earshot_sfx.py list                      # every recipe and set
python -I scripts/earshot_sfx.py make assets/sfx --set faceless --match-dir <old dir>
python -I scripts/earshot_sfx.py verify assets/sfx         # re-renders each, compares SHA-256
python -I scripts/earshot_sfx.py sheet assets/sfx sheet.jpg   # spectrograms, to look at them
python scripts/sfx.py list | resolve <key> | verify       # library view, unchanged
```

A new sound = a new recipe in `KIT` (an Earshot design id from `earshot sounds --search <word>`
and a seed) plus a `make --names <key>`. Never reuse a key for a different recipe: old films
must stay reproducible.

## Placement rules

- **Only where something happens on screen.** An effect with no visible cause reads as
  a template.
- **Peak lands one frame after the picture.** Light arrives before sound (`peak_t` in sfx_timing.json).
- **Rotate takes.** The identical whoosh on every cut is the most common tell.
- **Three or four uses per film**, not one per beat.
- **A short, sharp sound for a number landing.** `ui-click` (0.09 s) or `tick` (0.04 s).
- **Nothing over the voice.** If an effect competes with a word, the effect loses.
- The music bed is separate and unchanged (see references/audio.md).

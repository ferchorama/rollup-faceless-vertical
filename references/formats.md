# Formats — the shape of the story, chosen before the script

A **format** is how many acts the film has and what each one is for. It is not a style, a
theme or a treatment: it decides the **sections**, which is the thing that made every film
the same. The old 13-beat skeleton (hook, give-back, damage, single name, other region,
adjacent asset, same-day, mechanism, re-hook, counter-argument, quote, forecast, loop) is
now **one option among six**, and the other five do not share its order or its length.

Pick with `python scripts/formats.py`, write it down with `scripts/plan.py new`, then build
`spec.json` with one scene per section, each carrying that section's `role`.

```bash
python scripts/formats.py                     # the shelf
python scripts/formats.py timeline            # one format in detail
python scripts/plan.py new --project . --format timeline \
    --thesis "the rally was priced for a Fed that did not arrive" \
    --different-from "last film was a chart wall; this one is chronological"
python scripts/plan.py check --project .
```

## The shelf

| Format | Sections | Shape |
|---|---|---|
| `anatomy` | 5 | what happened → why → who it hits → what to watch |
| `thesis` | 5 | claim → evidence → the other side → the test → verdict |
| `timeline` | 5 | the contrast → then → the turn → now → next |
| `three-numbers` | 5 | setup → three figures → the sentence that joins them |
| `one-chart` | 4 | the shape → build the chart → read it → so what |
| `q-and-a` | 6 | the question → answer → follow-up → harder answer → the question left → what we can say |

Word budgets per section live in `scripts/formats.py` and each format totals ~200 words, so
every one of them lands inside the 61-81 s voice gate. `qc.py` fails a format that does not
total 190-215 or does not open on `hook` — the frame-0 contract is not negotiable, because
frame 0 is the thumbnail and the loop target.

## Choosing

Ask what the story *is*, not what it is about:

- one event that needs decoding → `anatomy`
- a disagreement worth staging → `thesis`
- a change that only reads against its own history → `timeline`
- three figures that only mean something together → `three-numbers`
- a single chart that deserves to be read rather than flashed → `one-chart`
- a viewer arriving with obvious questions → `q-and-a`

If two fit, pick the one whose section count you have not used recently. That is what
`scripts/history.py` exists to tell you.

## The plan is the running order

`plan.json` (role `plan`) is written **before** `spec.json`. It carries:

```json
{
 "format": "timeline",
 "thesis": "one sentence a person could argue with",
 "hero_image": "the one picture the film is built around",
 "different_from_last": "what this film does that the previous one did not",
 "beats": [{"role": "hook", "label": "The contrast", "words": 18}]
}
```

`different_from_last` is mandatory and must be a real sentence. It is the cheapest
anti-repetition device in the pipeline: a person has to look at the last film and name a
difference before the next one is allowed to exist.

`spec.json` then carries one scene per section, with the section's role:

```json
{"format": "timeline",
 "scenes": [{"beat": "hook", "role": "hook", "type": "hook", ...},
            {"beat": "then", "role": "then", "type": "counter", "variant": "hero", ...}]}
```

`qc.py static` fails if the scene roles do not match the plan's roles in order, or if any
scene has no role at all. A film cannot quietly grow a 15th beat.

## What a format does not decide

The format sets the sections; it does not pick the scene type, the treatment or the
arrangement. Those stay free per beat, which is what makes two `timeline` films look
different from each other even though they share a skeleton:

| Decision | Chosen by | Varies per |
|---|---|---|
| sections and order | `format` | film |
| the scene type | the author, in `spec.json` | beat |
| what the beat is visually | `treatment` — `scripts/assign.py --write` allocates it | beat |
| how the graphic is drawn | `variant` — `scripts/assign.py --write` allocates it | beat |
| the skin | `theme` (`broadcast`, `terminal`, `poster`, `harvest`) | film |

`assign.py` is what makes "no two videos look the same" mechanical rather than a hope: it
scores every feasible (variant, treatment) pair against the ledger, penalising anything the
last five films used, anything already used twice in this film, and anything repeating the
beat before. It is deterministic — same project, same ledger, same assignment — so a rebuild
reproduces a delivery exactly, while a *new* film is pushed off the previous one.

## The anti-repeat gate

`scripts/history.py` keeps `library/history.json`: format, theme, scene-type sequence,
treatments, arrangements, grounds, photographs and mean shot length of every delivered film.
`qc.py static` compares the film being built against the last five:

```
differs from recent films (similarity < 0.72)   FAIL  0.86; scene sequence 100% positional match
```

Above 0.72 it fails; above 0.50 it warns. The reasons are always named, so the fix is
obvious: change the format, change the treatments, or stop reusing the same photographs.

Record a delivery with `python scripts/history.py record --project .` (`organize.py finish`
does it for you).

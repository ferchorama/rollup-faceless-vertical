# Quoting a person — the house format, and when it is mandatory

A beat that names a person is **not** a stat card and not a quote in the same type as the
rest of the film. It is a quotation, in one fixed format. This page is the format; the rules
below are the format. Only the parts marked *enforced* are gates today; the rest is review discipline.

## When it is mandatory

Whenever the voice **names a person** — a speaker, an official, a guest, an author — that
beat carries a quotation in this format. No exceptions, and no substitute:

- not a quote card in the film's body type,
- not a logo with a sentence under it,
- not a headline with the quote as a sub-line.

**Not enforced yet.** The intended gate is "the VO names a person and no beat carries a
`quote_portrait`", with `quote_portrait` set on a `quote` scene. `qc.py` cannot detect "the VO
names a person" without a spec flag, so today this is a review rule, not a FAIL.
`remotion/src/components/PersonQuote.tsx` is the component for it and is not wired into
`SceneView` yet either — see the status note at the foot of this page.

**Quoting an X post:** the post card's avatar is the handle's real current profile picture
(`unavatar.io/x/<handle>`), never a monogram; see SKILL.md house rule 10.

If the person is named but **no portrait exists**, the portrait slot holds their
organisation's mark in the same layout (Pershing Square for Ackman, for example). Never
substitute a stock photo of a person, and never invent a face.

## The format

Reading order, top to bottom, on the film's ground with the brand bug top-right:

| # | element | spec |
|---|---|---|
| 1 | **Kicker** | one line, ALL CAPS, accent, 40 px, wide tracking — the claim, not the subject: `DEC 9: HIKE, NOT CUT` |
| 2 | **Attribution** | 26 px, ALL CAPS, accent: `NAME · ROLE, ON TOPIC` — `JOHN WILLIAMS · NY FED PRESIDENT, ON INFLATION` |
| 3 | **The quote** | the film's own quote voice, 72-104 px, 2-3 lines, typographic quotes, with the key phrase marked in the film's accent — a serif face and a black-on-accent block on an editorial/serif film, Barlow 800 on a dark broadcast film. What must not move is the *construction*: big, few words, one marked phrase |
| 4 | **Stat pill** | 28 px, accent fill, black text: the number the quote is about — `PCE INFLATION 3.8%` |
| 5 | **Portrait** | large, bottom-anchored, black and white, cut out with a **white keyline** around the subject, cropped by the bottom edge, occupying the lower half of the frame |

The type lives in the upper half, the portrait in the lower half, and the two overlap by
roughly a third. Nothing that must be read sits outside y 250-1570.

## The animation

Everything is frame-driven (`useCurrentFrame`); nothing by wall clock.

1. the kicker wipes in on the first syllable of the name;
2. the attribution fades up 4 frames later;
3. the quote lines rise word by word on a spring, 2 frames apart;
4. the accent block behind the key phrase **sweeps left to right** as those words land —
   the sweep is the beat's punctuation;
5. the stat pill pops with a small overshoot;
6. the portrait springs up from below the frame and settles with one soft bounce.

The card assembles itself. No cross-fade to black, no slide-in of the whole block.

## The cut-out

The portrait is a **sticker**: the subject separated from the background, with a 6-8 px white
keyline, on the film's ground. Three ways to get there, in order of preference:

1. **Offline segmentation** (rembg / u2net / a model already on the machine) → a transparent
   PNG, then draw the keyline by dilating the alpha.
2. **Arch mask** — the photo cropped to a tall arch with a 6 px white border. Honest and
   clean, reads as a portrait plate, but it is a fallback: say so in the delivery report.
3. **Never** a soft glow or a blurred halo faking a cut-out. It reads as a mistake.

Record the portrait's licence and source next to the photo manifest: the Fed, Treasury and
White House portraits are public domain, Wikimedia portraits are usually CC-BY or CC-BY-SA
and need the author named in the report.

## What this replaces

A `quote` scene without a portrait is still legal for a *written* quote with no person on
screen (a document, a filing, a headline). The moment a person is named in the voice, this
format wins and the plain card is the defect.

## The implementation that ships with the skill

- `remotion/src/components/PersonQuote.tsx` — the component: `kicker`, `attribution`, `lines`
  (with the accent phrase marked), `pill`, `portrait`, and the spring/sweep timings. Use it
  rather than rebuilding the format; it is the reference implementation.
- `scripts/make_cutouts.py` — turns a portrait into the sticker: u2net mask, monochrome,
  white keyline baked by dilating the alpha. It needs `onnxruntime` and the 168 MB `u2net.onnx`
  model, which is **not shipped**: it is downloaded on first use into
  `$ROLLUP_CACHE/models/u2net.onnx`, or pointed at with `ROLLUP_U2NET=/path/to/u2net.onnx`.
  Until the model is present the script refuses; use the arch-mask fallback and say so.

## One thing that changed in practice

The first versions of this format used a serif face with the key phrase black on a solid accent
block, taken from a reference the user supplied. In the Fed Hike build that treatment was
rejected and the card was rebuilt in the film's own language: an accent `“` mark that swings in,
Barlow 800 in white, a muted credit line, a bordered chip. The review team's conclusion is that
**the construction is the law, the typeface is the film's**. Do not import a serif into a dark
broadcast film to satisfy this page, and do not flatten an editorial film's serif to satisfy it
either.

The parts that never bend: the kicker, the `NAME · ROLE, ON TOPIC` attribution, one marked phrase,
the stat chip, the cut-out portrait with its keyline over the lower half, and the assembly order.

# Script — the triple hook, the beats, and the loop

## Length is arithmetic

| Component | Value |
|---|---|
| Words | 195-215 |
| Voiceover | 61-81 s (measured after generating, not estimated) |
| Outro | 7.0 s, unchanged |
| Total | over 60 s, under 90 s, target max 89 s |

Words → seconds depends on the voice and the pace, so **the recording decides**.

**Break tags cost time (house style from 2026-12-07).** Scripts are written as one paragraph per
beat, each ending in an ElevenLabs `<break time="0.6s" />`. Ten breaks add 6 s, so the word
ceiling falls to about **200**: estimate `words / 2.73 + 0.6 x breaks` and keep it ≤ 81 s before
recording. Count words with the tags stripped.
Never pad to reach a length and never time-stretch a VO that came in long.

## The triple hook

Three hooks, in the first three seconds, all promising the same thing. If they
promise different things the viewer is confused and swipes.

1. **Text hook** — a box of one or two lines, separate from the captions, present at
   full size on frame 0 (no pop-in, so frame 0 is a clean loop target). Line 1 in the
   highlight colour, line 2 in the accent. It states the turn, not the number:
   `JENSEN RALLY / ERASED. FED NEXT?`
2. **Spoken hook** — the first VO line. It *adds* to the text; it does not repeat it.
   The text asks the question, the voice supplies the size.
3. **Visual hook** — the topic obvious before a word is read. A line that spikes and
   returns to its base with ERASED stamped on it. A bar next to a sliver. A map going
   red.

**Payoff.** Later beats answer the question the hook asked. The final line reads the
hook box aloud or closes the same loop, and the last frames are the frame-0 component.

**This is measured, not intended.** Four gates hold it:

| Gate | Rule |
|---|---|
| `first scene is the hook` | the plan's first section is a `hook` scene |
| `the hook holds >= 3.0 s` | the first beat lasts at least three seconds |
| `the hook keeps its visual (not photo-led)` | `photo-led` withholds the chart, so a hook may not use it (the build refuses it too) |
| `frame 0 carries all three hooks` | the DOM audit renders frame 0 and fails if `hook-band` or `hook-plot` is absent or under 0.95 opacity — nothing still arriving, or the thumbnail is half a hook and the loop has a seam |
| `the spoken hook lands inside 3.0 s` | **the 3-second rule (user, 2026-12-07).** The first spoken sentence is **at most 8 words**, which is about 3 s at the house pace of ~2.7 words/s. Its payoff (the number or the turn) must sit in it, ideally as the first words. After the VO, the last word of that sentence in `words.json` must end ≤ 3.0 s; if it does not, cut words from the sentence and never speed up the read. The text, voice and visual all promise the same thing in that window |

The last one is the one that caught a real defect: `bodyStyle` scaled the graphic about the
frame's left edge instead of the content column's, which dragged a `type-led` hook to x=73,
outside the 120 px safe edge. Frame 0 is audited now, so that class of error cannot ship.

### Hook patterns that work

| Pattern | Shape |
|---|---|
| Number, then erased | "up six and a half percent" / "by Wednesday, almost all of it was gone" |
| Question with a deadline | "does a selloff change the Fed's mind?" / "not yet" |
| Named person, hard number | "X's return sent the index up N%" |
| Contrarian | "the thing everyone called a bottom was the top" |

Avoid: a teaser with no fact in it, a definition, a greeting, "in this video".

## Writing the lines

- **News-first, hard number in the first sentence.** The fact, not the setup.
- **One idea per sentence.** Short. Plain words. Read it aloud; if you run out of
  breath, it is two sentences.
- **Numbers are spelled as spoken** in the VO ("forty one") and shown as digits on
  screen (`+41%`).
- **Say the unit once.** "four percent", not "four percent of a percentage".
- **No em dashes.** No hashtags. No handles. No spoken CTA.
- **Frame on the market and the data**, never on the host.
- **Two alternate openers** with the same hook box and the same ending, so the first
  line can be swapped without a rewrite.

## Beat structure — pick a format, do not reuse the last one

There is no single skeleton any more. `references/formats.md` has six structures of 4-6
sections each, and `scripts/plan.py new --format <name>` writes the running order before the
script exists. The rule is: the **format** decides the sections, and the format must not be
the one the previous film used (`scripts/history.py` tells you which that was).

```bash
python scripts/formats.py          # the shelf
python scripts/plan.py new --project . --format timeline --thesis "…" --different-from "…"
```

The 13-beat news skeleton this skill used to prescribe is now **one** of the six —
`anatomy` — and even that has five sections, not thirteen. It was the single biggest reason
two films shared their shape.

The worked example below is a real film built with it. Read it for the *writing*, not for
the section list: a `thesis` or `one-chart` film would open the same way and then go
somewhere else entirely.

## Trim plan

Write it before you record, so a long VO has a defined answer:

1. cut the scene-setting sentence,
2. fold one beat into the next (never delete a number that the picture still shows),
3. shorten a quote to its clause,
4. if it is still over 81 s, stop and report.

## The captions are the script

The captions show the script word for word, with digits where the voice says words.
That means the script file is also the caption source, and `align_script.py` is how
you keep the two honest: it aligns the recording to the script and writes only the
text fixes, leaving the timings alone.

## Worked example (the reference film)

```
Monday, Jensen Huang's return to Nvidia sent the Nasdaq up six and a half percent.
By Wednesday, almost all of it was gone.
Today the Nasdaq fell about four percent. The S&P 500, nearly three. Chip stocks, about seven.
Nvidia's thirty one percent jump set a record for value added in one day. More than half is gone.
South Korea's KOSPI fell six percent and triggered a pause on program selling. Taiwan dropped nearly five.
Crypto is bleeding too. Bitcoin is near fifty eight thousand dollars, down about a quarter this month.
Same day: hotter inflation, and new tariffs proposed on fourteen trading partners.
Core PCE, the Fed's favorite gauge, hit three point three percent. The target is two.
Does a selloff change the Fed's mind? Not yet. Traders still price a ninety eight percent chance of a hike on December ninth.
But Goldman Sachs estimated last week's slide already worked like a full point of rate hikes.
Bill Ackman says if the Fed keeps hiking, it will put the US and the world in recession.
Into 2027, strategists still see the S&P 500 at eight thousand one fifty.
RSM puts recession odds at fifteen percent, with another hike by March.
The rally is gone. Is the Fed next?
```

209 words, 77.0 s of voice, 84.4 s with the outro. (This film predates the 3-second rule: its 13-word opener lands at about 4.8 s. Under the rule it would open with something like "Nasdaq up six and a half percent. Monday." and keep the rest.) Note what it does: number, then
erasure; three indices in one breath; one name, one ladder; a second region; an
adjacent asset; two same-day facts with no arrow; the mechanism; the question again;
the counter-argument; the quote; the forecast; the loop.

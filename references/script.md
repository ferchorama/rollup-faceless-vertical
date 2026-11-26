# Script — the triple hook, the beats, and the loop

## Length is arithmetic

| Component | Value |
|---|---|
| Words | 195-215 |
| Voiceover | 61-81 s (measured after generating, not estimated) |
| Outro | 7.0 s, unchanged |
| Total | over 60 s, under 90 s, target max 89 s |

Words → seconds depends on the voice and the pace, so **the recording decides**.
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

## Beat structure

A 13-beat skeleton that fits 60-90 s. Each beat is one number and one picture.

| # | Beat | What it does |
|---|---|---|
| 1 | Hook | text + spoken + visual, all three |
| 2 | The give-back | quantifies how much of the move is gone |
| 3 | The damage | three indices as bars |
| 4 | The single name | a price ladder with the turn marked |
| 5 | The other region | a second market's move |
| 6 | The adjacent asset | crypto, credit, commodities |
| 7 | Same-day context | two events, side by side, no arrow |
| 8 | The mechanism | the gauge or the release everyone is watching |
| 9 | Re-hook | the question again, with the odds |
| 10 | The counter-argument | who disagrees, and their number |
| 11 | The quote | one sentence, credited |
| 12 | The forecast | target, dashed, labelled FORECAST |
| 13 | Loop + odds | the last line, then the frame-0 component |

Beats 9-13 are where most shorts sag: they are still information, but they need the
same treatment as the hook, not a wall of text.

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

209 words, 77.0 s of voice, 84.4 s with the outro. Note what it does: number, then
erasure; three indices in one breath; one name, one ladder; a second region; an
adjacent asset; two same-day facts with no arrow; the mechanism; the question again;
the counter-argument; the quote; the forecast; the loop.

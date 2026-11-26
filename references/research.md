# Research — choosing the story and sourcing every number

The rule that shapes everything else: **if it cannot be sourced, it is not in the
film.** No number, no quote, no causal claim without a primary source you can open.

## 1. The daily scan

Scope is crypto, finance and technology. Politics, sport and celebrity are out
unless they move a market. One scan a day, before anyone writes.

**7-day dedupe.** A story covered in the last seven days is not repeated unless
something materially new happened. Say what was excluded and why: an empty scan
looks like a lazy one.

**Score, don't rank by feel.** Four criteria, 1-5 each, 20 max:

| Criterion | The question |
|---|---|
| Timeliness | did this happen in the last 24 hours? |
| Surprise | does it contradict what people expected? |
| One number | is there a single figure that can carry a whole beat? |
| Broad appeal | does it matter to someone who does not hold the asset? |

List five, best first, with the total and the four subscores, e.g.
`18/20 (timeliness 5, surprise 4, number 5, appeal 4)`. Under 12/20 the honest
answer is "nothing strong today, here is an evergreen angle with fresh data".

**Two story cards, not one.** The person commissioning picks, and often picks the
one you did not recommend. Write both at the same quality.

```
STORY:  2-3 line summary
SOURCES: links, each with its date
ANGLE:  one line on why it travels
VOICE:  who reads it
FIRST FRAME: the one visual that makes the topic obvious
```

## 2. Where to look

**Primary first.** The body that published the number: BEA for PCE, USTR for a
tariff determination, the exchange or index for a close, the company's own post for
a corporate event, CME for odds. Then a reputable outlet quoting it, with a date.
Never a content farm, never an aggregator quoting another aggregator.

| Need | Sources |
|---|---|
| Index and price levels | Yahoo Finance chart API, exchange closes, CNBC live blog |
| Crypto | CoinGecko, CoinDesk, exchange APIs, Farside for ETF flows |
| Onchain | DefiLlama, Dune |
| Macro releases | BEA, BLS, Federal Reserve, ECB |
| Policy | USTR, White House, ministry sites |
| Odds | CME FedWatch, Polymarket |
| Expert view | the named person, the publication, the date |

## 3. The sourcing contract

1. **Timestamp anything live.** "Nov 25 2026, 11:18am ET" is part of the number. A
   price without a time is not data.
2. **Re-check before voicing, and again at the close**, if the script uses live
   levels. Write the swap rule into the script: keep "almost all of it" only if the
   index closes below a stated level.
3. **Note what failed to load.** A paywall is a sourcing note, not a reason to
   invent. "The WSJ article would not load; the detail came from X, Y, Z" belongs at
   the top of the file.
4. **Flag disagreements, never average them.** If two sources say 7 and 8, the number
   does not go in the script until you know which is right.
5. **No causal claim without a source, and often not even then.** Two events on the
   same day are "same day". The moment you write "because", you owe a mechanism.
6. **Never invent a quote, a handle, or an official phrase.** A close paraphrase is
   labelled as a paraphrase.
7. **Check the adjective against the data.** A 20% drawdown is not a crash. "Record"
   needs the record it beat. "Largest ever" needs a source that measured "ever".

## 4. The fact list

Every film ships one: every claim, its source, its date. It is also the QC
instrument — a number on screen that is not on this list is a defect.

| Claim as spoken / shown | Source | Date |
|---|---|---|
| Nasdaq +6.51% to 24,089.56 Monday | CNBC live blog | Nov 23 2026 |
| Nasdaq gave back ~94% of that gain | Yahoo Finance closes (calc.) | Nov 25 2026 11:18am ET |

## 5. What "good" looks like

A story is ready to script when you can say, in one sentence and without an
adjective, what changed, by how much, and why a stranger should care — and you can
point at the document that says so.

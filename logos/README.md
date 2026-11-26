# Logo library

One folder, every video. A logo downloaded for any short lands here, is measured, and
is reused by every later job instead of being found again.

## The rule this library enforces

**Logos must be downloaded, never created.**

A brand mark is someone else's trademark. It is fetched from the brand's own press kit
or from Wikimedia Commons, with the URL recorded, or it is not used. `logos.py` refuses
to register a file without a source, and refuses a source that says "created", "drawn",
"traced" or "generated".

When no file can be obtained, the beat renders the brand's **name** in type and the
report says which label was used instead. A hand-made logo is a false claim; a text
label is honest.

## Transparency comes first

A mark is placed bare on the dark plate only when it is transparent and its ink reads
there. Order of preference, enforced by `logos.py resolve`:

1. the brand's own transparent reversed file (`<key>-white`), `on_dark: true`
2. a transparent dark mark, rendered on a light chip (the plate changes, never the mark)
3. a file with a solid background (last resort; find a transparent one)

`node scripts/logo_audit.mjs --write` measures every file in Chrome and records
`transparent`, `dark_ink_share` and `on_dark` in the manifest. Keep originals: a
reversed file is added as a new `-white` key, never written over the colour one.
Removing a background from a downloaded file is allowed only when no transparent file
exists and the cut is clean; say so in `notes`.

## Files

```
logos/
  manifest.json   every entry: key, file, source URL, licence, sha256, ink metrics
  svg/            vector marks (preferred)
  png/            raster marks (transparent PNG only)
  photos/         released photography, credits in the filename
  README.md       this file
```

## The manifest is the point

For every file it records where it came from, under what licence, its hash, and its
**ink box** — the real artwork, not the canvas. That last one matters: a PNG with a
soft drop shadow and empty padding, anchored by its canvas, sits wrong by about a fifth
of its height. Anchoring by ink is what makes a mark read at the weight of the caption.

## Using it

```bash
python scripts/logos.py list                 # what is available
python scripts/logos.py resolve nvidia nasdaq
python scripts/logos.py text nvidia          # the label to use if a file is missing
python scripts/logos.py verify               # re-measure everything
```

`resolve` exits non-zero when a key is missing, so a build cannot quietly ship a
placeholder.

## Getting a new mark

```bash
# the sanctioned path: fetch, and the URL is recorded for you
python scripts/logos.py fetch nasdaq \
    --url https://upload.wikimedia.org/wikipedia/commons/8/87/NASDAQ_Logo.svg \
    --licence "nominative use (Wikimedia Commons)" --text NASDAQ

# a file you already hold from a press kit
python scripts/logos.py add acme --file acme.svg \
    --source "acme.com/press" --licence "brand kit" --text ACME
```

`fetch` refuses a file that is not a real SVG, or one implausibly small (a blocked page
is 200 bytes of HTML). Never guess a Commons filename: resolve the exact title through
the API, then fetch that URL. Names like `Nasdaq_logo.svg` 404 while `NASDAQ_Logo.svg`
works.

## What is in it today

| Key | Kind | Aspect | Fallback | Source |
|---|---|---|---|---|
| `nvidia` | svg | 5.47 | NVIDIA | Wikimedia Commons |
| `nasdaq` | svg | 3.52 | NASDAQ | Wikimedia Commons |
| `bitcoin` | svg | 1.00 | BITCOIN | Wikimedia Commons |
| `goldman-sachs` | svg | 2.27 | GOLDMAN SACHS | Wikimedia Commons |
| `jpmorgan` | svg | 8.95 | JPMORGAN | Wikimedia Commons |
| `cme-group` | svg | 6.51 | CME FEDWATCH | Wikimedia Commons |
| `the-rollup` | png | 4.30 | THE ROLLUP | the show's own brand kit |

Anything else falls back to its text label. That is not a failure state — it is the
designed fallback, and it keeps a delivered frame honest.

## The rules a logo must obey on screen

- **Never recolour, stretch, crop, rotate or redraw.** Scale uniformly; animate the
  whole file (spring, fade, scale), never a part of it.
- **If a dark mark is invisible on the near-black plate, change the plate, not the
  logo.** A light chip behind the mark is the fix.
- **Its own band.** `y 942`, below the chart, above the source line. Never over a chart
  axis, never near the captions.
- **Height 46 px inside a 74 px chip**, so it reads as a mark and not a headline.
- **A named brand gets its mark on that beat.** If the voice says the name, the frame
  shows the logo. This is not decoration; it is what separates a package from a
  slideshow.
- **No outlet logos** (CNBC, Reuters, Bloomberg) in the frame. Cite them in the source
  line; do not put their mark on screen.
- **No faces.** A person is a credit line.

## More sources

See ../references/tools.md section 1: press kits, svglogos.dev, CoinGecko, spothq
cryptocurrency-icons, Brandfetch, Simple Icons (monochrome only). Most are UNPROVEN.

## Square marks (2026-11-25)

A square mark (coin, app icon) reads tiny at the 52 px wordmark height. Set `logo_h` (e.g. 110) and `logo_pos` beside the item it names (for example a coin mark next to "BITCOIN NOW"). It still enters on its spoken name (`logo_say`).

# Performance — where the time goes, measured

Two stages dominate everything else, and one of them is now cached. The numbers below were
measured on this machine (Windows, Ryzen-class CPU, Node 22, Remotion 4.0.547, a 77.4 s /
2322-frame project) on 2026-11-27. Re-measure on yours before trusting them:

```bash
python scripts/qc.py all --project . --video master.mp4 --no-cache
```

## The budget

| Stage | Time | Notes |
|---|---|---|
| `qc.py overlap` (DOM audit) | **91 s** | 184 stills through headless Chrome — the single biggest QC cost |
| `qc.py build` (`tsc`) | 2.4 s cold | type-checks the whole Remotion project |
| `stills.mjs` (6 stills) | ~5 s | one bundle, one browser |
| `qc.py static` | 0.6 s | reads JSON only |
| `audio_analysis.py` | 1.9 s | ffmpeg decode + numpy envelope/onsets for a 77 s VO |
| `build_film.py` | 0.1 s | writes film.json, copies staged assets by size |
| `render.py` | **not measured here** | the capture is the dominant cost of a delivery; measure it on the machine that ships |

The render is still where a delivery's wall clock goes. Everything above is bookkeeping
around it, except the DOM audit, which is a real render — 184 stills is a film's worth of
Chrome startup and layout.

## The cache

`tsc` (2.4 s) and the DOM audit (91 s) depend only on files that usually have not changed
between two runs of the same project, so both results are cached under a hash of exactly
those inputs (`scripts/cache.py`):

| Result | Keyed on | Cold | Warm |
|---|---|---|---|
| `tsc` | `remotion/src/**`, `package.json`, `tsconfig.json` | 2.4 s | **0.1 s** |
| DOM audit | the above + `scripts/dom_audit.mjs` + `film.json` | 91 s | **0.1 s** |

A changed byte anywhere in those trees invalidates the entry, so a stale PASS cannot survive
an edit. The report says `PASS  cached: … unchanged since <time>` so a reader is never misled
about what was measured, and `--no-cache` forces both to run for real.

Measured: 94.0 s cold → 0.1 s warm; touching `remotion/src/lib/anim.ts` returned it to
97.6 s, then back to 0.1 s once the file was restored.

**Practical effect:** the loop that used to cost ~95 s per iteration (edit → audit → look)
costs ~95 s only when the template changed. When you are iterating on a *spec* — which is
most of a project — `film.json` changes but `remotion/` does not, so the audit is the only
thing that re-runs… which is why spec iteration is still expensive: `film.json` is part of
the audit key. That is deliberate: a spec edit changes the layout, and the audit is the gate
that would catch it.

## What to run, in this order

1. `qc.py static` — 0.6 s, catches plan/format/variety/timing errors before anything renders.
2. `qc.py build` — 2.4 s cold, 0.1 s warm; catches a template that does not compile.
3. `stills.mjs --at …` — look at four frames before paying for a render.
4. `render.py --draft` — half-scale, CRF 28, to check motion.
5. `qc.py overlap` — 91 s, but only when the layout changed; run it once per layout change,
   not once per word edit.
6. `render.py` — the delivery. Do not stack several delivery renders in parallel on one GPU;
   they contend for the capture and take longer in total.

## Notes from the render wrapper

`render.py` writes a raw render and then re-encodes it (`scale=in_range=pc:out_range=tv`,
`yuv420p`, CRF 21, `+faststart`). The re-encode is not optional: the raw capture is full-range
and several players render that washed out. `--keep-raw` keeps the intermediate for
comparison. `--chunk-seconds N` splits the capture into parts and concatenates them, which is
the recovery path when a long single capture dies on a machine with limited GPU memory — it is
slower in total, so use it only after a failure.

Concurrency defaults to `min(8, cpu_count // 2)`. Higher values are not automatically faster:
the capture is bound by the browser, not by the number of workers.

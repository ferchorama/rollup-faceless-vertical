"""Assign a shot to every beat, so two films cannot come out the same.

    python scripts/assign.py --project .            # show the assignment it would make
    python scripts/assign.py --project . --write    # write variant/treatment into spec.json

The format decides the sections (references/formats.md). This decides, per beat, **which
arrangement and which treatment** draws it — the two axes that make two `timeline` films look
unlike each other. It is a greedy allocator over `library/history.json`:

  * a (type, variant) pair or a treatment used recently is penalised, so the same graphic
    does not come back next film;
  * the beat before matters (no three of a kind in a row);
  * feasibility is respected (`photo-led` needs a `bg`; `counter:split` needs two items);
  * ties break on a hash of (film id, beat), so the same project always assigns the same
    shots — determinism, not randomness.

Without a ledger every choice is legal and the first film is arbitrary; with one film
recorded, the next film is pushed away from it. That is the whole mechanism.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import history
import paths

VARIANTS: dict[str, tuple[str, ...]] = {
    "bars": ("rows", "columns", "lollipop"),
    "counter": ("rows", "hero", "split"),
}
TREATMENTS = ("chart-led", "type-led", "photo-led")
DEFAULT_VARIANT = {"bars": "rows", "counter": "rows"}


def _jitter(film_id: str, beat: str, choice: str) -> float:
    h = hashlib.sha256(f"{film_id}|{beat}|{choice}".encode("utf-8")).digest()
    return int.from_bytes(h[:4], "big") / 0xFFFFFFFF


def options(scene: dict) -> list[tuple[str, str]]:
    """Feasible (variant, treatment) pairs for this scene."""
    t = str(scene.get("type") or "")
    vs = VARIANTS.get(t, (DEFAULT_VARIANT.get(t, ""),))
    if t == "counter" and len(scene.get("items") or []) != 2:
        vs = tuple(v for v in vs if v != "split")
    if t not in VARIANTS:
        vs = ("",) if t not in VARIANTS else vs
    out: list[tuple[str, str]] = []
    for v in vs:
        for tr in TREATMENTS:
            if tr == "photo-led" and not scene.get("bg"):
                continue
            # a hook must keep its visual: photo-led withholds the chart, and the triple hook
            # needs all three on frame 0 (references/script.md)
            if tr == "photo-led" and t == "hook":
                continue
            out.append((v if v else "rows", tr))
    return out or [("rows", "chart-led")]


def recent_usage(hist: list[dict]) -> tuple[dict[str, float], dict[str, float]]:
    """Recency-weighted *share* of each arrangement and treatment across the last films.

    Shares, not counts: a 19-beat film would otherwise outweigh a 9-beat film by raw volume
    alone, and the history term would swamp every other consideration in the score."""
    var: dict[str, float] = {}
    treat: dict[str, float] = {}
    n = len(hist)
    for i, f in enumerate(hist):
        weight = (i + 1) / n
        scenes = max(len(f.get("scene_types") or []), 1)
        for key in f.get("variants") or []:
            var[key] = var.get(key, 0.0) + weight / scenes
        for tr in f.get("treatments") or []:
            treat[tr] = treat.get(tr, 0.0) + weight / scenes
    return var, treat


def assign(spec: dict, plan: dict | None, hist: list[dict]) -> list[dict]:
    film_id = str(spec.get("id") or "film")
    var_use, treat_use = recent_usage(hist)
    scenes = spec.get("scenes") or []
    chosen: list[dict] = []
    prev_v = prev_t = None
    run_v = run_t = 0
    used_treat: dict[str, int] = {}
    used_var: dict[str, int] = {}

    for i, sc in enumerate(scenes):
        beat = str(sc.get("beat") or f"b{i}")
        cands = options(sc)
        best = None
        for v, tr in cands:
            key_v = f"{sc.get('type')}:{v}"
            score = 0.0
            score += 1.4 * var_use.get(key_v, 0.0)      # seen in a recent film
            score += 1.4 * treat_use.get(tr, 0.0)
            score += 0.7 * used_var.get(key_v, 0)        # already used in THIS film
            score += 0.6 * used_treat.get(tr, 0)
            if v == prev_v:
                score += 1.2 * run_v                     # three in a row is a block, not a choice
            if tr == prev_t:
                score += 1.2 * run_t
            score += 0.15 * _jitter(film_id, beat, f"{v}|{tr}")   # tiebreak only
            if best is None or score < best[0]:
                best = (score, v, tr)
        assert best
        _, v, tr = best
        run_v = run_v + 1 if v == prev_v else 1
        run_t = run_t + 1 if tr == prev_t else 1
        prev_v, prev_t = v, tr
        # KEY BUG GUARD: count the CHOSEN pair, not whatever the candidate loop ended on
        chosen_key = f"{sc.get('type')}:{v}"
        used_var[chosen_key] = used_var.get(chosen_key, 0) + 1
        used_treat[tr] = used_treat.get(tr, 0) + 1
        chosen.append({"beat": beat, "type": sc.get("type"), "variant": v, "treatment": tr,
                       "role": str(sc.get("role") or "")})
    return chosen


def report(chosen: list[dict]) -> None:
    treat_counts: dict[str, int] = {}
    var_counts: dict[str, int] = {}
    for c in chosen:
        treat_counts[c["treatment"]] = treat_counts.get(c["treatment"], 0) + 1
        key = f"{c['type']}:{c['variant']}"
        var_counts[key] = var_counts.get(key, 0) + 1
    print(f"{'#':>2}  {'beat':<14} {'type':<9} {'variant':<10} treatment")
    for i, c in enumerate(chosen, 1):
        print(f"{i:>2}  {c['beat']:<14} {str(c['type']):<9} {c['variant']:<10} {c['treatment']}")
    print("\ntreatments:", ", ".join(f"{k}×{v}" for k, v in sorted(treat_counts.items())))
    print("arrangements:", ", ".join(f"{k}×{v}" for k, v in sorted(var_counts.items())))
    print(f"distinct treatments: {len(treat_counts)} of 3 · distinct arrangements: {len(var_counts)}")


def main() -> int:
    ap = argparse.ArgumentParser(prog="assign.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=".")
    ap.add_argument("--write", action="store_true", help="write variant/treatment into the spec")
    ap.add_argument("--against", type=int, default=history.LIMIT, help="how many films to avoid")
    args = ap.parse_args()

    project = Path(args.project).expanduser()
    spec = paths.load(project, "spec", None)
    if not spec or not (spec.get("scenes") or []):
        print(f"assign: no spec with scenes in {project}", file=sys.stderr)
        return 2
    plan = paths.load(project, "plan", None)
    hist = history.load().get("films", [])[-args.against:]

    chosen = assign(spec, plan, hist)
    if not hist:
        print("assign: the ledger is empty, so every choice is legal and this is arbitrary;")
        print("        record a delivered film (scripts/history.py record) and the next assignment diverges.\n")
    else:
        print(f"assign: avoiding {len(hist)} recent film(s)\n")
    report(chosen)

    if args.write:
        for sc, c in zip(spec["scenes"], chosen):
            sc["variant"] = c["variant"]
            sc["treatment"] = c["treatment"]
        dest = paths.out(project, "spec")
        dest.write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
        print(f"\nwrote {dest}")
        print("next: python scripts/build_film.py … then python scripts/qc.py static --project .")
    else:
        print("\n(dry run; pass --write to apply to spec.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

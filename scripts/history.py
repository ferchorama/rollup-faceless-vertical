"""Remember the last films, so the next one can be told apart from them.

    python scripts/history.py show
    python scripts/history.py compare --project .
    python scripts/history.py record  --project .

The ledger lives at `<skill>/library/history.json`, next to the logo and sfx libraries. It
is what turns "make it different" from a wish into a gate: `compare` fingerprints the film
being built and reports how close it is to the last few.

`qc.py static` calls `compare` and FAILs above the threshold. Nothing is deleted from the
ledger; a re-delivered cut just appends a new entry.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import paths

LIMIT = 5              # how many previous films to compare against
FAIL_AT = 0.72         # at or above this, the film is a rerun of an earlier one
WARN_AT = 0.5


def library_path() -> Path:
    return Path(__file__).resolve().parent.parent / "library" / "history.json"


def load() -> dict:
    p = library_path()
    if not p.is_file():
        return {"films": []}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"films": []}
    data.setdefault("films", [])
    return data


def _jaccard(a: set, b: set) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / max(len(a | b), 1)


def fingerprint(spec: dict, film: dict | None = None, plan: dict | None = None) -> dict:
    """The parts of a film that make two films feel the same."""
    scenes = spec.get("scenes") or []
    types = [str(sc.get("type") or "") for sc in scenes]
    treats = [str(sc.get("treatment") or spec.get("default_treatment") or "chart-led") for sc in scenes]
    variants = [f"{sc.get('type')}:{sc.get('variant') or 'rows'}" for sc in scenes]
    grounds = [str(sc.get("ground") or "black") for sc in scenes]
    bgs = [Path(str(sc.get("bg"))).stem for sc in scenes if sc.get("bg")]
    beats = None
    if film:
        starts = [float(sc.get("start") or 0) for sc in film.get("scenes") or []]
        beats = [round(b - a, 2) for a, b in zip(starts, starts[1:])]
    return {
        "date": date.today().isoformat(),
        "id": str(spec.get("id") or ""),
        "format": str((plan or {}).get("format") or spec.get("format") or ""),
        "theme": str(spec.get("theme") or "broadcast"),
        "scene_types": types,
        "treatments": treats,
        "variants": variants,
        "grounds": grounds,
        "backgrounds": bgs,
        "music": bool(spec.get("music")),
        "transitions": {str(k): str(v) for k, v in ((spec.get("transition") or {}).get("per") or {}).items()},
        "mean_shot": round(sum(beats) / len(beats), 2) if beats else None,
        "sections": len(scenes),
    }


def _positional_match(a: list[str], b: list[str]) -> float:
    """Share of positions where the two sequences agree, over the shorter length."""
    n = min(len(a), len(b))
    if not n:
        return 0.0
    return sum(1 for i in range(n) if a[i] == b[i]) / n


def compare(now: dict, history: dict | None = None) -> tuple[float, list[str]]:
    """How close is this film to the recent ones? (0 = unrelated, 1 = the same film)."""
    hist = (history or load()).get("films", [])[-LIMIT:]
    if not hist:
        return 0.0, ["no earlier films in the ledger"]

    reasons: list[str] = []
    worst = 0.0
    for prev in hist:
        age = len(hist) - hist.index(prev)
        weight = 1.0 if age == 1 else 0.75 if age == 2 else 0.55
        score = 0.0
        if prev.get("format") and prev.get("format") == now.get("format"):
            score += 0.22
            reasons.append(f"same format as {prev.get('id') or prev.get('date')} ({now.get('format')})")
        if prev.get("theme") == now.get("theme"):
            score += 0.12
            reasons.append(f"same theme ({now.get('theme')})")
        seq = _positional_match(list(prev.get("scene_types") or []), list(now.get("scene_types") or []))
        if seq >= 0.7:
            score += 0.3 * seq
            reasons.append(f"scene sequence {seq:.0%} positional match")
        tr = _jaccard(set(prev.get("treatments") or []), set(now.get("treatments") or []))
        if tr >= 0.8:
            score += 0.14
            reasons.append(f"treatment mix {tr:.0%} the same")
        va = _jaccard(set(prev.get("variants") or []), set(now.get("variants") or []))
        if va >= 0.8:
            score += 0.14
            reasons.append(f"arrangements {va:.0%} the same")
        bg = _jaccard(set(prev.get("backgrounds") or []), set(now.get("backgrounds") or []))
        if bg >= 0.4:
            score += 0.18 * bg
            reasons.append(f"{bg:.0%} of the photographs reused")
        worst = max(worst, score * weight)
    return round(min(worst, 1.0), 3), reasons[:8]


def cmd_compare(args) -> int:
    project = Path(args.project).expanduser()
    spec = paths.load(project, "spec", None)
    if not spec:
        print(f"history: no spec in {project}", file=sys.stderr)
        return 2
    fp = fingerprint(spec, paths.load(project, "film", None), paths.load(project, "plan", None))
    score, reasons = compare(fp)
    verdict = "FAIL" if score >= FAIL_AT else "WARN" if score >= WARN_AT else "PASS"
    print(f"history compare: {verdict}  similarity {score:.2f} (fail at {FAIL_AT}, warn at {WARN_AT})")
    for r in reasons:
        print(f"  - {r}")
    return 1 if verdict == "FAIL" else 0


def cmd_record(args) -> int:
    project = Path(args.project).expanduser()
    spec = paths.load(project, "spec", None)
    if not spec:
        print(f"history: no spec in {project}", file=sys.stderr)
        return 2
    fp = fingerprint(spec, paths.load(project, "film", None), paths.load(project, "plan", None))
    fp["project"] = str(project)
    data = load()
    if args.replace:
        data["films"] = [f for f in data["films"] if f.get("id") != fp.get("id") or not fp.get("id")]
    data["films"].append(fp)
    dest = library_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"history: recorded {fp.get('id') or fp['date']} ({fp['format'] or 'no format'}, {len(fp['scene_types'])} scenes)"
          f" -> {dest}  [{len(data['films'])} films]")
    return 0


def cmd_show(args) -> int:
    data = load()
    films = data.get("films", [])
    if not films:
        print(f"history: empty ({library_path()})")
        return 0
    print(f"{len(films)} film(s) in {library_path()}")
    for f in films[-args.limit:]:
        print(f"  {f.get('date')}  {str(f.get('id') or ''):<22} {str(f.get('format') or '-'):<13} "
              f"{str(f.get('theme') or '-'):<10} {len(f.get('scene_types') or [])} scenes  "
              f"music {'yes' if f.get('music') else 'no'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="history.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, help_text in (("compare", "score this film against the last few"),
                            ("record", "append this film to the ledger")):
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--project", default=".")
        if name == "record":
            p.add_argument("--replace", action="store_true", help="drop an earlier entry with the same id")
    p_show = sub.add_parser("show", help="list the ledger")
    p_show.add_argument("--limit", type=int, default=10)
    args = ap.parse_args()
    return {"compare": cmd_compare, "record": cmd_record, "show": cmd_show}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())

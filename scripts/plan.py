"""Write the plan before the spec: what shape this story is, and how it differs from the last one.

    python scripts/formats.py                                  # the shelf
    python scripts/formats.py timeline                         # one format in detail
    python scripts/plan.py new --project . --format timeline \
        --thesis "the rally was priced for a Fed that did not arrive" \
        --different-from "last film was a chart wall; this one is chronological"
    python scripts/plan.py check --project .

`plan.json` (role `plan`) is the running order. It is written before `spec.json`, and every
scene in the spec carries the `role` of the plan section it fills. `qc.py` fails a film whose
scenes do not follow its plan, which is what stops the 13-beat skeleton from coming back.

Why a separate step: the spec asks "what is on this beat". The plan asks "why is this beat
here at all" and "how is this film not the last one". Those are different questions and the
second one was never asked.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import formats
import paths

REQUIRED = ("format", "thesis", "different_from_last", "beats")


def _blank(fmt: formats.Format, thesis: str, different: str, hero: str) -> dict:
    return {
        "format": fmt.name,
        "thesis": thesis,
        "hero_image": hero,
        "different_from_last": different,
        "made": date.today().isoformat(),
        "beats": [
            {"role": s.role, "label": s.label, "words": s.words, "beat": ""}
            for s in fmt.sections
        ],
    }


def cmd_new(args) -> int:
    project = Path(args.project).expanduser()
    fmt = formats.get(args.format)
    if not fmt:
        print(f"plan: unknown format '{args.format}' (have: {', '.join(formats.names())})", file=sys.stderr)
        return 2
    if not args.thesis.strip():
        print("plan: --thesis is required; one sentence a person could argue with", file=sys.stderr)
        return 2
    if not args.different.strip():
        print("plan: --different-from is required; name the thing this film does that the last one did not",
              file=sys.stderr)
        return 2

    dest = paths.out(project, "plan")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not args.force:
        print(f"plan: {dest} exists (use --force to replace, or 'plan.py check' to validate it)", file=sys.stderr)
        return 2
    data = _blank(fmt, args.thesis.strip(), args.different.strip(), args.hero.strip())
    dest.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"plan: {fmt.name} — {fmt.label}, {len(fmt.sections)} sections, ~{fmt.total_words} words -> {dest}")
    print(formats.describe(fmt.name))
    print("\nnext: write spec.json with one scene per section, each carrying its role:")
    print("  " + " -> ".join(formats.roles_of(fmt.name)))
    return 0


def check(project: Path, spec: dict | None = None) -> list[str]:
    """Problems with the plan itself, and with the spec's agreement to it. [] means fine."""
    plan = paths.load(project, "plan", None)
    if not plan:
        return ["no plan.json: write one with scripts/plan.py new (a film with no stated shape "
                "falls back to whatever the last film did)"]
    problems = [f"plan.{k} is missing or empty" for k in REQUIRED if not plan.get(k)]
    fmt = formats.get(str(plan.get("format")))
    if not fmt:
        problems.append(f"plan.format '{plan.get('format')}' is not on the shelf (have: {', '.join(formats.names())})")
        return problems
    beats = plan.get("beats") or []
    roles = [str(b.get("role")) for b in beats]
    want = formats.roles_of(fmt.name)
    if roles != want:
        problems.append(f"plan.beats does not follow the {fmt.name} order: got {roles}, expected {want}")
    if spec is not None:
        scenes = spec.get("scenes") or []
        actual = [str(sc.get("role") or "") for sc in scenes]
        if any(not r for r in actual):
            missing = [sc.get("beat") for sc in scenes if not sc.get("role")]
            problems.append(f"{len(missing)} scene(s) carry no role: {missing[:6]}")
        elif actual != roles:
            problems.append(f"scenes do not follow the plan: got {actual}, expected {roles}")
    return problems


def cmd_check(args) -> int:
    project = Path(args.project).expanduser()
    spec = paths.load(project, "spec", None)
    problems = check(project, spec)
    plan = paths.load(project, "plan", {}) or {}
    print(f"plan check: {project}")
    print(f"  format {plan.get('format', '?')}  ·  {len(plan.get('beats') or [])} sections  ·  "
          f"thesis {str(plan.get('thesis', ''))[:60]!r}")
    if not problems:
        print("  ok: the plan is complete and the scenes follow it")
        return 0
    for p in problems:
        print(f"  FAIL  {p}")
    return 1


def main() -> int:
    ap = argparse.ArgumentParser(prog="plan.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_new = sub.add_parser("new", help="write plan.json from a format")
    p_new.add_argument("--project", default=".")
    p_new.add_argument("--format", default=formats.DEFAULT)
    p_new.add_argument("--thesis", default="")
    p_new.add_argument("--different-from", dest="different", default="")
    p_new.add_argument("--hero", default="")
    p_new.add_argument("--force", action="store_true")
    p_chk = sub.add_parser("check", help="validate plan.json and the spec's agreement to it")
    p_chk.add_argument("--project", default=".")
    args = ap.parse_args()
    return cmd_new(args) if args.cmd == "new" else cmd_check(args)


if __name__ == "__main__":
    sys.exit(main())

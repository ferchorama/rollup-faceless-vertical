#!/usr/bin/env python3
"""
timings.py — where the wall-clock actually goes, per stage, on this machine.

A pipeline is optimised by measuring it, not by reading it. This records each
stage's duration into `timings.json` next to the project so a later run can compare,
and prints the share of the total.

Stages it times (all optional, run what exists):
  transcribe  npx hyperframes transcribe
  check       npx hyperframes check
  snapshot    npx hyperframes snapshot
  render      npx hyperframes render
  finish      concat + final encode (ffmpeg)
  qc          python qc.py all

Usage
  python scripts/timings.py --project DIR --video FILE [--append]
"""
from __future__ import annotations
import tooling
tooling.activate()

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ENV = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1",
           HYPERFRAMES_SKIP_SKILLS="1", HYPERFRAMES_NO_UPDATE_CHECK="1")
HF = " ".join('"' + c + '"' if " " in c else c for c in tooling.hyperframes_cmd())


def run(cmd: str, cwd: Path) -> tuple[float, int]:
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=str(cwd), shell=True, env=ENV,
                       capture_output=True, text=True, errors="replace")
    return time.perf_counter() - t0, p.returncode


def main() -> int:
    ap = argparse.ArgumentParser(prog="timings.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--video", default=None)
    ap.add_argument("--stages", default="check,snapshot,qc",
                    help="comma list: check,snapshot,render,finish,qc,transcribe")
    ap.add_argument("--append", action="store_true")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    want = [s.strip() for s in args.stages.split(",") if s.strip()]
    rows = []

    if "check" in want:
        d, rc = run(f"{HF} check --json --no-cache", project)
        rows.append(("check", d, rc, "lint+runtime+layout+contrast+craft+audio"))
    if "snapshot" in want:
        d, rc = run(f"{HF} snapshot --at 0,10,30,60 --keep -o qc/timing-shots", project)
        rows.append(("snapshot", d, rc, "4 decoded stills"))
    if "render" in want:
        d, rc = run(f"{HF} render --quality delivery -o out/timed.mp4", project)
        rows.append(("render", d, rc, "full film, delivery quality"))
    if "qc" in want and args.video:
        qc = Path(__file__).parent / "qc.py"
        d, rc = run(f'"{sys.executable}" "{qc}" all --project "{project}" --video "{args.video}"',
                    project)
        rows.append(("qc", d, rc, "4 stages, 29 checks"))
    if "transcribe" in want:
        d, rc = run(f"{HF} transcribe assets/vo.mp3 --model small.en --json", project)
        rows.append(("transcribe", d, rc, "77s audio, small.en on CPU"))

    total = sum(r[1] for r in rows) or 1.0
    print(f"\n{'stage':12} {'seconds':>8} {'share':>7}  note")
    for name, d, rc, note in rows:
        print(f"{name:12} {d:8.1f} {100*d/total:6.1f}%  {note}{'' if rc == 0 else f'  (exit {rc})'}")
    print(f"{'TOTAL':12} {total:8.1f}")

    dest = project / "qc" / "timings.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    history = []
    if args.append and dest.exists():
        history = json.loads(dest.read_text(encoding="utf-8")).get("history", [])
    history.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "stages": {n: round(d, 2) for n, d, _, _ in rows},
                    "total": round(total, 2)})
    dest.write_text(json.dumps({"history": history}, indent=2) + "\n", encoding="utf-8")
    print(f"recorded: {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

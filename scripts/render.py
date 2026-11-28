#!/usr/bin/env python3
"""
render.py - the render wrapper: Remotion render (--gl=angle, concurrency) + the yuv420p CRF re-encode.

  python scripts/render.py --project DIR [--out renders/master.mp4] [--draft] [--concurrency N] [--chunk-seconds 30]

1. remotion render Film  --props film.json --public-dir public  --codec h264 --crf 18 --gl=angle
2. ffmpeg re-encode to tv-range yuv420p, CRF 21, maxrate 14M, +faststart (grain makes the raw render ~3x larger)
--chunk-seconds splits a long encode into parts and concats them (use it if one render dies).
"""
from __future__ import annotations
import tooling
tooling.activate()
import argparse, json, os, subprocess, sys, time
from pathlib import Path

import paths


def run(cmd, cwd=None):
    print("run:", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd)
    if r.returncode:
        raise SystemExit(f"render: command failed ({r.returncode})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--out", default="renders/master.mp4")
    ap.add_argument("--draft", action="store_true", help="CRF 28, scale 0.5, for a look before the real render")
    ap.add_argument("--concurrency", type=int, default=0)
    ap.add_argument("--chunk-seconds", type=float, default=0)
    ap.add_argument("--keep-raw", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    film_path = paths.p(proj, "film")
    film = json.loads(film_path.read_text(encoding="utf-8"))
    out = (proj / a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_name(out.stem + ".raw.mp4")
    conc = a.concurrency or max(2, min(8, (os.cpu_count() or 4) // 2))
    entry = tooling.remotion_dir() / "src" / "index.ts"
    base = [*tooling.remotion_cmd(), "render", entry, "Film"]
    common = ["--props", film_path, "--public-dir", film_path.parent / "public", "--codec=h264",
              f"--crf={28 if a.draft else 18}", "--pixel-format=yuv420p", "--audio-codec=aac",
              f"--concurrency={conc}", "--gl=angle", "--image-format=jpeg"]
    if a.draft:
        common.append("--scale=0.5")
    t0 = time.time()
    total_f = int(round(film["total"] * film["fps"]))
    if a.chunk_seconds > 0:
        step = int(a.chunk_seconds * film["fps"])
        parts = []
        for i, f0 in enumerate(range(0, total_f, step)):
            p = out.with_name(f"{out.stem}.part{i}.mp4")
            run([*base, p, *common, f"--frames={f0}-{min(total_f, f0 + step) - 1}"], cwd=tooling.remotion_dir())
            parts.append(p)
        lst = out.with_name("parts.txt")
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
        run([tooling.ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
        for p in parts:
            p.unlink()
        lst.unlink()
    else:
        run([*base, raw, *common], cwd=tooling.remotion_dir())
    t1 = time.time()
    run([tooling.ffmpeg(), "-y", "-loglevel", "error", "-i", raw, "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-crf", "28" if a.draft else "21", "-preset", "medium" if a.draft else "slow",
         "-maxrate", "14M", "-bufsize", "28M", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-c:a", "copy", "-movflags", "+faststart", out])
    if not a.keep_raw:
        raw.unlink()
    print(f"render: {out} ({out.stat().st_size / 1e6:.0f} MB) remotion {t1 - t0:.0f}s, re-encode {time.time() - t1:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())

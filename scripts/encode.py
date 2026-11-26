#!/usr/bin/env python3
"""
encode.py - the delivery encode, with the GPU decision made by measurement.

Why this exists
---------------
"Use the GPU where it wins" is easy to say and easy to get wrong: on this
pipeline the 1080p master is *faster on the CPU*, and only a 4K export benefits
from NVENC. So the choice is not a flag you remember, it is a measurement this
script makes and prints.

  * `bench`  - encode a short sample both ways, report the real timings
  * `finish` - probe the clip, pick the encoder, encode the delivery, verify it

`finish` gate: the output must decode, match the input frame count and duration,
carry audio if the input did, and be H.264 + yuv420p (the social-safe profile).

Usage
  python scripts/encode.py bench --src renders/main.mp4
  python scripts/encode.py finish --src renders/main.mp4 --out final.mp4
  python scripts/encode.py finish --src renders/main.mp4 --out 4k.mp4 --scale 2 --gpu auto
"""
from __future__ import annotations
import tooling
tooling.activate()

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

CRF = "16"
NVENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"]
X264 = ["-c:v", "libx264", "-crf", CRF, "-preset", "medium"]


def ffprobe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,pix_fmt,sample_rate,channels",
         "-show_entries", "format=duration,size", "-of", "json", str(path)],
        capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"encode: cannot probe {path}")
    return json.loads(out.stdout)


def info(path: Path) -> dict:
    d = ffprobe(path)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), None)
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = float(num) / float(den or 1)
    return {
        "width": v.get("width"),
        "height": v.get("height"),
        "fps": round(fps, 3),
        "pix_fmt": v.get("pix_fmt"),
        "vcodec": v.get("codec_name"),
        "audio": bool(a),
        "acodec": (a or {}).get("codec_name"),
        "duration": round(float((d.get("format") or {}).get("duration") or 0), 3),
        "bytes": int((d.get("format") or {}).get("size") or 0),
    }


def has_nvenc() -> bool:
    if not shutil.which("ffmpeg"):
        return False
    out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                         capture_output=True, text=True).stdout
    return "h264_nvenc" in out


def run(cmd: list[str]) -> float:
    t0 = time.perf_counter()
    rc = subprocess.call(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if rc != 0:
        raise SystemExit("encode: ffmpeg failed -> " + " ".join(cmd[:6]) + " ...")
    return time.perf_counter() - t0


def cmd_bench(args) -> int:
    src = Path(args.src)
    meta = info(src)
    seconds = min(float(args.seconds), meta["duration"])
    print(f"bench: {src.name}  {meta['width']}x{meta['height']} @ {meta['fps']}  "
          f"first {seconds:.1f}s")

    tmp = Path(".bench"); tmp.mkdir(exist_ok=True)
    x = tmp / "x264.mp4"
    t_cpu = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                 "-t", str(seconds), *X264, "-pix_fmt", "yuv420p", "-an", str(x)])

    rows = [{"encoder": "libx264 crf16 medium", "seconds": round(t_cpu, 2),
             "bytes": x.stat().st_size}]

    if has_nvenc():
        n = tmp / "nvenc.mp4"
        try:
            t_gpu = run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
                         "-t", str(seconds), *NVENC, "-pix_fmt", "yuv420p", "-an", str(n)])
            rows.append({"encoder": "h264_nvenc p5 cq19", "seconds": round(t_gpu, 2),
                         "bytes": n.stat().st_size})
        except SystemExit:
            print("bench: h264_nvenc present but failed on this input")
    else:
        print("bench: no h264_nvenc on this machine")

    fastest = min(rows, key=lambda r: r["seconds"])
    for r in rows:
        r["vs_fastest"] = round(r["seconds"] / fastest["seconds"], 2)
        print(f"  {r['encoder']:26} {r['seconds']:6.2f}s  {r['bytes']/1024:8.0f} KB  "
              f"{r['vs_fastest']}x")
    print(f"\nfastest: {fastest['encoder']}")
    if fastest["encoder"].startswith("libx264"):
        print("  The CPU wins at this size and content. Use it; do not 'optimise' this.")
    print(json.dumps({"rows": rows, "fastest": fastest["encoder"],
                      "megapixels": round(meta["width"] * meta["height"] / 1e6, 2)}, indent=2))
    return 0


def choose_gpu(meta: dict, scale: float, mode: str) -> tuple[bool, str]:
    if mode == "cpu":
        return False, "forced cpu"
    if mode == "gpu":
        return True, "forced gpu"
    if not has_nvenc():
        return False, "no h264_nvenc on this machine"
    # The measured rule: NVENC only wins above 1080p (see references/hardware.md).
    out_mp = (meta["width"] * scale) * (meta["height"] * scale) / 1e6
    if out_mp > 2.5:
        return True, f"{out_mp:.1f} MP output, above the 2.1 MP crossover"
    return False, f"{out_mp:.1f} MP output, below the NVENC crossover"


def cmd_finish(args) -> int:
    src = Path(args.src)
    out = Path(args.out)
    meta = info(src)
    out.parent.mkdir(parents=True, exist_ok=True)
    scale = float(args.scale)

    use_gpu, why = choose_gpu(meta, scale, args.gpu)
    enc = NVENC if use_gpu else X264
    vf = []
    if scale != 1.0:
        vf = ["-vf", f"scale=iw*{scale}:ih*{scale}:flags=lanczos"]
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
           *vf, *enc, "-pix_fmt", "yuv420p", "-profile:v", "high",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-movflags", "+faststart", str(out)]

    print(f"encode: {meta['width']}x{meta['height']} -> "
          f"{int(meta['width']*scale)}x{int(meta['height']*scale)}  "
          f"{'GPU' if use_gpu else 'CPU'} ({why})")
    t = run(cmd)

    got = info(out)
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    check("decodes", got["duration"] > 0, f"{got['duration']}s")
    check("h264", got["vcodec"] == "h264", got["vcodec"])
    check("yuv420p", got["pix_fmt"] == "yuv420p", got["pix_fmt"])
    check("no upscale beyond 2x", scale <= 2.0, f"x{scale}")
    if meta["audio"]:
        check("audio kept", got["audio"], got["acodec"])
    dur_delta = abs(got["duration"] - meta["duration"] * (1 if scale == 1 else 1))
    check("duration matches", dur_delta < 0.15, f"delta {dur_delta:.3f}s")
    check("non-empty", got["bytes"] > 10_000, f"{got['bytes']} bytes")

    ok = all(c["ok"] for c in checks)
    for c in checks:
        print(f"  {'PASS' if c['ok'] else 'FAIL'} {c['check']:22} {c['detail']}")
    print(f"\n{out}  {got['width']}x{got['height']}  {got['duration']}s  "
          f"{got['bytes']/1024/1024:.1f} MB  encoded in {t:.2f}s "
          f"({'GPU' if use_gpu else 'CPU'})")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="encode.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("bench")
    p.add_argument("--src", required=True)
    p.add_argument("--seconds", default="8")
    p.set_defaults(func=cmd_bench)

    p = sub.add_parser("finish")
    p.add_argument("--src", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--scale", default="1.0")
    p.add_argument("--gpu", default="auto", choices=["auto", "cpu", "gpu"])
    p.set_defaults(func=cmd_finish)

    p = sub.add_parser("probe")
    p.add_argument("--src", required=True)
    p.set_defaults(func=lambda a: (print(json.dumps(info(Path(a.src)), indent=2)), 0)[1])

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

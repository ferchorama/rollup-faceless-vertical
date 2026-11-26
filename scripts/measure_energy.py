#!/usr/bin/env python3
"""
measure_energy.py - is the frame actually moving, and is there colour in it?

Two numbers per second of the delivered file:

  motion  mean absolute pixel difference between consecutive frames, normalised
  colour  share of pixels that are neither near-black nor near-grey

A short that scores low on both is a slideshow, however good the stills look. This
is the objective version of "it is not engaging", and it is how the austere first cut
was caught: motion 0.15, colour 1.5%, 76 of 77 seconds effectively still.

Calibration (1080x1920, 30 fps):
  dense synthetic test pattern   motion 2.8   colour 99%
  terminal theme                 motion 1.8   colour 4.1%
  poster theme                   motion 1.7   colour 7.1%
  broadcast theme                motion 1.6   colour 2.8%
  austere cut (rejected)         motion 0.15  colour 1.5%

Targets: motion mean above ~1.4, and no run longer than about a second with nothing
changing. Colour is a design choice, but under ~2% the film reads as grey.

Usage
  python scripts/measure_energy.py path/to/master.mp4
"""
import tooling
tooling.activate()

import json
import subprocess
import sys

VIDEO = sys.argv[1] if len(sys.argv) > 1 else "renders/master.mp4"
W, H, FPS = 108, 192, 30

cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", VIDEO,
       "-vf", f"fps={FPS},scale={W}:{H},format=rgb24",
       "-f", "rawvideo", "-"]
p = subprocess.run(cmd, capture_output=True)
buf = p.stdout
frame_size = W * H * 3
n = len(buf) // frame_size
frames = [buf[i * frame_size:(i + 1) * frame_size] for i in range(n)]

def mean_diff(a, b):
    tot = 0
    for i in range(0, len(a), 97):
        tot += abs(a[i] - b[i])
    return tot / (len(a) // 97 + 1)

def colour_share(f):
    hits = 0
    total = 0
    for i in range(0, len(f), 3 * 61):
        r, g, b = f[i], f[i + 1], f[i + 2]
        total += 1
        mx, mn = max(r, g, b), min(r, g, b)
        if mx > 60 and (mx - mn) > 40:
            hits += 1
    return hits / max(total, 1)

secs = n // FPS
rows = []
for s in range(secs):
    i0, i1 = s * FPS, min((s + 1) * FPS, n)
    m = sum(mean_diff(frames[j], frames[j - 1]) for j in range(max(i0 + 1, 1), i1)) / max(i1 - i0 - 1, 1)
    c = sum(colour_share(frames[j]) for j in range(i0, i1, 5)) / max(len(range(i0, i1, 5)), 1)
    rows.append((s, round(m, 2), round(c * 100, 1)))

print(f"{'sec':>4} {'motion':>7} {'colour%':>8}  bar")
for s, m, c in rows:
    bar = "#" * min(int(m * 4), 40)
    print(f"{s:4} {m:7.2f} {c:8.1f}  {bar}")

motion = [m for _, m, _ in rows]
colour = [c for _, _, c in rows]
print()
print(f"motion   mean {sum(motion)/len(motion):.2f}  max {max(motion):.2f}")
print(f"still    <1.0 {sum(1 for m in motion if m < 1.0)}/{len(motion)} seconds"
      f"   <0.5 {sum(1 for m in motion if m < 0.5)}/{len(motion)} seconds")
print(f"colour   mean {sum(colour)/len(colour):.1f}%  max {max(colour):.1f}%")
print(f"frames   {n}  ({n/FPS:.1f}s)")

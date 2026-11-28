"""Measure the voice, so the picture can move with it.

    python scripts/audio_analysis.py --audio assets/vo.mp3 --out . [--fps 30]

Writes `audio-envelope.json` (role `energy`): a per-frame loudness curve and the onsets
where a word or beat lands. `build_film.py` copies it into `film.json`, and the Remotion
side reads it through `remotion/src/lib/audio.ts`.

Why: the voice is already the clock for *timing*. This makes it the source of *motion* too
— the camera breathes with the loudness, decoration glows on the stressed syllable, the
music ducks under the speech. Without it, every scene has the same energy no matter what is
being said, which is half of why two films feel identical.

Decoding goes through ffmpeg to mono f32 PCM, so no audio codec library is needed. Only
numpy is required (already a dependency through soundfile).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

import paths
import tooling

SR = 22050          # analysis rate; plenty for an envelope and onsets
N_FFT = 1024
HOP_ONSETS = 256    # ~11.6 ms, finer than a frame
MIN_GAP = 0.12      # two onsets closer than this are one event


def decode(path: Path) -> np.ndarray:
    """Mono float32 at SR, decoded by ffmpeg (no codec library in Python)."""
    cmd = [tooling.ffmpeg(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
           "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"audio_analysis: ffmpeg could not decode {path}\n{r.stderr.decode('utf-8', 'replace')[-400:]}")
    return np.frombuffer(r.stdout, dtype=np.float32).astype(np.float64)


def rms_envelope(x: np.ndarray, fps: float) -> np.ndarray:
    """Root-mean-square per video frame, one window per frame with 50% overlap."""
    hop = SR / fps
    win = int(hop * 2)
    n = int(np.floor(len(x) / hop))
    out = np.zeros(n, dtype=np.float64)
    for i in range(n):
        a = int(i * hop)
        b = min(a + win, len(x))
        if b <= a:
            continue
        seg = x[a:b]
        out[i] = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
    return out


def onsets(x: np.ndarray) -> list[dict]:
    """Spectral-flux onsets with a median filter, so a steady narrator gives few hits."""
    if len(x) < N_FFT * 2:
        return []
    frames = 1 + (len(x) - N_FFT) // HOP_ONSETS
    window = np.hanning(N_FFT)
    mags = np.empty((frames, N_FFT // 2 + 1), dtype=np.float32)
    for i in range(frames):
        seg = x[i * HOP_ONSETS: i * HOP_ONSETS + N_FFT] * window
        mags[i] = np.abs(np.fft.rfft(seg))
    # half-wave rectified flux, log-compressed so quiet consonants still register
    flux = np.zeros(frames, dtype=np.float64)
    flux[1:] = np.maximum(0.0, np.diff(np.log1p(mags * 10.0), axis=0)).sum(axis=1)
    if not flux.any():
        return []
    # a moving median removes the slow drift of a sustained vowel
    k = 15
    med = np.array([np.median(flux[max(0, i - k): i + k + 1]) for i in range(frames)])
    peak = flux - med
    thresh = np.median(peak) + 2.5 * np.std(peak)
    times = np.arange(frames) * HOP_ONSETS / SR
    out: list[dict] = []
    last = -1e9
    for i in range(1, frames - 1):
        if peak[i] >= thresh and peak[i] >= peak[i - 1] and peak[i] >= peak[i + 1]:
            t = float(times[i])
            if t - last < MIN_GAP:
                continue
            last = t
            out.append({"t": round(t, 3), "strength": round(float(min(peak[i] / (thresh or 1), 3.0)), 3)})
    return out


def analyze(audio: Path, fps: float, max_onsets: int = 400) -> dict:
    x = decode(audio)
    duration = len(x) / SR
    env = rms_envelope(x, fps)
    peak = float(env.max()) if len(env) else 0.0
    norm = env / peak if peak > 1e-9 else env
    # a 3-frame smoother for anything that should not jitter (camera, glow)
    smooth = np.convolve(norm, np.ones(3) / 3, mode="same") if len(norm) >= 3 else norm
    ons = onsets(x)[:max_onsets]
    return {
        "source": audio.name,
        "fps": fps,
        "duration": round(duration, 3),
        "frames": int(len(norm)),
        "rms": [round(float(v), 4) for v in norm],
        "smooth": [round(float(v), 4) for v in smooth],
        "onsets": ons,
        "stats": {
            "peak": round(peak, 5),
            "mean": round(float(norm.mean()) if len(norm) else 0.0, 4),
            "std": round(float(norm.std()) if len(norm) else 0.0, 4),
            "onsets": len(ons),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(prog="audio_analysis.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", default=None, help="the voice (default: the project's voice role)")
    ap.add_argument("--project", default=".", help="the project folder")
    ap.add_argument("--out", default=None, help="where to write (default: the project)")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--music", default=None, help="also measure the music bed (optional)")
    args = ap.parse_args()

    project = Path(args.project).expanduser()
    audio = Path(args.audio).expanduser() if args.audio else paths.p(project, "voice")
    if not audio.is_file():
        print(f"audio_analysis: no voiceover at {audio}", file=sys.stderr)
        return 2

    data = analyze(audio, args.fps)
    out = Path(args.out).expanduser() if args.out else project
    dest = paths.out(out, "energy")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")

    st = data["stats"]
    print(f"audio_analysis: {data['duration']:.2f}s, {data['frames']} frames @ {args.fps:g}fps")
    print(f"  loudness  peak {st['peak']:.3f}  mean {st['mean']:.3f}  std {st['std']:.3f}")
    print(f"  onsets    {st['onsets']}  first {[o['t'] for o in data['onsets'][:5]]}")
    print(f"  -> {dest}")
    if st["std"] < 0.02:
        print("  WARN the envelope barely moves; the film cannot react to a flat read")
    return 0


if __name__ == "__main__":
    sys.exit(main())

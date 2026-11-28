#!/usr/bin/env python3
"""
audio_prep.py — conform every audio asset to the render's format, once.

Why: the renderer conforms each audio source at render time. An mp3 VO at 44.1 kHz
mono plus raw library WAVs cost 32.3 s of a 90 s render (measured). Pre-conforming
the same files to 48 kHz stereo PCM dropped that stage to 7.6 s.

The mp3 stays the source of truth; the WAV is a build artefact.

Usage
  python scripts/audio_prep.py --project DIR
  python scripts/audio_prep.py --project DIR --dry-run

It rewrites `spec.json`'s `vo` to the conformed file and prints what changed. Sound
effects are conformed in place only if they are not already 48 kHz stereo PCM.
"""
from __future__ import annotations
import tooling
import paths
tooling.activate()

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

TARGET = {"rate": 48000, "channels": 2, "codec": "pcm_s16le"}


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_name,sample_rate,channels",
                        "-of", "json", str(path)],
                       capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
    except Exception:
        return {}
    s = (d.get("streams") or [{}])[0]
    return {"codec": s.get("codec_name"),
            "rate": int(s.get("sample_rate") or 0),
            "channels": s.get("channels")}


def measure_lufs(path: Path) -> tuple[float | None, float | None]:
    """Integrated loudness and true peak, measured. Never estimated."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
                        "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    I = tp = None
    for line in r.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                I = float(s.split()[1])
            except Exception:
                pass
        if s.startswith("Peak:") and "dBFS" in s:
            try:
                tp = float(s.replace("Peak:", "").replace("dBFS", "").strip().split()[-1])
            except Exception:
                pass
    return I, tp


def conform(src: Path, dst: Path, target_lufs: float | None = None,
            ceiling_tp: float = -1.5) -> tuple[bool, dict]:
    """
    Resample to 48 kHz stereo PCM, and bring the integrated loudness to `target_lufs`
    with ffmpeg's loudnorm.

    Why loudnorm and not `volume=` plus a limiter: a measured gain fixes loudness but
    pushes the true peak past -1 dBTP, and `alimiter` controls sample peaks, not
    inter-sample peaks. loudnorm solves both in one filter, and a two-pass run makes it
    accurate on a 77 s file (a single pass on short audio misses by 1-2 LU).
    """
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = dst.with_name(dst.stem + ".write.wav")
    base_in = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src)]
    out_args = ["-ar", str(TARGET["rate"]), "-ac", str(TARGET["channels"]),
                "-c:a", TARGET["codec"]]

    if target_lufs is None:
        rc = subprocess.call(base_in + out_args + [str(tmp_out)])
        if rc == 0 and tmp_out.exists():
            shutil.move(str(tmp_out), str(dst))
        ok = rc == 0 and dst.exists() and dst.stat().st_size > 1000
        return ok, {}

    # pass 1: measure with loudnorm's own analysis
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src),
                        "-af", f"loudnorm=I={target_lufs}:TP={ceiling_tp}:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    measured = {}
    if m:
        try:
            measured = json.loads(m.group(0))
        except Exception:
            measured = {}

    if measured.get("input_i") not in (None, "-inf", "inf"):
        af = (f"loudnorm=I={target_lufs}:TP={ceiling_tp}:LRA=11"
              f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
              f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
              f":offset={measured.get('target_offset', 0)}:linear=true")
    else:
        af = f"loudnorm=I={target_lufs}:TP={ceiling_tp}:LRA=11"

    rc = subprocess.call(base_in + ["-af", af] + out_args + [str(tmp_out)])
    if rc == 0 and tmp_out.exists():
        shutil.move(str(tmp_out), str(dst))
    ok = rc == 0 and dst.exists() and dst.stat().st_size > 1000

    info = {}
    if ok:
        I2, tp2 = measure_lufs(dst)
        info = {"lufs": I2, "true_peak": tp2,
                "from_lufs": float(measured["input_i"]) if measured.get("input_i") not in (None, "-inf") else None}
    return ok, info


def main() -> int:
    ap = argparse.ArgumentParser(prog="audio_prep.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--lufs", default="-15.5",
                    help="target integrated loudness for the voice; empty to skip")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    spec_path = paths.p(project, "spec")
    if not spec_path.exists():
        print("audio_prep: no film settings in", project, file=sys.stderr)
        return 1
    spec = json.loads(spec_path.read_text(encoding="utf-8"))

    changed = []

    # --- the voice ---
    vo = spec.get("vo")
    if vo:
        src = (project / vo).resolve()
        if not src.exists():
            # a previous run pointed at a conformed file that has since been deleted:
            # find the source of truth rather than declaring the project fine.
            stem = src.stem.replace("_48k", "")
            cands = [src.with_name(stem + ext) for ext in (".mp3", ".m4a", ".wav", ".flac")]
            cands += [src.with_name(stem + "_48k.wav")]
            for cand in cands:
                if cand.exists() and cand.resolve() != src:
                    src = cand
                    spec["vo"] = str(cand.relative_to(project)).replace("\\", "/")
                    vo = spec["vo"]
                    print(f"vo    note conformed file was missing; using {src.name}")
                    break
        info = probe(src) if src.exists() else {}
        fmt_ok = (info.get("rate") == TARGET["rate"]
                  and info.get("channels") == TARGET["channels"]
                  and info.get("codec") == "pcm_s16le")
        loud_ok = True
        cur_lufs = cur_tp = None
        if fmt_ok and args.lufs:
            cur_lufs, cur_tp = measure_lufs(src)
            loud_ok = (cur_lufs is not None
                       and -16.5 <= cur_lufs <= -13.5
                       and (cur_tp is None or cur_tp <= -0.9))
        already = fmt_ok and loud_ok
        if already:
            extra = f", {cur_lufs} LUFS, TP {cur_tp}" if cur_lufs is not None else ""
            print(f"vo    ok   {vo} ({info['rate']} Hz, {info['channels']}ch, PCM{extra})")
        elif fmt_ok and not loud_ok:
            print(f"vo    note {vo} is the right format but {cur_lufs} LUFS / TP {cur_tp}; re-levelling")
        elif src.exists():
            if fmt_ok:
                # already the conformed artefact: level it again only from an original
                stem = src.stem.replace("_48k", "")
                origs = [src.with_name(stem + e) for e in (".mp3", ".m4a", ".flac", ".wav")]
                origs = [o for o in origs if o.exists() and o.resolve() != src.resolve()]
                if not origs:
                    print(f"vo    WARN {vo} is {cur_lufs} LUFS and no original is next to it; "
                          f"keeping it. Put the source recording beside it to re-level.")
                    already = True
                    work = dst = None
                else:
                    work, dst = origs[0], src
                    print(f"vo    note re-levelling from the original {origs[0].name}")
            else:
                work, dst = src, src.parent / (src.stem + "_48k.wav")
            target = float(args.lufs) if args.lufs else None
            if already:
                pass
            elif args.dry_run:
                print(f"vo    WOULD conform {vo} -> {dst.name} (target {target} LUFS)")
            else:
                ok, m = conform(work, dst, target_lufs=target)
                if ok and m.get("lufs") is not None and not (-16.5 <= m["lufs"] <= -13.5):
                    print(f"vo    WARN loudness {m['lufs']} LUFS is outside -16.5..-13.5")
                if ok and m.get("true_peak") is not None and m["true_peak"] > -0.9:
                    print(f"vo    WARN true peak {m['true_peak']} dBTP exceeds -0.9")
                if ok:
                    spec["vo"] = str(dst.relative_to(project)).replace("\\", "/")
                    changed.append(("vo", vo, spec["vo"], info))
                    note = ""
                    if "gain_db" in m:
                        note = (f"  {m['from_lufs']} -> {m['lufs']} LUFS "
                                f"({m['gain_db']:+.1f} dB), TP {m['true_peak']} dBFS")
                    print(f"vo    done {vo} -> {spec['vo']}{note}")
                else:
                    print(f"vo    FAIL could not conform {vo}", file=sys.stderr)
                    return 1

    # --- the effects ---
    sfx = spec.get("sfx", [])
    for i, s in enumerate(sfx):
        p = (project / s["src"]).resolve()
        if not p.exists():
            continue
        info = probe(p)
        ok = (info.get("rate") == TARGET["rate"]
              and info.get("channels") == TARGET["channels"]
              and info.get("codec") == "pcm_s16le")
        if ok:
            continue
        dst = p.with_name(p.stem + "_48k.wav")
        if args.dry_run:
            print(f"sfx   WOULD conform {s['src']}")
            continue
        if conform(p, dst)[0]:
            sfx[i]["src"] = str(dst.relative_to(project)).replace("\\", "/")
            changed.append(("sfx", s["src"], sfx[i]["src"], info))
            print(f"sfx   done {s['src']} -> {sfx[i]['src']}")
    spec["sfx"] = sfx

    if changed and not args.dry_run:
        spec_path.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        print(f"\nupdated {spec_path} ({len(changed)} assets)")
        print("re-run scenes.py so index.html picks up the new paths")
    elif not changed:
        print("\nnothing to do: every audio asset is already 48 kHz stereo PCM")
    return 0


if __name__ == "__main__":
    sys.exit(main())

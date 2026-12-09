#!/usr/bin/env python3
"""
sfx.py - the persistent sound-effects library (real recordings only).

One folder, every video. A sound is found once, normalised to the mix spec,
recorded with its provenance and licence, and reused by every later job.

No synthesized substitutes. If a sound is not in the library, it is not in the
film; the script says so instead of filling the gap with a generated tone. The
house rule is the same as the logo rule: a real asset with a known source, or
nothing.

Licensing
---------
Since 2026-12-08 every sound is generated offline with Earshot by scripts/earshot_sfx.py
(make assets/sfx --set faceless --match-dir <old files>). To add a sound, add a recipe to its KIT
and run make; do not download from myinstants (no licence trail). The old text follows for history:
myinstants.com was the source for this library: the show treated its sounds as
free to use. Every entry still records the exact page and filename it came from,
so one sound can be traced, replaced or removed later without re-auditing the
whole library. Non-myinstants sources record whichever licence applies:

    "free-to-use (myinstants)"   the default
    "cc0"                       public domain dedication
    "cc-by"                     attribution required, put the credit on screen
    "licensed"                  you hold a licence, say where
    "self-recorded"             you made it
    "unverified"                unknown source - do not publish

Subcommands
-----------
  list                      what the library holds, with licence state
  search <term> [-n 12]     query myinstants, print candidates + URLs
  add <key> --url/--file    download or copy in, normalise, measure, record
  resolve <key> [...]       paths, exit 1 if missing or unshippable
  verify                    re-probe every file, flag unshippable licences

Usage
  python scripts/sfx.py search boom
  python scripts/sfx.py add boom --url <url> --licence unverified
  python scripts/sfx.py resolve boom --allow-unshippable
"""
from __future__ import annotations
import tooling
tooling.activate()

import argparse
import json
import shutil
import subprocess
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "assets" / "sfx"
MANIFEST = LIB / "manifest.json"
API = "https://www.myinstants.com/api/v1/instants/"
UA = "Mozilla/5.0 (compatible; rollup-faceless-vertical/1.0)"

SHIPPABLE = {"earshot (generated)", "self-recorded", "cc0", "cc-by", "licensed", "public-domain"}
# 2026-12-08 (user): the myinstants library was replaced by Earshot renders (scripts/earshot_sfx.py).
# myinstants uploads have no licence trail, so "free-to-use (myinstants)" is no longer shippable.

# The show's policy, recorded once: myinstants sounds are treated as free to use.
# The manifest still keeps the exact page and filename, so any single sound can be
# traced and swapped later without re-auditing the whole library.
DEFAULT_LICENCE = "free-to-use (myinstants)"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load() -> dict:
    if MANIFEST.exists():
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    else:
        data = {}
    data.setdefault("library", "rollup-faceless-vertical")
    data.setdefault("version", 2)
    data.setdefault("policy", "Real recordings only. No synthesized or generated sounds.")
    data.setdefault("mix_spec", {
        "format": "wav 48 kHz stereo",
        "one_shot_peak": "-6 dBFS measured, every file the same",
        "placement": "peak lands one frame AFTER its picture",
        "level_over_bed": "3-6 dB",
        "rotation": "two or three takes of a repeated sound",
    })
    data.setdefault("sounds", {})
    return data


def save(data: dict) -> None:
    LIB.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def probe(path: Path) -> dict | None:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_name,sample_rate,channels,duration",
         "-show_entries", "format=duration,size",
         "-of", "json", str(path)],
        capture_output=True, text=True)
    if out.returncode != 0:
        return None
    try:
        d = json.loads(out.stdout)
    except Exception:
        return None
    st = (d.get("streams") or [{}])[0]
    fmt = d.get("format") or {}
    return {
        "codec": st.get("codec_name"),
        "sample_rate": int(st.get("sample_rate") or 0) or None,
        "channels": st.get("channels"),
        "duration": round(float(fmt.get("duration") or st.get("duration") or 0), 3),
        "bytes": int(fmt.get("size") or 0),
    }


def peak_dbfs(path: Path) -> float | None:
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
         "-af", "astats=metadata=1:reset=0", "-f", "null", "-"],
        capture_output=True, text=True)
    peak = None
    for line in out.stderr.splitlines():
        if "peak level db" in line.lower():
            try:
                peak = float(line.split(":")[-1].strip())
            except Exception:
                pass
    return round(peak, 2) if peak is not None else None


def normalise(src: Path, dest: Path, target_peak: float = -6.0,
              trim: bool = True) -> bool:
    """
    48 kHz stereo WAV, then a measured gain so every one-shot lands at the same
    peak. A fixed `volume=` guess is why one hit drowns a mix and the next is
    inaudible.

    trim=False keeps the original envelope: a downloaded bed or a sting with a
    designed tail must not be cut down to a transient.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    trim_chain = (
        "silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.01,"
        "areverse,silenceremove=start_periods=1:start_threshold=-55dB:start_silence=0.02,areverse,"
        if trim else ""
    )
    tmp = dest.with_suffix(".tmp.wav")
    rc = subprocess.call([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src),
        "-af", trim_chain + "anull", "-ar", "48000", "-ac", "2",
        "-c:a", "pcm_s16le", str(tmp)])
    if rc != 0 or not tmp.exists():
        return False

    peak = peak_dbfs(tmp)
    if peak is None:
        shutil.move(str(tmp), str(dest))
        return True
    gain = max(min(target_peak - peak, 30.0), -30.0)
    rc = subprocess.call([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp),
        "-af", f"volume={gain:.2f}dB,alimiter=limit=0.85",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dest)])
    tmp.unlink(missing_ok=True)
    return rc == 0 and dest.exists() and dest.stat().st_size > 1000


def api(term: str, page: int = 1) -> list[dict]:
    q = urllib.parse.urlencode({"name": term, "page": page})
    out = subprocess.run(["curl", "-sSL", "-A", UA, f"{API}?{q}"], capture_output=True)
    try:
        data = json.loads(out.stdout.decode("utf-8", "ignore"))
    except Exception:
        return []
    return data.get("results", []) or []


def cmd_search(args) -> int:
    rows = api(args.term, args.page)
    if not rows:
        print(f"sfx: no results for '{args.term}'")
        return 1
    for r in rows[: args.n]:
        print(f"{r.get('slug','?'):44} {r.get('name','')[:34]:34} {r.get('sound','')}")
    print(f"\n{len(rows)} on this page. Add one with:\n"
          f"  python scripts/sfx.py add <key> --url <sound-url> --licence unverified")
    return 0


def cmd_add(args) -> int:
    data = load()
    LIB.mkdir(parents=True, exist_ok=True)
    incoming = LIB / ".incoming"
    incoming.mkdir(exist_ok=True)
    src = Path(args.file) if args.file else incoming / f"{args.key}-raw"
    if args.url:
        rc = subprocess.call(["curl", "-sSL", "--fail", "-A", UA, "-o", str(src), args.url])
        if rc != 0 or not src.exists() or src.stat().st_size < 800:
            print(f"sfx: download failed: {args.url}", file=sys.stderr)
            return 1
    if not src.exists():
        print("sfx: give --url or --file", file=sys.stderr)
        return 1

    dest = LIB / f"{args.key}.wav"
    # A bed or a sting keeps its envelope; a one-shot is trimmed to its transient.
    if not normalise(src, dest, trim=(args.kind == "one-shot")):
        print("sfx: normalise failed (is ffmpeg on PATH?)", file=sys.stderr)
        return 1

    licence = args.licence
    shippable = licence.strip().lower() in SHIPPABLE
    info = probe(dest) or {}
    data["sounds"][args.key] = {
        "key": args.key,
        "file": str(dest.relative_to(ROOT)),
        "kind": args.kind,
        "desc": args.desc or "",
        "licence": licence,
        "shippable": shippable,
        "source": args.url or str(src),
        "added": now(),
        "audio": info,
        "peak_dbfs": peak_dbfs(dest),
    }
    save(data)
    src.unlink(missing_ok=True)
    print(f"ok  {args.key:14} {info.get('duration')}s  peak {data['sounds'][args.key]['peak_dbfs']} dBFS  "
          f"licence={licence}  shippable={shippable}")
    if not shippable:
        print("    NOTE: licence not in the shippable set. Say where it came from\n"
              "    before this ships, or find a free-to-use source.")
    return 0


def cmd_resolve(args) -> int:
    data = load()
    bad = 0
    for key in args.keys:
        e = data["sounds"].get(key)
        if not e:
            print(f"MISSING {key}", file=sys.stderr)
            bad += 1
            continue
        p = ROOT / e["file"].replace("\\", "/")
        if not p.exists():
            print(f"MISSING {key} (manifest points at {e['file']})", file=sys.stderr)
            bad += 1
            continue
        if not e.get("shippable") and not args.allow_unshippable:
            print(f"UNSHIPPABLE {key}: licence={e.get('licence')} "
                  f"(pass --allow-unshippable for a private preview)", file=sys.stderr)
            bad += 1
            continue
        print(p)
    return 1 if bad else 0


def cmd_list(args) -> int:
    data = load()
    if not data["sounds"]:
        print("sfx: library is empty ->", MANIFEST)
        return 0
    print(f"{'key':16} {'dur':>7} {'peak':>7} {'licence':20} file")
    for key in sorted(data["sounds"]):
        e = data["sounds"][key]
        flag = "" if e.get("shippable") else "   <-- NOT SHIPPABLE"
        print(f"{key:16} {str((e.get('audio') or {}).get('duration')):>7} "
              f"{str(e.get('peak_dbfs')):>7} {str(e.get('licence'))[:20]:20} "
              f"{Path(e['file']).name}{flag}")
    return 0


def cmd_verify(args) -> int:
    data = load()
    bad = 0
    for key in sorted(data["sounds"]):
        e = data["sounds"][key]
        p = ROOT / e["file"].replace("\\", "/")
        if not p.exists():
            print(f"FAIL {key}: missing {e['file']}")
            bad += 1
            continue
        info = probe(p)
        if not info or not info.get("duration"):
            print(f"FAIL {key}: unreadable")
            bad += 1
            continue
        e["audio"] = info
        e["peak_dbfs"] = peak_dbfs(p)
        state = "ok  " if e.get("shippable") else "WARN"
        print(f"{state} {key:16} {info['duration']}s peak {e['peak_dbfs']} licence={e.get('licence')}")
    save(data)
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sfx.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("search")
    p.add_argument("term")
    p.add_argument("-n", type=int, default=12)
    p.add_argument("--page", type=int, default=1)
    p.set_defaults(func=cmd_search)

    p = sub.add_parser("add")
    p.add_argument("key")
    p.add_argument("--url", default=None)
    p.add_argument("--file", default=None)
    p.add_argument("--desc", default="")
    p.add_argument("--kind", default="one-shot", choices=["one-shot", "bed", "sting"])
    p.add_argument("--licence", default=DEFAULT_LICENCE)
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("resolve")
    p.add_argument("keys", nargs="+")
    p.add_argument("--allow-unshippable", action="store_true")
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser("verify")
    p.set_defaults(func=cmd_verify)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

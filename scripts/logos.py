#!/usr/bin/env python3
"""
logos.py - the persistent logo library.

One folder, many videos. Every logo downloaded for any video lands here, is
normalised, is recorded in manifest.json with its provenance and licence, and is
reused by every later job instead of being downloaded again.

Why this exists
---------------
Per-job logo folders rot. Each job re-downloads, re-guesses the filename, and
re-derives the clear-space rules. Then a white-on-dark asset gets lost, or a
job ships a stretched wordmark because nobody remembered the aspect rule.
This library is the single source of truth: `resolve` either returns a file
that exists here, or nothing, and "nothing" means the renderer prints the text
label instead of inventing a logo.

Subcommands
-----------
  list                     what the library holds
  resolve <key> [...]      paths for keys, exit 1 when any is missing
  add <key> --file F       register a file you already have (copy + normalise)
  fetch <key> --url U      download into the library, then normalise
  verify                   re-measure every registered file
  text <key>               the fallback text label for a key

Design rules encoded here
-------------------------
* A key is a lowercase slug: nvidia, sp500, nasdaq, bitcoin, cmefedwatch.
* Variants are suffixes: `-white`, `-color`, `-mark`. `resolve` prefers the
  variant you ask for, then `-white`, then the bare key.
* SVG is preferred, PNG accepted. The manifest records which.
* `verify` measures the artwork's INK bbox (not the canvas), because padded
  PNGs with soft drop shadows otherwise sit wrong by ~20% of their height.
* Transparent files only, by preference. A mark with a solid background is the
  last choice; a dark mark that needs a light chip is second; a transparent mark
  that reads on the dark plate (the brand's own reversed/white file) is first.
  `logo_audit.mjs --write` measures this into the manifest (`transparent`,
  `dark_ink_share`, `on_dark`) and `resolve` ranks by it. Removing a solid
  background from a downloaded file is a last resort, only when the cut is clean,
  and it is recorded in the notes.
* Nothing is ever recoloured, stretched or redrawn. Only `--derived-white` may
  flatten a dark wordmark to a white silhouette, and it records that it did.

No network calls happen unless you ask for `fetch`.
"""
from __future__ import annotations
import tooling
tooling.activate()

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image
except Exception:  # Pillow is optional for list/resolve/text
    Image = None

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "logos"
MANIFEST = LIB / "manifest.json"

# A logo is someone else's trademark. It is downloaded from a real source or it is
# not used at all. This set records which provenance is acceptable, and `add` refuses
# anything that cannot name a source URL.
DOWNLOADED_PROVENANCE = ("wikimedia", "press-kit", "brand-kit", "commons",
                         "official", "supplied")

SVG_EXT = {".svg"}
RASTER_EXT = {".png", ".webp"}
PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(value: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    if not s:
        raise SystemExit("logos: a key needs at least one letter or digit")
    return s


def load() -> dict:
    if MANIFEST.exists():
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    else:
        data = {}
    data.setdefault("library", "rollup-faceless-vertical")
    data.setdefault("version", 1)
    data.setdefault("note", "Append-only. Never delete provenance; supersede instead.")
    data.setdefault("logos", {})
    return data


def save(data: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def split_key(key: str) -> tuple[str, str | None]:
    """`nvidia-white` -> ("nvidia", "white"); `nvidia` -> ("nvidia", None)."""
    parts = key.split("-")
    if len(parts) > 1 and parts[-1] in {"white", "color", "mark", "dark", "mono"}:
        return "-".join(parts[:-1]), parts[-1]
    return key, None


def entry_paths(entry: dict) -> list[Path]:
    # files are recorded relative to the skill root ("logos\\svg\\x.svg")
    return [ROOT / p.replace("\\", "/") for p in entry.get("files", [])]


def resolve_one(data: dict, key: str) -> Path | None:
    """The best file for a key. Transparency first: a mark that sits bare on the dark
    plate (transparent, light ink: `on_dark` from logo_audit.mjs) beats one that needs a
    light chip, which beats one with a solid background. Within a tier the order is the
    variant you asked for, then -white, then the bare key, then -color."""
    base, variant = split_key(key)
    wanted = []
    if variant:
        wanted.append(f"{base}-{variant}")
    else:
        wanted += [f"{base}-white", base, f"{base}-color"]
    wanted.append(base)
    found = []
    for rank, cand in enumerate(wanted):
        entry = data["logos"].get(cand)
        if not entry:
            continue
        for p in entry_paths(entry):
            if p.exists():
                tier = 0 if entry.get("on_dark") else (1 if entry.get("transparent", True) else 2)
                if variant:
                    tier = 0  # an explicit variant is honoured as asked
                found.append((tier, rank, p))
                break
    if not found:
        return None
    found.sort(key=lambda t: (t[0], t[1]))
    return found[0][2]


def transparency_note(path: Path) -> str | None:
    """Cheap local check at add/fetch time; logo_audit.mjs is the full measurement."""
    try:
        if path.suffix.lower() in SVG_EXT:
            txt = path.read_text(encoding="utf-8", errors="ignore")
            if re.search(r"<rect[^>]*width=\"100%\"[^>]*height=\"100%\"[^>]*fill=\"(?!none)", txt) or \
               re.search(r"<svg[^>]*style=\"[^\"]*background", txt):
                return "has a full-canvas background; look for the brand's transparent file"
        elif Image is not None:
            im = Image.open(path)
            if im.mode not in ("RGBA", "LA", "P") or (im.mode == "P" and "transparency" not in im.info):
                return "PNG has no alpha channel; look for a transparent PNG or the SVG"
            im = im.convert("RGBA"); w, h = im.size
            if min(im.getpixel(c)[3] for c in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]) > 200:
                return "corners are opaque (solid background); look for a transparent file"
    except Exception:
        return None
    return None


def ink_bbox(path: Path) -> dict | None:
    """Measure the real ink, alpha-weighted, ignoring transparent padding."""
    if path.suffix.lower() in SVG_EXT:
        return svg_bbox(path)
    if Image is None:
        return None
    try:
        im = Image.open(path)
    except Exception:
        return None
    im = im.convert("RGBA")
    alpha = im.getchannel("A")
    if alpha.getextrema() != (255, 255):
        box = alpha.point(lambda v: 255 if v > 8 else 0).getbbox()
    else:
        # No alpha: treat anything far from the corner pixel as ink.
        rgb = im.convert("RGB")
        bg = rgb.getpixel((0, 0))
        diff = Image.new("L", im.size, 0)
        px, dp = rgb.load(), diff.load()
        w, h = im.size
        for y in range(h):
            for x in range(w):
                r, g, b = px[x, y]
                if abs(r - bg[0]) + abs(g - bg[1]) + abs(b - bg[2]) > 24:
                    dp[x, y] = 255
        box = diff.getbbox()
    if not box:
        return None
    w, h = box[2] - box[0], box[3] - box[1]
    return {
        "ink_px": [w, h],
        "ink_offset": [box[0], box[1]],
        "canvas_px": list(im.size),
        "aspect": round(w / h, 4) if h else None,
        "padding_frac": [
            round(box[0] / im.size[0], 4),
            round(box[1] / im.size[1], 4),
            round((im.size[0] - box[2]) / im.size[0], 4),
            round((im.size[1] - box[3]) / im.size[1], 4),
        ],
    }


def svg_bbox(path: Path) -> dict | None:
    txt = path.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r'viewBox\s*=\s*["\']([^"\']+)["\']', txt)
    if not m:
        w = re.search(r'width\s*=\s*["\']([\d.]+)', txt)
        h = re.search(r'height\s*=\s*["\']([\d.]+)', txt)
        if w and h:
            return {"viewBox": [0, 0, float(w.group(1)), float(h.group(1))],
                    "aspect": round(float(w.group(1)) / float(h.group(1)), 4)}
        return None
    nums = [float(x) for x in re.split(r"[,\s]+", m.group(1).strip()) if x]
    if len(nums) != 4 or nums[3] == 0:
        return None
    return {"viewBox": nums, "aspect": round(nums[2] / nums[3], 4)}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def kind_for(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in SVG_EXT:
        return "svg"
    if ext in RASTER_EXT:
        return "png"
    return "other"


def store(data: dict, key: str, src: Path, *, source: str, licence: str,
          fallback_text: str | None, notes: str = "", derived_white: bool = False) -> dict:
    key = slug(key)
    if not src.exists():
        raise SystemExit(f"logos: {src} does not exist")
    kind = kind_for(src)
    sub = LIB / ("svg" if kind == "svg" else "png")
    sub.mkdir(parents=True, exist_ok=True)
    dest = sub / f"{key}{src.suffix.lower()}"
    if src.resolve() != dest.resolve():
        shutil.copy2(src, dest)

    entry = data["logos"].get(key, {})
    files = set(entry.get("files", []))
    files.add(str(dest.relative_to(ROOT)))
    entry.update({
        "key": key,
        "fallback_text": fallback_text or entry.get("fallback_text") or key.upper(),
        "kind": kind,
        "files": sorted(files),
        "source": source or entry.get("source", "unknown"),
        "licence": licence or entry.get("licence", "unverified"),
        "sha256": sha256(dest),
        "added": entry.get("added", now()),
    })
    if notes:
        entry["notes"] = notes
    if derived_white:
        entry["derived_white"] = True
        entry["notes"] = (entry.get("notes", "") +
                          " Derived white silhouette (flattened from the source mark).")
    metrics = ink_bbox(dest)
    if metrics:
        entry["metrics"] = metrics
    data["logos"][key] = entry
    return entry


def cmd_list(args) -> int:
    data = load()
    if not data["logos"]:
        print("logos: library is empty ->", MANIFEST)
        return 0
    print(f"{'key':22} {'kind':5} {'aspect':7} fallback / source")
    for key in sorted(data["logos"]):
        e = data["logos"][key]
        aspect = (e.get("metrics") or {}).get("aspect")
        print(f"{key:22} {e.get('kind','?'):5} {str(aspect):7} "
              f"{e.get('fallback_text','')} <- {e.get('source','?')[:56]}")
    return 0


def cmd_resolve(args) -> int:
    data = load()
    missing = []
    for key in args.keys:
        p = resolve_one(data, slug(key))
        if p:
            print(p)
        else:
            missing.append(key)
    if missing:
        print("logos: MISSING " + ", ".join(missing), file=sys.stderr)
        print("logos: use the text label for these, never a downloaded stand-in", file=sys.stderr)
        return 1
    return 0


def cmd_add(args) -> int:
    data = load()

    # The one rule that cannot bend: logos are downloaded, never created.
    src_note = (args.source or "").strip().lower()
    if not src_note:
        print("logos: refusing to register a file with no source.\n"
              "       A logo must come from the brand's press kit or Wikimedia Commons;\n"
              "       record that URL with --source so the provenance is auditable.\n"
              "       If you cannot obtain the file, render the brand's NAME in type instead.",
              file=sys.stderr)
        return 2
    if src_note.startswith(("created", "drawn", "generated", "made", "redrawn", "traced")):
        print(f"logos: refusing source '{args.source}'. A logo is downloaded, never\n"
              f"       created, drawn, traced or generated. Fetch the real mark.",
              file=sys.stderr)
        return 2

    e = store(data, args.key, Path(args.file), source=args.source,
              licence=args.licence, fallback_text=args.text,
              notes=args.notes, derived_white=args.derived_white)
    save(data)
    print(json.dumps(e, indent=2)[:800])
    return 0


def cmd_fetch(args) -> int:
    data = load()
    tmp = LIB / ".incoming"
    tmp.mkdir(parents=True, exist_ok=True)
    name = args.name or (slug(args.key) + Path(args.url.split("?")[0]).suffix.lower() or ".svg")
    dest = tmp / name
    if not args.url.lower().startswith(("http://", "https://")):
        print("logos: --url must be an http(s) URL, so the provenance is auditable",
              file=sys.stderr)
        return 2
    print(f"fetch {args.url}")
    rc = subprocess.call(["curl", "-sSL", "--fail", "-A",
                          "rollup-faceless-vertical/1.0 (logo library)",
                          "-o", str(dest), args.url])
    if rc != 0 or not dest.exists() or dest.stat().st_size < 200:
        print(f"logos: download failed for {args.key}", file=sys.stderr)
        return 1
    if dest.suffix.lower() == ".svg":
        head = dest.read_text(encoding="utf-8", errors="ignore")[:400].lower()
        if "<svg" not in head:
            print("logos: the file is not an SVG (blocked page?)", file=sys.stderr)
            return 1
    e = store(data, args.key, dest, source=args.url, licence=args.licence,
              fallback_text=args.text, notes=args.notes)
    save(data)
    note = transparency_note(dest)
    if note:
        print(f"logos: WARN {args.key}: {note}", file=sys.stderr)
    print("logos: run `node scripts/logo_audit.mjs --write` to record transparent/on_dark", file=sys.stderr)
    print(json.dumps({k: e[k] for k in ("key", "kind", "files", "metrics") if k in e}, indent=2))
    return 0


def cmd_verify(args) -> int:
    data = load()
    bad = 0
    for key in sorted(data["logos"]):
        e = data["logos"][key]
        for rel in e.get("files", []):
            p = ROOT / rel
            if not p.exists():
                print(f"FAIL {key}: missing {rel}")
                bad += 1
                continue
            if p.stat().st_size < 200:
                print(f"FAIL {key}: {rel} is {p.stat().st_size} bytes (placeholder?)")
                bad += 1
                continue
            m = ink_bbox(p)
            if not m:
                print(f"WARN {key}: cannot measure {rel}")
                continue
            e["metrics"] = m
            print(f"ok   {key:20} {m['aspect']} {rel}")
    save(data)
    return 1 if bad else 0


def cmd_text(args) -> int:
    data = load()
    key = slug(args.key)
    e = data["logos"].get(key) or data["logos"].get(key.rsplit("-", 1)[0], {})
    print(e.get("fallback_text") or key.upper())
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="logos.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list", help="what the library holds")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("resolve", help="paths for keys (exit 1 if any missing)")
    p.add_argument("keys", nargs="+")
    p.set_defaults(func=cmd_resolve)

    p = sub.add_parser("add", help="register a file you already have")
    p.add_argument("key")
    p.add_argument("--file", required=True)
    p.add_argument("--source", default="")
    p.add_argument("--licence", default="unverified")
    p.add_argument("--text", default=None)
    p.add_argument("--notes", default="")
    p.add_argument("--derived-white", action="store_true")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("fetch", help="download into the library")
    p.add_argument("key")
    p.add_argument("--url", required=True)
    p.add_argument("--name", default=None)
    p.add_argument("--source", default=None)
    p.add_argument("--licence", default="unverified")
    p.add_argument("--text", default=None)
    p.add_argument("--notes", default="")
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("verify", help="re-measure every registered file")
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("audit", help="measure transparency/legibility (node logo_audit.mjs --write)")
    p.set_defaults(func=lambda a: subprocess.call(["node", str(Path(__file__).with_name("logo_audit.mjs")), "--write"]))

    p = sub.add_parser("text", help="fallback text label for a key")
    p.add_argument("key")
    p.set_defaults(func=cmd_text)

    args = ap.parse_args(argv)
    if getattr(args, "source", None) is None and args.cmd == "fetch":
        args.source = args.url
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

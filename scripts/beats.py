#!/usr/bin/env python3
"""
beats.py - snap scenes to the voiceover, never to hard-coded seconds.

Each scene starts on the FIRST WORD of its beat, found in the transcript. If an
anchor cannot be found, the script fails loudly: a silently wrong anchor moves
a whole scene onto the wrong sentence, which is the defect this replaces.

Usage
  python scripts/beats.py --transcript T.json --beats beats.json --out DIR

beats.json
  {
    "duration_after_last_word": 0.35,
    "outro": {"file": "outro.mp4", "duration": 7.018},
    "beats": [
      {"id": "hook",  "anchor": ["Monday,", "Jensen"], "lead": 0.0},
      {"id": "give",  "anchor": ["By", "Wednesday,"]},
      {"id": "damage","anchor": ["Today,", "the", "Nasdaq"]}
    ]
  }

Writes DIR/beats.json (resolved) and DIR/beats.ts-ready JSON with frame numbers.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import paths


def load_words(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("words") or []
    return [{"text": str(w["text"]).strip(), "start": float(w["start"]), "end": float(w["end"])}
            for w in data if str(w.get("text", "")).strip()]


def normalise(text: str) -> str:
    return "".join(ch for ch in text.lower() if ch.isalnum() or ch in "%$.,'")


def find_anchor(words: list[dict], anchor: list[str], after: int = 0) -> tuple[int, float]:
    """Return (word index, start seconds) for the first match at or after `after`."""
    target = [normalise(a) for a in anchor]
    for i in range(after, len(words)):
        window = [normalise(w["text"]) for w in words[i:i + len(target)]]
        if window == target:
            return i, words[i]["start"]
        # tolerate a leading token being split differently, e.g. "$58,000," vs "$58,000"
        if len(window) == len(target):
            ok = all(a.rstrip(".,'") == b.rstrip(".,'") for a, b in zip(window, target))
            if ok:
                return i, words[i]["start"]
    raise SystemExit(
        "beats: anchor not found -> " + " ".join(anchor) +
        "\n  The transcript says: " + " ".join(w["text"] for w in words[:0]) +
        "\n  Fix the anchor to words that are actually spoken."
    )


def main() -> int:
    ap = argparse.ArgumentParser(prog="beats.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--beats", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fps", type=float, default=30.0)
    args = ap.parse_args()

    words = load_words(Path(args.transcript))
    spec = json.loads(Path(args.beats).read_text(encoding="utf-8"))
    fps = float(spec.get("fps", args.fps))
    tail = float(spec.get("duration_after_last_word", 0.35))

    resolved, cursor = [], 0
    for beat in spec["beats"]:
        idx, start = find_anchor(words, beat["anchor"], after=cursor)
        cursor = idx + 1
        lead = float(beat.get("lead", 0.0))
        resolved.append({
            "id": beat["id"],
            "anchor": beat["anchor"],
            "word_index": idx,
            "start": round(max(0.0, start - lead), 3),
            "start_frame": int(round(max(0.0, start - lead) * fps)),
            "text": beat.get("text", ""),
            "kind": beat.get("kind", "graphic"),
        })

    vo_end = words[-1]["end"]
    # Frame 0 is the thumbnail and the loop target: the first beat always starts at 0,
    # whatever the voice's first word does.
    resolved[0]["start"] = 0.0
    resolved[0]["start_frame"] = 0
    for i, beat in enumerate(resolved):
        end = resolved[i + 1]["start"] if i + 1 < len(resolved) else round(vo_end + tail, 3)
        beat["end"] = round(end, 3)
        beat["end_frame"] = int(round(end * fps))
        beat["duration"] = round(end - beat["start"], 3)
        if beat["duration"] <= 0:
            raise SystemExit(f"beats: beat {beat['id']} has no duration; check the anchor order")

    outro = spec.get("outro")
    vo_total = round(vo_end + tail, 3)
    total = vo_total + (float(outro["duration"]) if outro else 0.0)

    out = {
        "fps": fps,
        "vo_end": round(vo_end, 3),
        "vo_total": vo_total,
        "media_duration": spec.get("media_duration"),
        "outro": outro,
        "total": round(total, 3),
        "total_frames": int(round(total * fps)),
        "beats": resolved,
    }
    dest = Path(args.out)
    dest.mkdir(parents=True, exist_ok=True)
    beats_path = paths.out(dest, "beats")
    beats_path.parent.mkdir(parents=True, exist_ok=True)
    beats_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print(f"{'beat':10} {'start':>7} {'end':>7} {'dur':>6}  anchor")
    for b in resolved:
        print(f"{b['id']:10} {b['start']:7.2f} {b['end']:7.2f} {b['duration']:6.2f}  {' '.join(b['anchor'])}")
    print(f"\nVO ends {vo_end:.2f}s -> VO segment {vo_total:.2f}s, total {total:.2f}s ({out['total_frames']} frames)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

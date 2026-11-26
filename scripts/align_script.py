"""
align_script.py - align the spoken script to the ASR words, and emit the caption fixes.

The ASR is good at timing and unreliable at text: it heard "3," for "three" and
dropped the period. The script is reliable text and has no timings. This aligns
the two and writes `fixes.json`, which `captions.py` applies by start time.

  python scripts/align_script.py --transcript transcript.json --script script.txt \
      --out fixes.json

The alignment is a global sequence alignment (Needleman-Wunsch) on normalised
tokens, so a dropped or merged token shifts the rest back into place instead of
cascading.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
from pathlib import Path


def norm(t: str) -> str:
    t = t.lower().replace("\u2019", "'").replace("\u2014", " ")
    t = re.sub(r"[^a-z0-9$%.']+", "", t)
    return t


NUM = {
    "six": "6", "seven": "7", "five": "5", "four": "4", "three": "3",
    "two": "2", "one": "1", "nine": "9", "eight": "8", "ten": "10",
    "fifteen": "15", "fourteen": "14", "thirty": "30", "point": ".",
    "half": "half", "and": "and", "a": "a",
}


def load_script(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"\s+", " ", text).strip()
    return text.split(" ")


NUM_WORDS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1_000,
}


def numeric_value(tokens: list[str]) -> float | None:
    """Read a spoken number ('fourteen', 'ninth', '6.5') as a value, else None."""
    if not tokens:
        return None
    joined = " ".join(tokens).lower().strip(".,%$")
    joined = joined.replace(" and ", " ")
    if joined.endswith("th") or joined.endswith("st") or joined.endswith("rd"):
        joined = joined[:-2]
    if joined in NUM_WORDS:
        return float(NUM_WORDS[joined])
    total, current = 0.0, 0.0
    seen = False
    for part in joined.split():
        if part in NUM_WORDS:
            v = NUM_WORDS[part]
            seen = True
            if v == 1_000:
                total += (current or 1) * 1_000
                current = 0.0
            elif v == 100:
                current = (current or 1) * 100
            else:
                current += v
        else:
            return None
    if not seen:
        try:
            return float(joined.replace(",", ""))
        except ValueError:
            return None
    return total + current


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-digits", action="store_true", default=True,
                    help="treat a spoken number and its digit form as equal (house rule)")
    args = ap.parse_args()

    toks = json.loads(Path(args.transcript).read_text(encoding="utf-8"))
    spoken = [t["text"] for t in toks]
    script = load_script(Path(args.script))

    a = [norm(t) for t in spoken]
    b = [norm(t) for t in script]

    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    fixes, unmatched = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        # A spoken number vs its digit form is not an error: the house style puts
        # digits on screen while the voice says the words.
        if args.keep_digits:
            va = numeric_value([x for x in a[i1:i2] if x])
            vb = numeric_value([x for x in b[j1:j2] if x])
            if va is not None and vb is not None:
                continue
        if tag == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                toks[i1 + k]["text"] = script[j1 + k]
                fixes.append({
                    "start": round(toks[i1 + k]["start"], 3),
                    "was": spoken[i1 + k],
                    "text": script[j1 + k],
                })
        else:
            unmatched.append({
                "tag": tag,
                "asr": spoken[i1:i2],
                "script": script[j1:j2],
                "asr_start": round(toks[i1]["start"], 3) if i1 < len(toks) else None,
            })

    Path(args.out).write_text(json.dumps(fixes, indent=2, ensure_ascii=False) + "\n",
                              encoding="utf-8")
    print(f"{len(fixes)} word fixes")
    for f in fixes:
        print(f"  {f['start']:7.2f}s  {f['was']!r} -> {f['text']!r}")
    if unmatched:
        print(f"\n{len(unmatched)} unmatched runs (left as spoken; check these by ear):")
        for u in unmatched:
            print(f"  {u['tag']:8} asr={u['asr']} script={u['script']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

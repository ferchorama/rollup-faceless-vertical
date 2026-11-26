"""
align_vo.py: forced alignment of the VO against its transcript words (2026-11-25).

Caption and highlight timings must come from the real audio: every karaoke word lights on
its acoustic onset (within ~50 ms) and caption pages switch at real word boundaries.
ASR word times (and TTS character timings) lead or lag by 100-300 ms around numbers,
symbols and pauses, which viewers see as captions "ahead of" or "behind" the voice.

Method: torchaudio wav2vec2 (WAV2VEC2_ASR_BASE_960H, English) CTC forced alignment of the
KNOWN transcript text, not a new transcription. Each word is spoken out ("6.5%" ->
"six point five percent", "$58,000" -> "fifty eight thousand dollars", "S&P" -> "s and p",
"U.S." -> "u s", "9th" -> "ninth"), its letters are aligned at 20 ms frame resolution, and its
start and end come from its first and last aligned letter.

Run it in a uv venv inside the project (never globally):
    uv venv .venv-align && uv pip install --python .venv-align/Scripts/python.exe \
        torch torchaudio soundfile num2words --index-url https://download.pytorch.org/whl/cpu \
        --extra-index-url https://pypi.org/simple
    .venv-align/Scripts/python.exe <skill>/scripts/align_vo.py --audio assets/vo.mp3 \
        --transcript transcript.json --out align.json [--apply transcript.json]

--apply rewrites the transcript's start/end with the aligned times (the original file is
kept next to it as transcript.pre_align.json). qc.py static "caption drift" then compares
the caption karaoke times against align.json (FAIL above 80 ms).
"""
from __future__ import annotations
import tooling
tooling.activate()
import argparse, json, re, shutil, subprocess, tempfile
from pathlib import Path


def _num(s: str) -> list[str]:
    from num2words import num2words
    s = s.replace(",", "")
    clean = lambda x: x.replace("-", " ").replace(",", "").replace(" and ", " ").split()
    if "." in s:
        a, b = s.split(".", 1)
        return clean(num2words(int(a or 0))) + ["point"] + [num2words(int(d)) for d in b if d.isdigit()]
    return clean(num2words(int(s)))


ACRONYMS = {"PCE", "RSM", "USTR", "BEA", "CME", "SOX", "BTC", "NVDA", "FOMC", "CPI", "GDP", "ETF", "AI"}


def spoken(tok: str) -> list[str]:
    from num2words import num2words
    core = tok.strip().replace("\u2019", "'")
    core = re.sub(r"^[\"'(\[]+", "", core)
    core = re.sub(r"[\"')\].,!?;:]+$", "", core)
    if not core:
        return []
    m = re.fullmatch(r"\$([\d,]+(?:\.\d+)?)([KMB]?)", core)
    if m:
        unit = {"K": ["thousand"], "M": ["million"], "B": ["billion"]}.get(m.group(2), [])
        return _num(m.group(1)) + unit + ["dollars"]
    m = re.fullmatch(r"([\d,]+(?:\.\d+)?)%", core)
    if m:
        return _num(m.group(1)) + ["percent"]
    m = re.fullmatch(r"(\d+)(st|nd|rd|th)", core)
    if m:
        return num2words(int(m.group(1)), to="ordinal").replace("-", " ").split()
    if re.fullmatch(r"(19|20)\d\d", core):
        return num2words(int(core), to="year").replace("-", " ").split()
    if re.fullmatch(r"[\d,]+(\.\d+)?", core):
        return _num(core)
    if core.upper() == "S&P":
        return ["s", "and", "p"]
    if re.fullmatch(r"([A-Za-z]\.){2,}", core):
        return list(core.replace(".", "").lower())
    base = re.sub(r"'s$", "", core)
    if base.upper() in ACRONYMS and base.isupper():
        return list(base.lower()) + (["s"] if core.endswith("'s") else [])
    out = []
    for part in re.split(r"[-/]", core):
        w = re.sub(r"[^A-Za-z']", "", part).lower()
        if w:
            out.append(w)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--apply", default=None, help="rewrite this transcript's times with the alignment")
    ap.add_argument("--overrides", default=None,
                    help="JSON {transcript token: spoken words}; default align_overrides.json next to the transcript. "
                         "Use it where the script reads a number differently, e.g. {\"6.5%.\": \"six and a half percent\"}")
    a = ap.parse_args()

    import torch, torchaudio, soundfile as sf
    words = json.loads(Path(a.transcript).read_text(encoding="utf-8"))
    words = words.get("words", words) if isinstance(words, dict) else words

    ov_path = Path(a.overrides) if a.overrides else Path(a.transcript).with_name("align_overrides.json")
    overrides = json.loads(ov_path.read_text(encoding="utf-8")) if ov_path.exists() else {}
    tmp = Path(tempfile.mkdtemp()) / "vo16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.audio, "-ac", "1", "-ar", "16000", str(tmp)], check=True)
    wav, sr = sf.read(str(tmp), dtype="float32")
    wave = torch.from_numpy(wav).unsqueeze(0)

    bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    model = bundle.get_model().eval()
    labels = bundle.get_labels()            # ('-', '|', 'E', 'T', ...)
    lut = {c: i for i, c in enumerate(labels)}
    with torch.inference_mode():
        em, _ = model(wave)
        em = torch.log_softmax(em, dim=-1)
    n_frames = em.shape[1]
    sec_per_frame = wave.shape[1] / sr / n_frames

    targets, owner = [], []                 # owner[k] = transcript word index of token k
    for i, w in enumerate(words):
        tok = w.get("text", w.get("word", ""))
        sp = overrides[tok].lower().replace("-", " ").split() if tok in overrides else spoken(tok)
        w["_spoken"] = " ".join(sp)
        for j, sw in enumerate(sp):
            for ch in sw.upper():
                if ch in lut:
                    targets.append(lut[ch]); owner.append(i)
            targets.append(lut["|"]); owner.append(-1)
    if targets and owner[-1] == -1:
        targets.pop(); owner.pop()
    tgt = torch.tensor([targets], dtype=torch.int32)
    ali, scores = torchaudio.functional.forced_align(em, tgt, blank=0)
    spans = torchaudio.functional.merge_tokens(ali[0], scores[0].exp())
    assert len(spans) == len(targets), (len(spans), len(targets))

    first, last, conf = {}, {}, {}
    for k, s in enumerate(spans):
        i = owner[k]
        if i < 0:
            continue
        first.setdefault(i, s.start); last[i] = s.end
        conf.setdefault(i, []).append(float(s.score))
    out = []
    for i, w in enumerate(words):
        if i in first:
            st, en = first[i] * sec_per_frame, last[i] * sec_per_frame
        else:                               # unspeakable token: borrow the neighbour's edge
            st = en = out[-1]["end"] if out else 0.0
        out.append({"id": w.get("id", f"w{i}"), "text": w.get("text", ""), "spoken": w["_spoken"],
                    "conf": round(sum(conf.get(i, [0])) / len(conf.get(i, [0])), 3), "start": round(st, 3), "end": round(max(en, st + 0.02), 3),
                    "asr_start": float(w["start"]), "asr_end": float(w["end"])})
    drift = [abs(o["start"] - o["asr_start"]) for o in out]
    meta = {"method": "torchaudio wav2vec2 CTC forced alignment (WAV2VEC2_ASR_BASE_960H)",
            "frame_s": round(sec_per_frame, 4), "audio": a.audio, "words": out,
            "asr_vs_aligned_start_ms": {"max": round(max(drift) * 1000), "mean": round(sum(drift) / len(drift) * 1000)}}
    Path(a.out).write_text(json.dumps(meta, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"aligned {len(out)} words, frame {sec_per_frame*1000:.1f} ms; "
          f"previous timings vs aligned: max {meta['asr_vs_aligned_start_ms']['max']} ms, "
          f"mean {meta['asr_vs_aligned_start_ms']['mean']} ms")
    low = [f"{o['text']}({o['conf']})" for o in out if o["conf"] < 0.35]
    print("low-confidence words (check the script reading / add an override):", ", ".join(low) or "none")
    if a.apply:
        tp = Path(a.apply)
        bak = tp.with_name(tp.stem + ".pre_align.json")
        if not bak.exists():
            shutil.copy2(tp, bak)
        src = json.loads(tp.read_text(encoding="utf-8"))
        lst = src.get("words", src) if isinstance(src, dict) else src
        for w, o in zip(lst, out):
            w["start"], w["end"] = o["start"], o["end"]
        tp.write_text(json.dumps(src, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"applied to {tp} (original kept as {bak.name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

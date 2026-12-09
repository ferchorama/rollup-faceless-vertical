"""Sound effects made offline with Earshot (github.com/Leonxlnx/earshot): no downloads, no third-party recordings.

Every sound is computed from a named design and a seed, so the same command always writes the same file. The
manifest records that recipe plus a SHA-256, which makes every file traceable and re-creatable, and `verify` proves it.

usage:
  python -I earshot_sfx.py make  OUT_DIR --set NAME [--only a,b] [--match-dir DIR] [--peak-dbfs X]
  python -I earshot_sfx.py make  OUT_DIR --names a,b,c                 (any kit names)
  python -I earshot_sfx.py verify OUT_DIR                              (re-render each file, compare SHA-256)
  python -I earshot_sfx.py sheet OUT_DIR out.jpg                       (spectrogram contact sheet, to look at them)
  python -I earshot_sfx.py list                                        (the kit and the sets)

OUT_DIR gets <name>.wav (48 kHz stereo 16-bit, the format every skill's mixer reads), sfx_manifest.json and
sfx_timing.json ({name: {peak_t, dur}}: where each sound's loudest moment is, for "peak lands one frame after").
--match-dir: scale each new file to the sample peak of the same-named file it replaces, so mix volumes tuned on the
old file stay valid. --peak-dbfs: scale every file to that sample peak instead.

Earshot is found at $EARSHOT_BIN, else "earshot" in <skill>/.rollup-local.json or ~/.rollup-local.json (machine-local), else
`earshot` on PATH, else next to this Python (the setup venv). setup.ps1 / setup.sh install it. It runs with EARSHOT_OFFLINE=1 and
HF_HUB_DISABLE_TELEMETRY=1: nothing is downloaded and nothing is reported.
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile

# name -> (design id, seed, extra earshot args; "@trim:S" = cut to S seconds with a 60 ms fade, for designs
# whose length earshot keeps). One recipe per name across every skill, so "tick_glass" is the same
# sound in every film. Change a recipe = a new sound: bump the name instead (tick_glass2) so old films stay reproducible.
KIT = {
    # whooshes (section turns, cutaways, transitions)
    "whoosh-clean":      ("swoosh/out", 1, []),
    "whoosh-jump":       ("whoosh/fast", 1, []),
    "whoosh_a":          ("whoosh/soft", 1, []),
    "whoosh_b":          ("whoosh/soft", 2, []),
    "whoosh_big":        ("whoosh_big/swell", 1, []),
    "swoosh_in":         ("swoosh/in", 1, []),
    "whoosh":            ("whoosh/pass", 1, []),
    "whoosh-cutscene":   ("whoosh_big/cape", 1, []),
    "whoosh-dark":       ("whoosh/deep", 1, []),
    "whoosh-electric":   ("whoosh_fast/crisp", 1, []),
    "whoosh-fast":       ("whoosh/fast", 2, []),
    "whoosh-hiss":       ("whoosh_fast/crisp", 2, []),
    "whoosh-low":        ("whoosh_big/thump_deep", 1, []),
    "whoosh-mail":       ("swoosh/out", 2, []),
    "whoosh-plain":      ("whoosh/soft", 3, []),
    "whoosh-sfx":        ("whoosh_big/gust", 1, []),
    "whoosh-simple":     ("whoosh/sweep", 1, []),
    "whoosh-sword":      ("whoosh/blade", 1, []),
    "whoosh-tonal":      ("whoosh/pass", 2, []),
    "whoosh-transition": ("whoosh_big/swell", 2, []),
    "whoosh-wind":       ("whoosh/long", 1, []),
    # accents (a number lands, a redaction, a button)
    "tick":              ("tick/soft", 1, []),
    "tick_glass":        ("tick/glass", 1, []),
    "stamp":             ("stamp/press", 1, []),
    "click":             ("switch/small", 1, []),
    "ui-click":          ("click/soft", 1, []),
    "pop":               ("pop/soft", 1, []),
    "page_turn":         ("paper/page", 1, []),
    # big moments (faceless only; its qc caps impact at one per film)
    "impact":            ("boom/short", 1, []),
    "boom":              ("boom/wide", 1, []),
    "riser":             ("rise/air", 1, []),
    "tape-stop":         ("stop/tape", 1, []),
    # collage foley (map-story-collage)
    "slap":              ("paper/card", 1, []),
    "marker":            ("marker/whiteboard", 1, ["@trim:0.45"]),
    "type":              ("keyboard/mechanical", 1, ["--events", "6", "--dur", "0.5"]),
    "scribble":          ("pencil/write", 1, ["@trim:0.55"]),
    "slide":             ("slide/paper", 1, []),
}

SETS = {
    "stock-explainer": ["whoosh_a", "whoosh_b", "whoosh_big", "whoosh-clean", "tick", "tick_glass", "stamp", "click"],
    "dossier": ["whoosh-clean", "whoosh-jump", "whoosh_a", "whoosh_b", "tick_glass", "stamp", "click", "page_turn"],
    "shorts": ["whoosh-clean", "whoosh-jump", "whoosh_a", "whoosh_b", "swoosh_in", "tick_glass", "click", "pop"],
    "faceless": ["impact", "boom", "whoosh", "riser", "pop", "ui-click", "tick", "tape-stop", "click",
                 "whoosh-clean", "whoosh-cutscene", "whoosh-dark", "whoosh-electric", "whoosh-fast", "whoosh-hiss",
                 "whoosh-jump", "whoosh-low", "whoosh-mail", "whoosh-plain", "whoosh-sfx", "whoosh-simple",
                 "whoosh-sword", "whoosh-tonal", "whoosh-transition", "whoosh-wind"],
    "map-story": ["slap", "marker", "type", "scribble", "slide"],
}
LICENCE = "Generated with Earshot (procedural synthesis, no third-party recordings); free for any use, no credit needed"


def earshot_bin():
    cfg = []  # "earshot" in <skill>/.rollup-local.json, then in ~/.rollup-local.json (both machine-local)
    for local in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".rollup-local.json"),
                  os.path.join(os.path.expanduser("~"), ".rollup-local.json")):
        try: cfg.append(json.load(open(local, encoding="utf-8")).get("earshot"))
        except (FileNotFoundError, ValueError): pass
    venv = [os.path.join(os.path.dirname(sys.executable), n) for n in ("earshot", "earshot.exe")]
    for c in (os.environ.get("EARSHOT_BIN"), *cfg, shutil.which("earshot"), *venv):
        if c and os.path.exists(c): return c
    sys.exit("earshot not found: set EARSHOT_BIN, add \"earshot\" to .rollup-local.json, or run this skill's setup (installs it from github.com/Leonxlnx/earshot)")


ENV = dict(os.environ, EARSHOT_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", PYTHONUTF8="1")


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def peak_db(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", p, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
    return float(m.group(1)) if m else None


def render(name, out_wav, gain_db=0.0):
    """earshot -> temp 24-bit wav -> ffmpeg (gain, 48 kHz stereo s16) -> out_wav. Returns earshot's take record."""
    sound, seed, extra = KIT[name]
    with tempfile.TemporaryDirectory() as td:
        raw = os.path.join(td, "raw.wav")
        trim = [float(x[6:]) for x in extra if x.startswith("@trim:")]
        args = [x for x in extra if not x.startswith("@")]
        r = subprocess.run([earshot_bin(), "make", name, "--sound", sound, "--seed", str(seed), *args, "-o", raw, "--json"],
                           capture_output=True, text=True, env=ENV, cwd=td)
        if r.returncode: sys.exit(f"earshot failed for {name}: {r.stderr.strip()[-400:]}")
        take = json.loads(r.stdout)["takes"][0]
        af = f"volume={gain_db:.3f}dB"
        if trim:
            d = min(trim[0], take["dur_s"]); af = f"atrim=0:{d},afade=t=out:st={d - 0.06:.3f}:d=0.06," + af
            take["dur_s"] = round(d, 3); take["peak_s"] = min(take["peak_s"], d)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", af, "-ar", "48000", "-ac", "2",
                        "-c:a", "pcm_s16le", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1", out_wav], check=True)
        return take


def cmd_make(out, names, match_dir=None, peak=None):
    os.makedirs(out, exist_ok=True)
    mp = os.path.join(out, "sfx_manifest.json")
    man = json.load(open(mp, encoding="utf-8")) if os.path.exists(mp) else {"sounds": {}}
    ver = subprocess.run([earshot_bin(), "--version"], capture_output=True, text=True, env=ENV).stdout.strip()
    man.update({"generator": "earshot_sfx.py", "earshot": ver, "licence": LICENCE,
                "format": "wav 48 kHz stereo pcm_s16le"})
    for n in names:
        if n not in KIT: sys.exit(f"unknown kit name {n}; see `list`")
        target, why = None, "earshot level"
        if match_dir and os.path.exists(os.path.join(match_dir, n + ".wav")):
            target, why = peak_db(os.path.join(match_dir, n + ".wav")), "matched to the file it replaced"
        elif peak is not None:
            target, why = peak, "set peak"
        f = os.path.join(out, n + ".wav")
        take = render(n, f)
        gain = 0.0
        if target is not None:
            gain = target - peak_db(f); take = render(n, f, gain)
        sound, seed, extra = KIT[n]
        man["sounds"][n] = {"file": n + ".wav", "sound": sound, "seed": seed, "args": extra, "gain_db": round(gain, 3),
                            "level": why, "sha256": sha(f), "dur_s": take["dur_s"], "peak_s": take["peak_s"],
                            "onset_s": take.get("onset_s"), "lufs_max": take["lufs_max"], "peak_dbfs": peak_db(f),
                            "checks": take["checks"], "licence": LICENCE}
        print(f"{n:18s} {sound:22s} seed {seed}  {take['dur_s']:.2f} s  peak at {take['peak_s']:.3f} s  "
              f"{'clean' if take['checks']['ok'] else take['checks']['warnings']}  gain {gain:+.1f} dB ({why})")
    json.dump(man, open(mp, "w", encoding="utf-8"), indent=1)
    tm = {k: {"peak_t": v["peak_s"], "dur": v["dur_s"]} for k, v in man["sounds"].items()}
    json.dump(tm, open(os.path.join(out, "sfx_timing.json"), "w", encoding="utf-8"), indent=1)


def cmd_verify(out):
    man = json.load(open(os.path.join(out, "sfx_manifest.json"), encoding="utf-8"))
    bad = 0
    with tempfile.TemporaryDirectory() as td:
        for n, e in man["sounds"].items():
            f = os.path.join(out, e["file"])
            here = sha(f) if os.path.exists(f) else None
            if (e["sound"], e["seed"], e["args"]) != KIT.get(n, (None,) * 3)[:3]:
                print(f"DIFF {n}: manifest recipe differs from the kit"); bad += 1; continue
            t = os.path.join(td, n + ".wav"); render(n, t, e["gain_db"])
            ok = here == e["sha256"] == sha(t)
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {n:18s} file={'=' if here == e['sha256'] else 'CHANGED'} rerender={'=' if sha(t) == e['sha256'] else 'DIFFERS'}")
    print("all sounds re-create byte for byte" if not bad else f"{bad} sound(s) do not match their recipe")
    return 1 if bad else 0


def cmd_sheet(out, jpg):
    man = json.load(open(os.path.join(out, "sfx_manifest.json"), encoding="utf-8"))
    td = tempfile.mkdtemp(); tiles = []
    for n in sorted(man["sounds"]):
        p = os.path.join(td, n + ".png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(out, n + ".wav"), "-lavfi",
                        "showspectrumpic=s=360x120:legend=0:scale=log:color=intensity", p], check=True)
        tiles.append((n, p))
    from PIL import Image, ImageDraw
    cols = 4; W, H = 370, 140
    s = Image.new("RGB", (W * cols, H * ((len(tiles) + cols - 1) // cols)), (16, 16, 16)); g = ImageDraw.Draw(s)
    for i, (n, p) in enumerate(tiles):
        x, y = (i % cols) * W, (i // cols) * H
        s.paste(Image.open(p).convert("RGB"), (x + 5, y + 18))
        e = man["sounds"][n]; g.text((x + 6, y + 3), f"{n}  {e['sound']}  {e['dur_s']:.2f}s  pk {e['peak_s']:.2f}s", fill=(230, 230, 230))
    s.save(jpg, quality=88); shutil.rmtree(td, ignore_errors=True); print(jpg)


def main(a):
    if not a or a[0] == "list":
        for n, (s, sd, x) in KIT.items(): print(f"{n:18s} {s:22s} seed {sd} {' '.join(x)}")
        for k, v in SETS.items(): print(f"set {k}: {', '.join(v)}")
        return 0
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if a[0] == "make":
        names = SETS[opt("--set")] if opt("--set") else opt("--names").split(",")
        if opt("--only"): names = [n for n in names if n in opt("--only").split(",")]
        cmd_make(a[1], names, opt("--match-dir"), float(opt("--peak-dbfs")) if opt("--peak-dbfs") else None); return 0
    if a[0] == "verify": return cmd_verify(a[1])
    if a[0] == "sheet": cmd_sheet(a[1], a[2]); return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

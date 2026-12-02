"""Smoke test for rollup-faceless-vertical. No machine-specific paths.

Compiles every script, checks Node syntax of the .mjs gates, lists the bundled
logo and SFX libraries, and verifies ffmpeg/ffprobe resolve from the local toolchain.
"""
from __future__ import annotations

import compileall
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))
import tooling

tooling.activate()

fails = 0


def ok(name: str, passed: bool, detail: str = "") -> None:
    global fails
    fails += 0 if passed else 1
    print(f"{'PASS' if passed else 'FAIL'}  {name}" + (f"  {detail}" if detail else ""))


ok("python compile", compileall.compile_dir(str(SCRIPTS), quiet=1, force=True, rx=None),
   str(SCRIPTS))

try:
    node = tooling.node()
    for mjs in sorted(SCRIPTS.glob("*.mjs")):
        r = subprocess.run([node, "--check", str(mjs)], capture_output=True, text=True)
        ok(f"node --check {mjs.name}", r.returncode == 0, (r.stderr or r.stdout or "").strip()[:200])
except FileNotFoundError as e:
    ok("node --check", False, str(e))

try:
    ff = tooling.ffmpeg()
    fp = tooling.ffprobe()
    r = subprocess.run([ff, "-version"], capture_output=True, text=True)
    ok("ffmpeg", r.returncode == 0, ff)
    r = subprocess.run([fp, "-version"], capture_output=True, text=True)
    ok("ffprobe", r.returncode == 0, fp)
except FileNotFoundError as e:
    ok("ffmpeg/ffprobe", False, str(e))

for name, args, want in (
    ("logos list", ["list"], 0),
    ("sfx list", ["list"], 0),
    ("sfx verify", ["verify"], 0),
):
    script = "logos.py" if name.startswith("logos") else "sfx.py"
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                       cwd=str(SKILL), capture_output=True, text=True)
    ok(name, r.returncode == want, f"exit={r.returncode}")
    if r.returncode != want:
        print("   stderr:", (r.stderr or "")[-400:])

r = subprocess.run([sys.executable, str(SCRIPTS / "logos.py"), "resolve", "nonexistent-brand"],
                   cwd=str(SKILL), capture_output=True, text=True)
ok("logos resolve missing fails loudly", r.returncode == 1, f"exit={r.returncode}")

r = subprocess.run([sys.executable, str(SCRIPTS / "sfx.py"), "resolve", "nonexistent-sfx"],
                   cwd=str(SKILL), capture_output=True, text=True)
ok("sfx resolve missing fails loudly", r.returncode == 1, f"exit={r.returncode}")

# every SFX manifest path resolves once backslashes are normalized (manifests written on Windows)
_sfx_man = json.loads((SKILL / "assets" / "sfx" / "manifest.json").read_text(encoding="utf-8"))
_sfx_bad = [k for k, e in _sfx_man["sounds"].items()
            if not (SKILL / e["file"].replace("\\", "/")).is_file()]
ok("sfx manifest paths resolve", not _sfx_bad, ", ".join(_sfx_bad[:5]))

# --- organize.py: new / migrate / check, on throwaway projects ----------------------
import tempfile

with tempfile.TemporaryDirectory() as td:
    root = Path(td)

    fresh = root / "2026-12-01 test-topic"
    r = subprocess.run([sys.executable, str(SCRIPTS / "organize.py"), "new", "--project", str(fresh)],
                       cwd=str(SKILL), capture_output=True, text=True)
    ok("organize new: numbered folders + READ ME",
       r.returncode == 0 and (fresh / "1-script").is_dir() and (fresh / "4-cuts" / "FINAL").is_dir()
       and (fresh / "READ ME.txt").is_file() and (fresh / "9-old").is_dir(), f"exit={r.returncode}")

    old = root / "old-project"
    (old / "variants" / "A_broadcast").mkdir(parents=True)
    (old / "Script").mkdir()
    (old / "compositions").mkdir()
    (old / "spec.json").write_text('{"theme": "broadcast"}', encoding="utf-8")
    (old / "film.json").write_text("{}", encoding="utf-8")
    (old / "beats.json").write_text("{}", encoding="utf-8")
    (old / "beats.resolved.json").write_text("{}", encoding="utf-8")
    (old / "script.txt").write_text("hello", encoding="utf-8")
    (old / "index.html").write_text("<html>", encoding="utf-8")
    (old / "_patch_x.py").write_text("pass", encoding="utf-8")
    (old / "variants" / "A_broadcast" / "spec.json").write_text('{"theme": "broadcast"}', encoding="utf-8")

    r = subprocess.run([sys.executable, str(SCRIPTS / "organize.py"), "migrate",
                        "--project", str(old), "--execute"], cwd=str(SKILL), capture_output=True, text=True)
    checks = {
        "script moved": (old / "1-script" / "script.txt").is_file(),
        "one beats file": (old / "2-voice" / "beats.json").is_file() and not (old / "beats.resolved.json").exists(),
        "loser archived": (old / "9-old" / "beats.unresolved.json").is_file(),
        "root spec archived": (old / "9-old" / "root-build" / "film-settings.json").is_file()
                              and not (old / "spec.json").exists(),
        "html engine retired": (old / "9-old" / "html-engine" / "index.html").is_file(),
        "scratch filed": (old / "9-old" / "scratch" / "_patch_x.py").is_file(),
        "single cut becomes FINAL": (old / "4-cuts" / "FINAL").is_dir()
                                    and not (old / "4-cuts" / "A-broadcast").exists(),
        "readme written": (old / "READ ME.txt").is_file(),
    }
    bad = [k for k, v in checks.items() if not v]
    ok("organize migrate: old project -> standard layout", not bad, f"exit={r.returncode} missing={bad}")
    if bad:
        print("   stdout:", (r.stdout or "")[-600:])
        print("   stderr:", (r.stderr or "")[-400:])

    r = subprocess.run([sys.executable, str(SCRIPTS / "organize.py"), "check", "--project", str(old)],
                       cwd=str(SKILL), capture_output=True, text=True)
    ok("organize check: clean after migrate", r.returncode == 0,
       (r.stdout or "").strip().splitlines()[-1] if r.stdout else "no output")

# --- assign.py: deterministic, and it varies the arrangements ---------------
with tempfile.TemporaryDirectory() as td:
    proj = Path(td)
    spec = {"id": "smoke-assign", "theme": "broadcast", "scenes": [
        {"beat": "a", "type": "hook"},
        {"beat": "b", "type": "bars", "rows": [{"label": "x", "display": "1", "value": 1}]},
        {"beat": "c", "type": "bars", "rows": [{"label": "y", "display": "2", "value": 2}]},
        {"beat": "d", "type": "counter", "items": [{"label": "p", "to": 1}, {"label": "q", "to": 2}]},
        {"beat": "e", "type": "bars", "rows": [{"label": "z", "display": "3", "value": 3}]},
    ]}
    (proj / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    outs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, str(SCRIPTS / "assign.py"), "--project", str(proj)],
                           cwd=str(SKILL), capture_output=True, text=True)
        rows = [ln for ln in r.stdout.splitlines() if ln[:3].strip().isdigit()]
        outs.append((r.returncode, rows))
    ok("assign runs", outs[0][0] == 0 and len(outs[0][1]) == 5, f"exit={outs[0][0]} rows={len(outs[0][1])}")
    ok("assign is deterministic", outs[0][1] == outs[1][1], "same project, same ledger, same shots")
    variants = {ln.split()[3] for ln in outs[0][1] if len(ln.split()) >= 4 and ln.split()[2] == "bars"}
    ok("assign varies arrangements", len(variants) >= 2, f"bars used {sorted(variants)}")

print()
print("FAILURES:", fails)
sys.exit(1 if fails else 0)

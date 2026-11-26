"""Smoke test for rollup-faceless-vertical. No machine-specific paths.

Compiles every script, checks Node syntax of the .mjs gates, lists the bundled
logo and SFX libraries, and verifies ffmpeg/ffprobe resolve from the local toolchain.
"""
from __future__ import annotations

import compileall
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

print()
print("FAILURES:", fails)
sys.exit(1 if fails else 0)

# The Rollup — faceless vertical short

Build a 60-90 s faceless 9:16 news short (1080x1920, 30 fps) from a researched story
and a voiceover: motion graphics, charts, typography, karaoke captions, a triple hook,
then the Rollup outro. Powered by Remotion.

Start with `SKILL.md`.

## Requirements

You do not need to install Node, Python, ffmpeg, or a browser yourself. From this
folder, the agent (or you) runs setup, which installs a portable toolchain inside
the skill folder with no admin rights and no system PATH changes:

```bash
# Windows
powershell -ExecutionPolicy Bypass -File .\setup.ps1

# macOS / Linux
chmod +x setup.sh && ./setup.sh
```

Setup is idempotent. Everything installs into `<project>/.rollup-env/faceless-vertical/`,
the folder of the project you run it from — never inside this skill. It installs:

- `uv` and a managed Python 3.12 in `.rollup-env/.../tools/`
- a project venv in `.rollup-env/.../venv/` from `pyproject.toml` / `uv.lock`
- `torch` / `torchaudio` (for forced word alignment)
- official Node.js 22 LTS in `.rollup-env/.../tools/node`
- `remotion/package-lock.json` (Remotion 4.0.547) via `npm ci`, plus Remotion's headless Chrome
- Playwright Chromium in `.rollup-env/.../tools/playwright`
- portable `ffmpeg` / `ffprobe` in `.rollup-env/.../tools/ffmpeg`

Copy `.env.example` to `.env` only when a job will call ElevenLabs. Setup itself
does not need a key.

Then load the local tools (setup prints the exact path):

```powershell
# Windows PowerShell
. <project>\.rollup-env\faceless-vertical\tools\env.ps1

# macOS / Linux
source <project>/.rollup-env/faceless-vertical/tools/env.sh
```

`scripts/tooling.py` resolves the same paths automatically.

## Quick start

```bash
python scripts/test_smoke.py
python scripts/beats.py --transcript transcript.json --beats beats.json --out .
python scripts/captions.py --transcript transcript.json --out . --config capcfg.json
python scripts/scenes.py --spec spec.json --beats beats.resolved.json --out .
python scripts/qc.py static --project .
python scripts/render.py --project . --out renders/master.mp4
python scripts/encode.py finish --src renders/master.mp4 --out final.mp4
python scripts/qc.py delivery --project . --video final.mp4
```

See `SKILL.md` for the full pipeline, gates, and house rules.

## Contents

| Path | What |
|---|---|
| `SKILL.md` | procedure, setup, gates, house rules |
| `setup.ps1`, `setup.sh` | no-admin toolchain install |
| `scripts/bootstrap.py` | cross-platform setup entry |
| `scripts/tooling.py` | local ffmpeg / node / remotion resolver |
| `scripts/` | beats, captions, scenes, QC, encode, alignment, SFX, logos |
| `references/` | research, script, look, composition, audio, QC, tools |
| `assets/` | fonts, brand bug, sound library |
| `logos/`, `backgrounds/` | logo and photo libraries with manifests |
| `pyproject.toml`, `uv.lock` | pinned Python deps |
| `package.json`, `package-lock.json` | pinned Node deps |
| `.env.example` | optional API keys |

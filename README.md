# The Rollup — faceless vertical short

Build a 60-90 s faceless 9:16 news short (1080x1920, 30 fps) from a researched story
and a voiceover: motion graphics, charts, typography, karaoke captions, a triple hook,
then the Rollup outro. Powered by HyperFrames + GSAP.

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

Setup is idempotent. It installs:

- `uv` and a managed Python 3.12 in `.tools/`
- a project venv in `.venv/` from `pyproject.toml` / `uv.lock`
- `torch` / `torchaudio` (for forced word alignment)
- official Node.js 22 LTS in `.tools/node`
- npm packages from `package.json` / `package-lock.json` (HyperFrames 0.9.94, GSAP)
- Playwright Chromium in `.tools/playwright`
- portable `ffmpeg` / `ffprobe` in `.tools/ffmpeg`

Copy `.env.example` to `.env` only when a job will call ElevenLabs. Setup itself
does not need a key.

Then load the local tools:

```bash
# Windows PowerShell
. .\.tools\env.ps1

# macOS / Linux
source .tools/env.sh
```

`scripts/tooling.py` resolves the same paths automatically.

## Quick start

```bash
python scripts/test_smoke.py
python scripts/beats.py --transcript transcript.json --beats beats.json --out .
python scripts/captions.py --transcript transcript.json --out . --config capcfg.json
python scripts/scenes.py --spec spec.json --beats beats.resolved.json --out .
python scripts/qc.py static --project .
npx --no-install hyperframes render --quality delivery -w 8 -o renders/master.mp4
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
| `scripts/tooling.py` | local ffmpeg / node / hyperframes resolver |
| `scripts/` | beats, captions, scenes, QC, encode, alignment, SFX, logos |
| `references/` | research, script, look, composition, audio, QC, tools |
| `assets/` | fonts, brand bug, sound library |
| `logos/`, `backgrounds/` | logo and photo libraries with manifests |
| `pyproject.toml`, `uv.lock` | pinned Python deps |
| `package.json`, `package-lock.json` | pinned Node deps |
| `.env.example` | optional API keys |

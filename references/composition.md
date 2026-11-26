# Composition — the HyperFrames contract this skill is built on

The short is an HTML document with a paused GSAP timeline, rendered frame by frame.
That contract is what makes the render deterministic: the same file produces the same
pixels, every time.

Docs: https://github.com/heygen-com/hyperframes

## Project shape

```
index.html                  the root: scene hosts, captions host, audio, brand bug
compositions/<beat>.html    one sub-composition per beat, styles inside <template>
assets/                     vo.mp3, sfx/*.wav, fonts/*.ttf, brand/*.png
transcript.json             word-level timings
beats.resolved.json         every beat's start and duration, from the voice
spec.json                   what is on each beat (the only file you author per job)
scenes.json                 what the generator built
```

Root composition:

```html
<div id="root" data-composition-id="MyVertical" data-start="0"
     data-duration="77.39" data-width="1080" data-height="1920" data-fps="30">

  <div id="h-hook" data-composition-id="hook"
       data-composition-src="compositions/hook.html"
       data-start="0" data-duration="5.72"
       data-track-index="1" data-track-kind="graphics"></div>

  <div id="captions" data-composition-id="captions"
       data-composition-src="compositions/captions.html"
       data-start="0" data-duration="77.39"
       data-track-index="90" data-track-kind="captions"></div>

  <audio id="vo" class="clip" data-start="0" data-duration="77.244"
         data-track-index="95" data-volume="1" src="assets/vo.mp3"></audio>
</div>
<script>
  window.__timelines["MyVertical"] = gsap.timeline({ paused: true });
</script>
```

## The rules that break a render

| Rule | Symptom when broken |
|---|---|
| Host id, scene `data-composition-id` and `window.__timelines[key]` all match | each render waits 45 s per scene, then shows a static frame |
| Scene files wrap everything in `<template>` | styles and scripts outside it are silently dropped |
| A scene root is styled as `#root`, sized `inset: 0` | the scene collapses or blanks |
| `fromTo`, never `from` | the start state is recorded once and drifts on seek-back |
| Never `tl.add()` a scene timeline to the root | nesting seeks it twice |
| Every timed element is a `.clip` with `data-start` + `data-duration` | it never appears, or appears forever |
| Animate a child of a `.clip`, never the clip itself | the element vanishes mid-tween |
| No `Date.now()`, timers, `Math.random()`, network calls | the render is not reproducible |
| Every `<audio>` has an `id`; video with sound needs `data-has-audio="true"` | silent output, or a lint failure |
| `data-duration` on media matches the file, not a rounded guess | the slot is silently shortened |
| The root `data-duration` covers every clip | the tail is cut |

## What the generators own

You author one file per job: `spec.json`. Everything else is generated, so a fix in a
generator applies to every future film.

```
beats.json  + transcript.json  --beats.py-->   beats.resolved.json
transcript.json + fixes.json   --captions.py-> compositions/captions.html
spec.json + beats.resolved.json --scenes.py--> index.html + compositions/*.html
```

## Scene types the generator builds

| Type | What it draws | Used for |
|---|---|---|
| `hook` | two-line box, a line chart with dots, an accent chip, a stamp | beats 1 and 13 |
| `bars` | 2-4 labelled horizontal bars | damage across indices, forecast vs now |
| `counter` | 2-3 big labelled values | give-back points, an asset level |
| `step` | a vertical rail with 2-4 staged values | a price ladder |
| `gauge` | a half-circle with ticks and a needle | a rate vs its target |
| `prob` | a horizontal probability bar with a chip | odds of a decision |
| `stack` | stacked unit blocks | "a point of hikes" as four 25 bp blocks |
| `quote` | a credited quote card | one sentence, attributed |

Each carries `text` (the beat line) and `source` (the source line) from the spec. The
generator places both inside the safe rect and fails the build if a type is unknown.

## Adding a scene type

1. Write `build_<type>(scene) -> (markup, timeline_js)` in `scripts/scenes.py`.
2. Add its CSS to `scene_css()`.
3. Register it in `BUILDERS`.
4. Add the number it needs to `spec.json` and re-run `scenes.py`.
5. `check` must pass before it is used in a delivery.

Keep every tween relative to the scene's own clock: a scene's timeline starts at 0 on
its host's `data-start`, so an offset in absolute seconds is always wrong.

## The outro

The render covers the VO segment only. The outro is appended afterwards with ffmpeg,
because it must be **unchanged**: same frames, same audio, hard cut, no overlay.

```bash
# letterbox 16:9 into 1080x1920 at y 656, conform to the master's specs
ffmpeg -y -i outro.mp4 \
  -vf "scale=1080:608:force_original_aspect_ratio=decrease,pad=1080:1920:0:656:color=black" \
  -r 30 -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -profile:v high \
  -c:a aac -b:a 192k -ar 48000 -ac 2 outro_norm.mp4

printf "file '%s'\nfile '%s'\n" "master.mp4" "outro_norm.mp4" > concat.txt
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy -movflags +faststart final.mp4
```

`-c copy` on the concat means the master is not re-encoded a second time, which is
what keeps the text edges crisp.

## Choosing a HyperFrames build

Pin the version in the project (`npx hyperframes@0.9.94`). Do not upgrade mid-job. If
the CLI reports a newer version, finish the film on the pin and note it.

## Ending modes (2026-11-25)

`ending: "designed"` appends the outro or end scene. `ending: "none"` ends on the last VO line
plus a 0.3-0.5 s tail with an audio fade. In none mode the loop beats ("The rally is gone." /
"Is the Fed next?") are VO, not an outro, so they stay. See SKILL.md "Ending is optional".

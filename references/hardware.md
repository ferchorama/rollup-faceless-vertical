# Hardware policy — use the GPU wherever it measurably wins

Measured on the reference machine (Windows 11, RTX 3060 12 GB, driver 621.40,
FFmpeg 8.0.1, Node 24, Python 3.12). Re-measure on a new machine before trusting
any number here; the rule is *measured*, not *assumed*.

## The rule

Use the GPU when it is faster **and** the output is not worse. "Faster" is a
measured wall-clock number on this job, not a guess from the spec sheet. When a
GPU pass is slower or softer at the size you need, the CPU is the correct
answer and the skill says so out loud instead of doing it anyway.

## What was measured

### Encoding: libx264 vs h264_nvenc (RTX 3060)

| Job | libx264 (CRF 16, medium) | h264_nvenc (p5, VBR cq 19) | Winner |
|---|---|---|---|
| 8 s, flat motion-graphics plate, 1080x1920 | **0.80 s** | 1.93 s | CPU |
| 84 s, same plate looped | **6.70 s** | 15.81 s | CPU |
| 84 s, dense `testsrc2` noise at 1080x1920 | **14.52 s** | 15.76 s | tie |
| 20 s, same content at 2160x3840 | 15.29 s | **12.79 s** | GPU (1.2x) |

Reading, and the reason it matters:

- At 1080p, `libx264 -preset medium` is already fast on this CPU class because the
  content is flat: few colours, hard edges, large dead areas. NVENC loses to its
  own session startup and rate-control overhead.
- NVENC only pulls ahead at 4K, and only by ~1.2x. The often-quoted "5-10x
  faster" is a comparison against `-preset slow` on dense live-action footage,
  not against `medium` on motion graphics.
- So the default deliverable encode is **libx264 CRF 16 med, 1080x1920**. Reach
  for `h264_nvenc` only for a 4K export or a long re-encode.

**Where the real time goes instead.** In a HyperFrames render of this short,
capture dominates: 270 frames took 10.2 s to capture and 0.03 s to encode. The
encoder is not the bottleneck at 1080p, which is the second reason not to
"optimise" it. Spend the effort on `--workers` and on not re-rendering.

### GPU capture (Chrome / WebGL)

`npx hyperframes check` and `render` probe the host GPU and reported
`hardware (NVIDIA GeForce RTX 3060, ANGLE D3D11)`, and the test render logged
`capture · hardware gpu`. This is the one place a GPU is unambiguously used and
worth having: WebGL scenes and shader transitions fall back to SwiftShader
(software) without it, which is many times slower. Keep `--browser-gpu` on
auto; never force `--no-browser-gpu` on a machine that has a GPU.

Note the CLI also prints `screenshot` capture mode on this build. That is the
capture path, not a software fallback; the log line to read is `hardware gpu`
vs `software gpu`.

### Transcription

| Path | Time for 77 s of speech |
|---|---|
| whisper `small.en` on CPU | **24.5 s** |
| whisper on CUDA | not available in this install (no CUDA-enabled runtime) |
| Parakeet (`hyperframes models install parakeet`) | see below |

Transcription is a once-per-video cost of about a third of the audio length, and
it is already the cheapest stage. It becomes worth accelerating only on
long-form work (a 60-minute episode is ~18 minutes of CPU whisper). For those,
install Parakeet first (`npx hyperframes models install parakeet`), which is both
faster and more accurate than whisper on English; it uses the GPU when a
CUDA-enabled runtime is present.

Do not hand-roll a CUDA Python stack to speed up a 25-second transcription. The
setup cost is larger than the saving on anything under about ten minutes of audio.

### Anything else worth a GPU

| Stage | GPU helps? | Action |
|---|---|---|
| HyperFrames capture (WebGL, shaders, 3D) | **yes, a lot** | keep browser GPU on auto |
| 4K export | yes, marginally | `-c:v h264_nvenc -preset p5 -rc vbr -cq 19 -b:v 0` |
| 1080p export | no | libx264 CRF 16 medium |
| Whisper on long audio | yes | Parakeet, or a CUDA whisper build |
| Whisper on a 60-90 s VO | no | CPU is 25 s, leave it |
| ffmpeg filters (scale, overlay, loudness) | mostly no | a handful of filters are CUDA-accelerated; the `-vf` chain here is not one of them, and `hwupload`/`hwdownload` round-trips usually cost more than they save at 1080p |
| Real-ESRGAN upscale of source footage | yes | not part of this pipeline; see the cold-open skill |

## How to check on a new machine

```bash
# is there a GPU the browser and encoder can use?
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
ffmpeg -hide_banner -encoders | grep -E "nvenc|qsv|amf"

# is it actually faster for THIS content? (8 s is enough to see the shape)
ffmpeg -y -i plate.mp4 -t 8 -c:v libx264  -crf 16 -preset medium -an x264.mp4
ffmpeg -y -i plate.mp4 -t 8 -c:v h264_nvenc -preset p5 -rc vbr -cq 19 -b:v 0 -an nv.mp4
```

If the two files are within ~10% in size and the NVENC one is not at least 1.3x
faster, use libx264. Record the numbers in this file when they change.

## What this skill does by default

- `render` → HyperFrames local, hardware capture auto, H.264 1080x1920, 30 fps.
- The delivered master → `ffmpeg -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p`.
- `h264_nvenc` → only offered, not default, for 4K.
- Transcription → `hyperframes transcribe --model small.en` on CPU.

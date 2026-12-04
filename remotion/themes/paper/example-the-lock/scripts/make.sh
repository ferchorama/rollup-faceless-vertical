#!/usr/bin/env bash
# Build one or both talent cuts of the WHITE (paper) version: flip src/data/variant.ts, type-check, GPU render (ANGLE), two-pass loudnorm
# NVENC encode to -14 LUFS, verify. Usage: bash scripts/make.sh andy|robbie|both [--stills t1,t2,...]
set -euo pipefail
cd "$(dirname "$0")/.."
SK="$(cd "$(dirname "$0")/../../../../.." && pwd)"   # the skill folder, wherever it is cloned
export PATH="$SK/.tools/node:$PATH"
F="$SK/.tools/ffmpeg/bin"
WHOS=$1; [ "$WHOS" = both ] && WHOS="andy robbie"
STILLS=${3:-}
for WHO in $WHOS; do
  echo "== $WHO"
  sed -i "s/export const WHO: 'andy' | 'robbie' = '[a-z]*';/export const WHO: 'andy' | 'robbie' = '$WHO';/" src/data/variant.ts
  npx tsc --noEmit
  if [ -n "$STILLS" ]; then node scripts/stills.mjs "$STILLS" | tail -1; continue; fi
  RAW="out/raw-$WHO.mp4"
  OUT="../white-v3-${WHO}.mp4"
  npx remotion render src/index.ts Main "$RAW" --codec=h264 --crf=14 --audio-codec=aac --gl=angle --concurrency=6 --log=error
  M=$("$F/ffmpeg" -hide_banner -i "$RAW" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | python -c "
import sys,json;t=sys.stdin.read();d=json.loads(t[t.rindex('{'):t.rindex('}')+1])
print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
  "$F/ffmpeg" -hide_banner -y -loglevel error -i "$RAW" -vf "scale=in_range=full:out_range=tv,format=yuv420p" \
    -c:v h264_nvenc -preset p5 -rc vbr -cq 19 -b:v 0 -profile:v high -color_range tv \
    -af "loudnorm=I=-14:TP=-1.5:LRA=11:$M:linear=true,aresample=48000" -c:a aac -b:a 256k -ar 48000 -movflags +faststart "$OUT"
  "$F/ffprobe" -v error -show_entries stream=codec_name,pix_fmt,width,height,r_frame_rate,sample_rate -show_entries format=duration -of compact "$OUT"
  "$F/ffmpeg" -hide_banner -i "$OUT" -af loudnorm=print_format=json -f null - 2>&1 | grep -E '"input_i"|"input_tp"'
done
sed -i "s/export const WHO: 'andy' | 'robbie' = '[a-z]*';/export const WHO: 'andy' | 'robbie' = 'andy';/" src/data/variant.ts

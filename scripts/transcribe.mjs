#!/usr/bin/env node
// Word-level transcript with Remotion's whisper.cpp wrapper. Usage: node scripts/transcribe.mjs --audio assets/vo.mp3 --out transcript.json [--model small.en]
// (no whisper? write transcript.json from the script text and let align_vo.py force-align it.)
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import {fileURLToPath} from "node:url";
import {createRequire} from "node:module";
import {spawnSync} from "node:child_process";
const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : d; };
const skill = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const req = createRequire(path.join(skill, "remotion", "package.json"));
const {installWhisperCpp, downloadWhisperModel, transcribe} = req("@remotion/install-whisper-cpp");
const VERSION = "1.5.5";
const model = arg("model", "small.en");
const dir = path.join(skill, ".tools", "whisper");
fs.mkdirSync(dir, {recursive: true});
const wav = path.join(os.tmpdir(), "rollup-vo16k.wav");
const ff = spawnSync(process.env.FFMPEG || "ffmpeg", ["-y", "-i", arg("audio"), "-ar", "16000", "-ac", "1", wav], {stdio: "inherit"});
if (ff.status !== 0) throw new Error("ffmpeg failed");
await installWhisperCpp({to: dir, version: VERSION});
await downloadWhisperModel({model, folder: dir});
const res = await transcribe({model, whisperPath: dir, whisperCppVersion: VERSION, inputPath: wav, tokenLevelTimestamps: true});
const words = [];
for (const item of res.transcription) for (const tk of item.tokens) {
  if (/^\[_.*_\]$/.test(tk.text.trim()) || !tk.text.trim()) continue;
  if (words.length && !tk.text.startsWith(" ")) { const w = words[words.length - 1]; w.text += tk.text; w.end = tk.offsets.to / 1000; }
  else words.push({text: tk.text.trim(), start: tk.offsets.from / 1000, end: tk.offsets.to / 1000});
}
fs.writeFileSync(arg("out", "transcript.json"), JSON.stringify(words.map((w) => ({...w, start: +w.start.toFixed(3), end: +w.end.toFixed(3)})), null, 1));
console.log(`transcript: ${words.length} words -> ${arg("out", "transcript.json")}`);

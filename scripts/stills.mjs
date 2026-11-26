#!/usr/bin/env node
// Stills of the film through Remotion (frames or seconds). Usage: node scripts/stills.mjs --project DIR --at 0,3,12,30 [--out shots]
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {createRequire} from "node:module";
const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : d; };
const project = path.resolve(arg("project", "."));
const out = path.resolve(project, arg("out", "shots"));
const rdir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "remotion");
const req = createRequire(path.join(rdir, "package.json"));
const {bundle} = req("@remotion/bundler");
const {renderStill, selectComposition} = req("@remotion/renderer");
const film = JSON.parse(fs.readFileSync(path.join(project, "film.json"), "utf8"));
const serveUrl = await bundle({entryPoint: path.join(rdir, "src", "index.ts"), publicDir: path.join(project, "public")});
const composition = await selectComposition({serveUrl, id: "Film", inputProps: film, chromiumOptions: {gl: "angle"}});
fs.mkdirSync(out, {recursive: true});
for (const s of arg("at", "0,3,12").split(",")) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(parseFloat(s) * film.fps));
  await renderStill({serveUrl, composition, inputProps: film, frame, output: path.join(out, `t${s}.png`), chromiumOptions: {gl: "angle"}});
  console.log(`still t=${s}s -> ${path.join(out, `t${s}.png`)}`);
}

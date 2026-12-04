import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const times = process.argv[2].split(',').map(Number);
const outDir = path.join(root, 'out/stills'); fs.mkdirSync(outDir, {recursive: true});
const serveUrl = await bundle({entryPoint: path.join(root, 'src/index.ts'), publicDir: path.join(root, 'public')});
const opts = {serveUrl, id: 'Main', chromiumOptions: {gl: process.platform === 'win32' ? 'angle' : 'swangle'}, ...(process.platform === 'win32' ? {} : {browserExecutable: '/usr/bin/google-chrome'})};
const composition = await selectComposition(opts);
for (const t of times) {
  const frame = Math.min(composition.durationInFrames - 1, Math.round(t * 30));
  const out = path.join(outDir, `t${t.toFixed(2)}.png`);
  await renderStill({...opts, composition, frame, output: out, scale: 0.5});
  console.log(out);
}

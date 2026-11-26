#!/usr/bin/env node
/*
 logo_audit.mjs - is every mark in the library transparent, and does it read on the dark plate?
 Rasterises each file in logos/manifest.json with sharp (no browser) and writes three facts into the manifest entry:
   transparent      no opaque background: the corners and the canvas border are clear
   dark_ink_share   share of ink pixels under 3:1 contrast against the #0F0A08 plate
   on_dark          transparent AND dark_ink_share < 0.25 -> placed bare, no light chip
 Usage: node scripts/logo_audit.mjs [--write]   (needs `npm ci` in remotion/: run setup first)
*/
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath} from "node:url";
import {createRequire} from "node:module";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const sharp = createRequire(path.join(ROOT, "remotion", "package.json"))("sharp");
const MAN = path.join(ROOT, "logos", "manifest.json");
const WRITE = process.argv.includes("--write");
const data = JSON.parse(fs.readFileSync(MAN, "utf8"));
const lin = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const L = (r, g, b) => 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
const bg = L(15, 10, 8);
const rows = [];
for (const [key, e] of Object.entries(data.logos)) {
  const rel = (e.files || [])[0]; if (!rel) continue;
  const file = path.join(ROOT, rel.replace(/\\/g, path.sep));
  if (!fs.existsSync(file)) { rows.push({key, error: "missing"}); continue; }
  const {data: d, info} = await sharp(file, {density: 300}).resize({width: 600}).ensureAlpha().raw().toBuffer({resolveWithObject: true});
  const w = info.width, h = info.height, a = (x, y) => d[(y * w + x) * 4 + 3];
  let border = 0, bn = 0;
  for (let x = 0; x < w; x += 3) { border += a(x, 0) > 200; border += a(x, h - 1) > 200; bn += 2; }
  for (let y = 0; y < h; y += 3) { border += a(0, y) > 200; border += a(w - 1, y) > 200; bn += 2; }
  let ink = 0, dark = 0;
  for (let i = 0; i < d.length; i += 16) if (d[i + 3] > 128) { ink++; if ((L(d[i], d[i + 1], d[i + 2]) + 0.05) / (bg + 0.05) < 3) dark++; }
  const transparent = Math.max(a(0, 0), a(w - 1, 0), a(0, h - 1), a(w - 1, h - 1)) < 16 && border / bn < 0.5;
  const share = +(dark / Math.max(1, ink)).toFixed(3);
  const on_dark = transparent && share < 0.25;
  rows.push({key, file: rel, transparent, dark_ink_share: share, on_dark});
  if (WRITE) Object.assign(e, {transparent, dark_ink_share: share, on_dark, audited: new Date().toISOString().slice(0, 19) + "Z"});
}
if (WRITE) fs.writeFileSync(MAN, JSON.stringify(data, null, 2) + "\n");
for (const r of rows) console.log(r.error ? `MISS ${r.key} ${r.error}` : `${r.on_dark ? "BARE " : r.transparent ? "CHIP " : "OPAQ "} ${r.key.padEnd(22)} transparent=${r.transparent} dark_ink=${r.dark_ink_share}  ${r.file}`);
console.log("\nBARE = transparent and legible on the dark plate; CHIP = transparent but dark ink; OPAQ = solid background");

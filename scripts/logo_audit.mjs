#!/usr/bin/env node
/*
 logo_audit.mjs - is every mark in the library transparent, and does it read on the dark plate?

 Renders each file in logos/manifest.json in headless Chrome on a transparent canvas and
 writes three facts back into the manifest entry:
   transparent      no opaque background: the four corners and the canvas border are clear
   dark_ink_share   share of ink pixels under 3:1 contrast against the #0B0B0F plate
   on_dark          transparent AND dark_ink_share < 0.25 -> placed bare, no light chip
 A mark that is transparent but dark (a black wordmark) is NOT recoloured: the renderer
 puts it on a light chip, and the report asks for the brand's own reversed (white) file.
 Usage: node scripts/logo_audit.mjs [--write]
*/
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createRequire } from "node:module";
import { pathToFileURL, fileURLToPath } from "node:url";
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const MAN = path.join(ROOT, "logos", "manifest.json");
const WRITE = process.argv.includes("--write");
function skillRoot() {
  return path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
}
function findPuppeteer() {
  const skill = skillRoot();
  const roots = [path.join(skill, "node_modules")];
  const nested = path.join(skill, "node_modules", "hyperframes", "node_modules");
  if (fs.existsSync(nested)) roots.push(nested);
  const cache = process.env.npm_config_cache || path.join(skill, ".tools", "cache", "npm");
  for (const base of [path.join(cache, "_npx"), path.join(os.homedir(), ".npm", "_npx")]) {
    if (!fs.existsSync(base)) continue;
    for (const d of fs.readdirSync(base)) {
      const nm = path.join(base, d, "node_modules");
      if (fs.existsSync(path.join(nm, "puppeteer-core"))) roots.push(nm);
    }
  }
  for (const nm of roots) {
    if (fs.existsSync(path.join(nm, "puppeteer-core"))) {
      return createRequire(path.join(nm, "x.js"))("puppeteer-core");
    }
  }
  throw new Error("overlap: puppeteer-core not found. Run setup.ps1 or ./setup.sh from the skill folder.");
}
function findChrome() {
  if (process.env.HF_CHROME && fs.existsSync(process.env.HF_CHROME)) return process.env.HF_CHROME;
  if (process.env.PUPPETEER_EXECUTABLE_PATH && fs.existsSync(process.env.PUPPETEER_EXECUTABLE_PATH)) {
    return process.env.PUPPETEER_EXECUTABLE_PATH;
  }
  const skill = skillRoot();
  const bases = [
    path.join(skill, ".tools", "playwright"),
    path.join(skill, ".tools", "cache", "hyperframes", "chrome"),
    path.join(skill, ".tools", "chrome"),
    path.join(os.homedir(), ".cache", "hyperframes", "chrome"),
  ];
  const names = /^(chrome|chromium|chrome-headless-shell)(\.exe)?$/;
  for (const base of bases) {
    if (!fs.existsSync(base)) continue;
    const stack = [base];
    while (stack.length) {
      const d = stack.pop();
      let entries;
      try { entries = fs.readdirSync(d, { withFileTypes: true }); } catch { continue; }
      for (const e of entries) {
        const p = path.join(d, e.name);
        if (e.isDirectory()) stack.push(p);
        else if (names.test(e.name)) return p;
      }
    }
  }
  throw new Error("overlap: no Chromium binary under .tools/playwright (run setup) or set HF_CHROME");
}



const data = JSON.parse(fs.readFileSync(MAN, "utf8"));
const browser = await findPuppeteer().launch({ executablePath: findChrome(), headless: true, args: ["--allow-file-access-from-files"] });
const page = await browser.newPage();
await page.setContent("<html><body style='background:transparent'></body></html>");
const rows = [];
for (const [key, e] of Object.entries(data.logos)) {
  const rel = (e.files || [])[0]; if (!rel) continue;
  const file = path.join(ROOT, rel.replace(/\\/g, path.sep));
  if (!fs.existsSync(file)) { rows.push({ key, error: "missing" }); continue; }
  const ext = path.extname(file).toLowerCase();
  const mime = ext === ".svg" ? "image/svg+xml" : ext === ".png" ? "image/png" : "image/webp";
  const b64 = fs.readFileSync(file).toString("base64");
  const m = await page.evaluate(async (src) => {
    const img = new Image(); img.src = src; await img.decode();
    const w = 600, h = Math.max(8, Math.round(600 * (img.naturalHeight || 100) / (img.naturalWidth || 100)));
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    const g = c.getContext("2d"); g.clearRect(0, 0, w, h); g.drawImage(img, 0, 0, w, h);
    const d = g.getImageData(0, 0, w, h).data;
    const a = (x, y) => d[(y * w + x) * 4 + 3];
    let border = 0, bn = 0;
    for (let x = 0; x < w; x += 3) { border += a(x, 0) > 200; border += a(x, h - 1) > 200; bn += 2; }
    for (let y = 0; y < h; y += 3) { border += a(0, y) > 200; border += a(w - 1, y) > 200; bn += 2; }
    const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    const L = (r, g2, b) => 0.2126 * lin(r) + 0.7152 * lin(g2) + 0.0722 * lin(b);
    const bg = L(11, 11, 15); let ink = 0, dark = 0;
    for (let i = 0; i < d.length; i += 16) if (d[i + 3] > 128) { ink++; if ((L(d[i], d[i + 1], d[i + 2]) + 0.05) / (bg + 0.05) < 3) dark++; }
    const corners = [a(0, 0), a(w - 1, 0), a(0, h - 1), a(w - 1, h - 1)];
    return { corners, border_opaque: border / bn, ink_share: ink / (d.length / 16), dark_ink_share: dark / Math.max(1, ink) };
  }, `data:${mime};base64,${b64}`);
  const transparent = Math.max(...m.corners) < 16 && m.border_opaque < 0.5;
  const on_dark = transparent && m.dark_ink_share < 0.25;
  rows.push({ key, file: rel, transparent, dark_ink_share: +m.dark_ink_share.toFixed(3), on_dark });
  if (WRITE) Object.assign(e, { transparent, dark_ink_share: +m.dark_ink_share.toFixed(3), on_dark, audited: new Date().toISOString().slice(0, 19) + "Z" });
}
await browser.close();
if (WRITE) fs.writeFileSync(MAN, JSON.stringify(data, null, 2) + "\n");
for (const r of rows) console.log(r.error ? `MISS ${r.key} ${r.error}` :
  `${r.on_dark ? "BARE " : r.transparent ? "CHIP " : "OPAQ "} ${r.key.padEnd(22)} transparent=${r.transparent} dark_ink=${r.dark_ink_share}  ${r.file}`);
console.log("\nBARE = transparent and legible on the dark plate; CHIP = transparent but dark ink (needs the brand's reversed file); OPAQ = solid background (find a transparent file)");

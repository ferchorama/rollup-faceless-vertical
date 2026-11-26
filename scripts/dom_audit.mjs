#!/usr/bin/env node
/*
 dom_audit.mjs - the layout gates on the real DOM, through Remotion.
 Renders stills of film.json (props `audit: true`, so BoxProbe logs every [data-box] rect), every --step seconds
 and 3 frames after each beat starts, then writes qc/overlap.json (safe zone, edge, overlaps, oval markers) and
 qc/logos.json (anchoring, slot, optical size per role) for qc.py.
 Usage: node scripts/dom_audit.mjs --project DIR [--step 0.5]   (run from remotion/)
*/
import fs from "node:fs";
import path from "node:path";
import {fileURLToPath, pathToFileURL} from "node:url";
import {createRequire} from "node:module";

const arg = (k, d) => { const i = process.argv.indexOf("--" + k); return i > 0 ? process.argv[i + 1] : d; };
const project = path.resolve(arg("project", "."));
const step = parseFloat(arg("step", "0.5"));
const here = path.dirname(fileURLToPath(import.meta.url));
const rdir = path.resolve(here, "..", "remotion");
const req = createRequire(path.join(rdir, "package.json"));
const {bundle} = req("@remotion/bundler");
const {renderStill, selectComposition, openBrowser} = req("@remotion/renderer");

const film = JSON.parse(fs.readFileSync(path.join(project, "film.json"), "utf8"));
film.audit = true;
const SAFE = {left: 120, top: 288, right: 888, lowerRight: 780, bottom: 1248};
const serveUrl = await bundle({entryPoint: path.join(rdir, "src", "index.ts"), publicDir: path.join(project, "public")});
const browser = await openBrowser("chrome", {chromiumOptions: {gl: "angle"}});
const comp = await selectComposition({serveUrl, id: "Film", inputProps: film, puppeteerInstance: browser});

const frames = new Set();
for (let t = 0.3; t < film.total - 0.05; t += step) frames.add(Math.round(t * film.fps));
film.scenes.forEach((s) => { frames.add(Math.round(s.start * film.fps) + 3); frames.add(Math.round((s.start + 2.4) * film.fps)); });
const list = [...frames].filter((f) => f < comp.durationInFrames).sort((a, b) => a - b);

const findings = [], logoFindings = [];
let logos = 0; const roleSizes = {};
const sceneAt = (f) => film.scenes.find((s) => f / film.fps >= s.start && f / film.fps < s.end) ?? film.scenes.at(-1);
const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
const SKIP_PAIRS = new Set(["brand|captions", "brand|disclaimer"]);
for (const f of list) {
  let rec = null;
  await renderStill({serveUrl, composition: comp, inputProps: film, frame: f, output: path.join(project, "qc", "audit.jpg"),
    imageFormat: "jpeg", puppeteerInstance: browser, chromiumOptions: {gl: "angle"},
    onBrowserLog: (l) => { if (l.text.startsWith("__RBOX__")) rec = JSON.parse(l.text.slice(8)); }});
  if (!rec) continue;
  const sc = sceneAt(f).beat;
  const vis = rec.boxes.filter((b) => b.o > 0.3 && b.w > 1 && b.h > 1);
  for (const b of vis) {
    if (["captions", "brand", "disclaimer"].includes(b.kind)) continue;
    if (b.kind === "logo" || b.kind === "chart") {}
    const right = b.y < 840 ? SAFE.right : SAFE.lowerRight;
    if (b.x < SAFE.left - 4 || b.x + b.w > right + 4 || b.y < SAFE.top - 6 || b.y + b.h > SAFE.bottom + 4)
      findings.push({severity: "FAIL", kind: "edge-safe", scene: sc, first: f / film.fps, last: f / film.fps, a: b.id, b: `${Math.round(b.x)},${Math.round(b.y)},${Math.round(b.w)}x${Math.round(b.h)}`});
  }
  for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
    const a = vis[i], b = vis[j];
    if (SKIP_PAIRS.has(`${a.kind}|${b.kind}`) || a.kind === "chart" || b.kind === "chart" || a.kind === "row" && b.kind !== "caption" && b.kind !== "logo") continue;
    if (a.id.startsWith("logo") && String(b.id) === `${a.host}`) continue;
    if (hit(a, b)) findings.push({severity: "FAIL", kind: "box", scene: sc, first: f / film.fps, last: f / film.fps, a: a.id, b: b.id});
  }
  for (const c of rec.circles) if (Math.abs(c.w - c.h) > 1) findings.push({severity: "FAIL", kind: "marker-shape", scene: sc, a: `${c.w}`, b: `${c.h}`});
  if (f / film.fps - sceneAt(f).start > 2.0) for (const b of vis.filter((x) => x.kind === "logo")) {
    logos++;
    const role = b["logoRole"]; const size = Math.sqrt(b.w * b.h) / (b["slot"] === "free" ? 1 : 1);
    (roleSizes[role] ??= []).push(Math.round(size));
    const want = {hero: 160, secondary: 112}[role];
    if (want && Math.abs(size - want) / want > 0.1 && !b.chip) logoFindings.push({kind: "size", scene: sc, logo: b.id, msg: `${Math.round(size)} px vs ${want}`});
    if (want && size < (role === "hero" ? 150 : 100)) logoFindings.push({kind: "small", scene: sc, logo: b.id, msg: `${Math.round(size)} px`});
    if (b["slot"] === "free") logoFindings.push({kind: "unanchored", scene: sc, logo: b.id, msg: "free position"});
  }
}
await browser.close();
const uniq = (arr) => { const m = new Map(); for (const x of arr) { const k = `${x.kind}|${x.scene}|${x.a}|${x.b}|${x.logo}`; if (!m.has(k)) m.set(k, x); } return [...m.values()]; };
fs.mkdirSync(path.join(project, "qc"), {recursive: true});
fs.writeFileSync(path.join(project, "qc", "overlap.json"), JSON.stringify({findings: uniq(findings).map((x) => ({...x, kind: x.kind === "box" ? "text" : x.kind}))}, null, 1));
fs.writeFileSync(path.join(project, "qc", "logos.json"), JSON.stringify({logos, role_sizes: roleSizes, findings: uniq(logoFindings)}, null, 1));
console.log(`dom_audit: ${list.length} frames, ${findings.length} box findings, ${logoFindings.length} logo findings`);

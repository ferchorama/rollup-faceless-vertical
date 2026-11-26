#!/usr/bin/env node
/*
 overlap.mjs - the overlap gate. Mounts every beat of a HyperFrames project in headless
 Chrome, seeks its GSAP timeline densely (every --step s plus every tween start/end), and
 measures real glyph boxes (Range.getClientRects), images/logos, decorative glyphs that
 the CLI audit ignores (the terminal "> " prompt, the cursor), the brand bug, and the
 karaoke caption words active at that moment. It flags:

   text-text      two different text runs whose glyph boxes intersect
   text-image     a glyph box under/over a logo or image
   image-image    two logos/images intersecting
   glyph-decor    the prompt/cursor over a glyph
   caption        a caption word box intersecting any beat text, image or solid shape
   brand          beat content under the brand bug
   safe           beat text outside the platform-safe intersection

 Usage: node overlap.mjs --project DIR [--step 0.1] [--tol 3] [--json qc/overlap.json]
 Exit 1 when anything is flagged. Uses the puppeteer-core and chrome-headless-shell that
 `npx hyperframes@0.9.94` already installed; no new packages.
*/
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import { createRequire } from "node:module";
import { pathToFileURL, fileURLToPath } from "node:url";
import http from "node:http";

const args = Object.fromEntries(process.argv.slice(2).reduce((a, v, i, arr) => {
  if (v.startsWith("--")) a.push([v.slice(2), arr[i + 1] && !arr[i + 1].startsWith("--") ? arr[i + 1] : true]);
  return a; }, []));
const PROJECT = path.resolve(args.project || ".");
const STEP = parseFloat(args.step || "0.1");
const TOL = parseFloat(args.tol || "3");
const OUT = args.json ? path.resolve(PROJECT, args.json) : path.join(PROJECT, "qc", "overlap.json");
const SAFE = { top: 288, bottom: 1248, left: 120, rightUpper: 888, rightLower: 780, split: 840 };
// the brand box comes from the project spec (default 280 wide since 2026-11-25)
let BRAND = { top: 214, right: 96, width: 280 };
try { const sb = JSON.parse(fs.readFileSync(path.join(PROJECT, "spec.json"), "utf8")).brand || {};
      BRAND = { top: +sb.top || BRAND.top, right: +sb.right || BRAND.right, width: +sb.width || BRAND.width }; } catch {}
const DECOR_GLYPHS = ["#prompt", "#cursor"];
const ONLY = args.only ? String(args.only).split(",") : null;   // --only rsm,hook: audit just these beats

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


const index = fs.readFileSync(path.join(PROJECT, "index.html"), "utf8");
const gsapSrc = (index.match(/<script src="([^"]*gsap[^"]*)"/) || [])[1] || "https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js";
const brandSrc = (index.match(/id="brand"[\s\S]*?<img src="([^"]+)"/) || [])[1];
const hosts = [...index.matchAll(/data-composition-id="([^"]+)"\s+data-composition-src="([^"]+)"\s+data-start="([\d.]+)"\s+data-duration="([\d.]+)"/g)]
  .map(m => ({ id: m[1], src: m[2], start: +m[3], dur: +m[4] }));
const scenes = hosts.filter(h => h.id !== "captions" && (!ONLY || ONLY.includes(h.id)));
const capHost = hosts.find(h => h.id === "captions");

const inner = f => { const h = fs.readFileSync(path.join(PROJECT, f), "utf8"); const m = h.match(/<template>([\s\S]*)<\/template>/); return m ? m[1] : h; };

const puppeteer = findPuppeteer();
const browser = await puppeteer.launch({ executablePath: findChrome(), headless: true,
  args: ["--allow-file-access-from-files", "--disable-web-security", "--force-device-scale-factor=1"] });
// serve the project over http so @font-face and images load exactly as in the render;
// a file:// base silently falls back to system fonts and changes every line break
const MIME = { ".html": "text/html", ".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".js": "text/javascript", ".css": "text/css" };
let HARNESS = "";
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  if (u === "/__overlap.html") { res.writeHead(200, { "content-type": "text/html" }); return res.end(HARNESS); }
  const fp = path.join(PROJECT, u);
  if (!fp.startsWith(PROJECT) || !fs.existsSync(fp)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": MIME[path.extname(fp).toLowerCase()] || "application/octet-stream" });
  fs.createReadStream(fp).pipe(res);
});
await new Promise(r => server.listen(0, "127.0.0.1", r));
const ORIGIN = `http://127.0.0.1:${server.address().port}/`;
const page = await browser.newPage();
await page.setViewport({ width: 1080, height: 1920 });

const findings = new Map();
function add(kind, scene, a, b, t, box) {
  const key = `${kind}|${scene}|${a}|${b}`;
  const f = findings.get(key) || { kind, scene, a, b, first: t, last: t, samples: 0, box };
  f.last = t; f.samples++; findings.set(key, f);
}

for (const sc of scenes) {
  const html = `<!doctype html><html><head><base href="${ORIGIN}">
<meta charset="utf-8"><script src="${gsapSrc}"></script>
<style>*{margin:0;padding:0;box-sizing:border-box}html,body{width:1080px;height:1920px;overflow:hidden;background:#0B0B0F}
.mount{position:absolute;inset:0}</style></head><body>
<div class="mount" id="m-scene"></div><div class="mount" id="m-cap"></div></body></html>`;
  HARNESS = html;
  await page.goto(ORIGIN + "__overlap.html", { waitUntil: "load" });
  await page.evaluate(async (sceneHtml, capHtml, sceneId) => {
    window.__timelines = {};
    const mount = (el, h) => {
      el.innerHTML = h;
      for (const old of [...el.querySelectorAll("script")]) {
        const s = document.createElement("script");
        s.textContent = "{\n" + old.textContent + "\n}";
        old.replaceWith(s);
      }
    };
    mount(document.getElementById("m-scene"), sceneHtml);
    if (capHtml) mount(document.getElementById("m-cap"), capHtml);
    await document.fonts.ready;
    await Promise.all([...document.fonts].map(f => f.load().catch(() => null)));
    await document.fonts.ready;
    for (const img of document.images) if (!img.complete) await new Promise(r => { img.onload = img.onerror = r; });
  }, inner(sc.src), capHost ? inner(capHost.src) : "", sc.id);

  const times = await page.evaluate((id, dur, step) => {
    const tl = window.__timelines[id]; const ts = new Set();
    for (let t = 0; t < dur; t += step) ts.add(+t.toFixed(3));
    if (tl) for (const c of tl.getChildren(true, true, false)) {
      const s = c.startTime(), e = s + c.totalDuration();
      for (const x of [s, e - 0.001, e + 0.02]) if (x >= 0 && x < dur) ts.add(+x.toFixed(3));
    }
    ts.add(+(dur - 0.02).toFixed(3));
    return [...ts].sort((a, b) => a - b);
  }, sc.id, sc.dur, STEP);

  for (const t of times) {
    const res = await page.evaluate((id, t, gt, decorSel, brand, tol) => {
      const tlS = window.__timelines[id]; if (tlS) tlS.seek(t, false);
      const tlC = window.__timelines["captions"]; if (tlC) tlC.seek(gt, false);
      const sRoot = document.getElementById("m-scene"), cRoot = document.getElementById("m-cap");
      for (const [root, time] of [[sRoot, t], [cRoot, gt]])
        for (const c of root.querySelectorAll("[data-start][data-duration]")) {
          const s = +c.dataset.start, d = +c.dataset.duration;
          c.style.visibility = (time >= s && time < s + d) ? "" : "hidden";
        }
      const vis = el => { let o = 1;
        for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
          const cs = getComputedStyle(e);
          if (cs.display === "none" || cs.visibility === "hidden") return 0;
          o *= parseFloat(cs.opacity);
        } return o; };
      const ignored = el => !!el.closest("[data-layout-ignore]");
      const name = el => (el.id ? "#" + el.id : el.tagName.toLowerCase() + (el.className && typeof el.className === "string" ? "." + el.className.split(" ")[0] : ""));
      const label = (el, txt) => name(el) + (txt ? ` "${txt.slice(0, 28)}"` : "");
      const onScreen = r => r.right > 0 && r.bottom > 0 && r.left < 1080 && r.top < 1920 && r.width > 1 && r.height > 1;
      const texts = [], images = [], shapes = [], decor = [];
      const walker = document.createTreeWalker(sRoot, NodeFilter.SHOW_TEXT);
      for (let n; (n = walker.nextNode());) {
        const txt = n.textContent.trim(); if (!txt) continue;
        const el = n.parentElement; if (el.closest("script,style")) continue;
        if (ignored(el) || vis(el) < 0.08) continue;
        const rg = document.createRange(); rg.selectNodeContents(n);
        const fs = parseFloat(getComputedStyle(el).fontSize) || 16;
        for (const q of rg.getClientRects()) { if (!onScreen(q)) continue;
          // the range box is the font content area (ascent+descent), ~1.2em; ink is ~0.75em.
          const pad = Math.max(0, (q.height - 0.78 * fs) / 2);
          const r = { left: q.left, right: q.right, top: q.top + pad, bottom: q.bottom - pad, width: q.width, height: q.height - 2 * pad };
          texts.push({ el, who: label(el, txt), r, box: el.getBoundingClientRect() }); }
      }
      for (const el of sRoot.querySelectorAll("img, .logo")) {
        if (el.tagName.toLowerCase() === "img" && el.closest(".logo")) continue;
        if (ignored(el) || vis(el) < 0.08) continue;
        const host = el.closest(".logo") || el; const r = host.getBoundingClientRect();
        if (onScreen(r) && r.width * r.height < 0.5 * 1080 * 1920) images.push({ el: host, who: label(host, el.getAttribute("alt") || ""), r });
      }
      for (const el of sRoot.querySelectorAll("div,span")) {
        if (ignored(el) || vis(el) < 0.3) continue;
        const cs = getComputedStyle(el); const bg = cs.backgroundColor;
        if (!bg || bg === "transparent" || /rgba\([^)]*,\s*0(\.0+)?\)$/.test(bg) || cs.backgroundImage !== "none") continue;
        const r = el.getBoundingClientRect();
        if (onScreen(r) && r.width * r.height < 0.25 * 1080 * 1920) shapes.push({ el, who: label(el, ""), r });
      }
      for (const sel of decorSel) for (const el of sRoot.querySelectorAll(sel)) {
        if (vis(el) < 0.3) continue; const r = el.getBoundingClientRect();
        if (onScreen(r)) decor.push({ el, who: label(el, el.textContent.trim()), r });
      }
      const caps = [];
      for (const el of cRoot.querySelectorAll(".w")) {
        if (vis(el) < 0.08) continue; const r = el.getBoundingClientRect();
        if (onScreen(r)) caps.push({ el, who: `caption "${el.textContent.trim()}"`, r });
      }
      const ix = (a, b) => { const w = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        return w > tol && h > tol ? { x: Math.round(Math.max(a.left, b.left)), y: Math.round(Math.max(a.top, b.top)), w: Math.round(w), h: Math.round(h) } : null; };
      const related = (a, b) => a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el);
      const out = [];
      for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
        const a = texts[i], b = texts[j]; if (a.el === b.el) continue;
        const k = ix(a.r, b.r); if (k) out.push(["text-text", a.who, b.who, k]); }
      for (const a of texts) for (const b of images) { if (related(a, b)) continue;
        const k = ix(a.r, b.r); if (k) out.push(["text-image", a.who, b.who, k]); }
      for (let i = 0; i < images.length; i++) for (let j = i + 1; j < images.length; j++) {
        const k = ix(images[i].r, images[j].r); if (k && !related(images[i], images[j])) out.push(["image-image", images[i].who, images[j].who, k]); }
      for (const d of decor) for (const b of texts) { if (related(d, b)) continue;
        const k = ix(d.r, b.r); if (k) out.push(["glyph-decor", d.who, b.who, k]); }
      for (const c of caps) for (const b of [...texts, ...images, ...shapes]) {
        const k = ix(c.r, b.r); if (k) out.push(["caption", c.who, b.who, k]); }
      const img = document.querySelector("#brandprobe");
      const bh = brand.h; const br = { left: 1080 - brand.right - brand.width, right: 1080 - brand.right, top: brand.top, bottom: brand.top + bh };
      for (const b of [...texts, ...images]) { const k = ix(br, b.r); if (k) out.push(["brand", "brand bug", b.who, k]); }
      const seenSafe = new Set();
      for (const a of texts) { if (seenSafe.has(a.el)) continue; seenSafe.add(a.el);
        const g = a.el.getBoundingClientRect(); const r = { left: Math.max(g.left, a.r.left), right: Math.min(g.right, a.r.right), top: Math.max(g.top, a.r.top), bottom: Math.min(g.bottom, a.r.bottom) };
        const right = r.bottom > 840 ? 780 : 888;
        if (r.top < 288 - tol || r.bottom > 1248 + tol || r.left < 120 - tol || r.right > right + tol)
          out.push(["safe", a.who, `x${Math.round(r.left)}-${Math.round(r.right)} y${Math.round(r.top)}-${Math.round(r.bottom)}`, null]); }
      // edge (2026-11-25, the hook chart was cut off at the left edge): every visible content
      // element (glyphs, logos, chips, and SVG chart points / lines / markers) must sit inside
      // the frame (edge-frame) and inside the safe zone (edge-safe; text is covered by "safe").
      const gfx = [];
      for (const el of sRoot.querySelectorAll("svg circle, svg path, svg line, svg rect, svg polyline, svg polygon")) {
        if (ignored(el) || vis(el) < 0.3) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 1 && r.height < 1) continue;
        if (onScreen(r) && r.width * r.height < 0.5 * 1080 * 1920) gfx.push({ el, who: label(el, ""), r });
      }
      // marker-shape (2026-11-25, "the little circles are ovals"): every visible SVG circle
      // (chart point, head, marker) must render as a circle, bbox width == height within 1 px
      for (const el of sRoot.querySelectorAll("svg circle")) {
        if (ignored(el) || vis(el) < 0.3) continue;
        const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
        if (Math.abs(r.width - r.height) > 1) out.push(["marker-shape", label(el, ""), `${r.width.toFixed(1)}x${r.height.toFixed(1)} px (oval)`, null]);
      }
      const textEls = new Set(texts.map(x => x));
      const seenEdge = new Set();
      for (const a of [...texts, ...images, ...shapes, ...gfx]) {
        const key = textEls.has(a) ? a : a.el; if (seenEdge.has(key)) continue; seenEdge.add(key);
        const r = a.r; const where = `x${Math.round(r.left)}-${Math.round(r.right)} y${Math.round(r.top)}-${Math.round(r.bottom)}`;
        if (r.left < -0.5 || r.top < -0.5 || r.right > 1080.5 || r.bottom > 1920.5) { out.push(["edge-frame", a.who, where, null]); continue; }
        if (textEls.has(a)) continue;
        const right = r.bottom > 840 ? 780 : 888;
        if (r.top < 288 - tol || r.bottom > 1248 + tol || r.left < 120 - tol || r.right > right + tol)
          out.push(["edge-safe", a.who, where, null]);
      }
      // align (2026-11-25, "the 50% text is not aligned"): a label marked
      // data-align-to="#sel" must sit centred (or data-align="left|right") on that element
      // within 3 px, and members of one data-align-group must share a left, centre or right
      // edge within 4 px (data-baseline-group: a shared ink bottom within 3 px). Checked only
      // once everything involved is fully visible, so staggered entrances are not flagged.
      const ink = el => { const rs = [];
        const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
        for (let n; (n = w.nextNode());) { if (!n.textContent.trim()) continue;
          const rg = document.createRange(); rg.selectNodeContents(n);
          const fs = parseFloat(getComputedStyle(n.parentElement).fontSize) || 16;
          for (const q of rg.getClientRects()) { const pad = Math.max(0, (q.height - 0.78 * fs) / 2);
            rs.push({ left: q.left, right: q.right, top: q.top + pad, bottom: q.bottom - pad }); } }
        if (!rs.length) return el.getBoundingClientRect();
        return { left: Math.min(...rs.map(r => r.left)), right: Math.max(...rs.map(r => r.right)),
                 top: Math.min(...rs.map(r => r.top)), bottom: Math.max(...rs.map(r => r.bottom)) }; };
      const full = el => vis(el) >= 0.98;
      for (const el of sRoot.querySelectorAll("[data-align-to]")) {
        const tg = sRoot.querySelector(el.dataset.alignTo);
        if (!tg || !full(el) || !full(tg)) continue;
        const a = ink(el), b = tg.getBoundingClientRect(), mode = el.dataset.align || "center";
        const d = mode === "left" ? a.left - b.left : mode === "right" ? a.right - b.right
          : (a.left + a.right) / 2 - (b.left + b.right) / 2;
        const tol = el.dataset.alignTol ? +el.dataset.alignTol : 3;   // timeline dots on their rail: 1 px
        if (Math.abs(d) > tol) out.push(["align", label(el, el.textContent.trim()), `${mode} off ${el.dataset.alignTo} by ${d.toFixed(1)}px (tol ${tol})`, null]);
      }
      const grp = (attr) => { const g = {};
        for (const el of sRoot.querySelectorAll(`[${attr}]`)) { if (!full(el)) continue;
          (g[el.getAttribute(attr)] ||= []).push(el); } return g; };
      for (const [g, els] of Object.entries(grp("data-align-group"))) { if (els.length < 2) continue;
        const bs = els.map(ink); const sp = k => Math.max(...bs.map(k)) - Math.min(...bs.map(k));
        const best = Math.min(sp(b => b.left), sp(b => (b.left + b.right) / 2), sp(b => b.right));
        if (best > 4) out.push(["align", `group ${g}`, `no shared left/centre/right edge (best spread ${best.toFixed(1)}px)`, null]); }
      for (const [g, els] of Object.entries(grp("data-baseline-group"))) { if (els.length < 2) continue;
        const bs = els.map(ink); const sp = Math.max(...bs.map(b => b.bottom)) - Math.min(...bs.map(b => b.bottom));
        if (sp > 3) out.push(["align", `baseline ${g}`, `ink bottoms differ by ${sp.toFixed(1)}px`, null]); }
      return out;
    }, sc.id, t, +(sc.start + t).toFixed(3), DECOR_GLYPHS, { ...BRAND, h: Math.round(BRAND.width * 1420 / 5200) }, TOL);
    for (const [kind, a, b, box] of res) add(kind, sc.id, a, b, +(sc.start + t).toFixed(2), box);
  }
}
await browser.close();
server.close();

const FRAME = 1 / 30;
for (const f of findings.values()) {
  // a touch that lasts under ~2 frames while something slides in is a transient, not a layout
  f.severity = (f.last - f.first) < 2 * FRAME + 1e-6 && f.samples <= 2 ? "WARN" : "FAIL";
  if (f.kind === "safe" && f.severity === "FAIL" && f.samples < 3) f.severity = "WARN";
}
const list = [...findings.values()].sort((x, y) => x.first - y.first);
const fails = list.filter(f => f.severity === "FAIL");
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, JSON.stringify({ project: PROJECT, step: STEP, tolerance: TOL, fail: fails.length, warn: list.length - fails.length, findings: list }, null, 2));
for (const f of list) console.log(`${f.severity} ${f.kind.padEnd(12)} ${f.scene.padEnd(10)} ${f.first.toFixed(2)}-${f.last.toFixed(2)}s  ${f.a}  x  ${f.b}${f.box ? `  @${f.box.x},${f.box.y} ${f.box.w}x${f.box.h}` : ""}`);
console.log(`\noverlap: ${fails.length} FAIL, ${list.length - fails.length} WARN (transient) across ${scenes.length} beats, step ${STEP}s`);
process.exit(fails.length ? 1 : 0);


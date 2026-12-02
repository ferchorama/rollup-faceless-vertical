import React from 'react';
import {CAPS, Cap, SCENES} from '../data/timing';
import {useSec} from '../lib/ui';

/**
 * Rollup karaoke captions (rollup-karaoke-captions/references/style-spec.md), scaled to 1080x1920:
 * one centred line, Barlow Bold caps, white with a thin black outline; the word being spoken is black on a
 * #FEEB02 box (square corners, asymmetric padding 0.327 / 0.184 / 0.122 of cap). No shadow, no animation:
 * the type is static per page and only the box hops. Pages break on a >0.55 s gap, 8 words, or 86% of width.
 */
const H = 1920;
const W = 1080;
const CAP = Math.round(0.04537 * H); // 87 px
const SIZE = Math.round(CAP / 0.71); // Barlow Bold cap-height ratio (cap 49 @ 69 px)
const PAD_T = Math.round(0.3265 * CAP);
const PAD_B = Math.round(0.1837 * CAP);
const PAD_X = Math.round(0.1224 * CAP);
const OUT = Math.max(2, Math.round(0.0612 * CAP));
const MAXW = 0.86 * W;
const BASELINE = 1606; // inside the brief's caption zone (box 1491-1622), above the platform chrome
export const KARAOKE_FONT = 'BarlowKaraoke';
const YELLOW = '#FEEB02';

let ctx: CanvasRenderingContext2D | null = null;
const measure = (s: string, size: number) => {
  if (!ctx) ctx = document.createElement('canvas').getContext('2d');
  ctx!.font = `700 ${size}px ${KARAOKE_FONT}`;
  return ctx!.measureText(s).width;
};

type Page = {words: Cap[]; start: number; end: number};
let PAGES: Page[] | null = null;
const pages = (): Page[] => {
  if (PAGES && document.fonts.check(`700 ${SIZE}px ${KARAOKE_FONT}`)) return PAGES;
  const out: Page[] = [];
  let cur: Cap[] = [];
  const width = (ws: Cap[]) => measure(ws.map((w) => w.w).join(' '), SIZE) + PAD_X * 2;
  CAPS.forEach((c, i) => {
    const prev = CAPS[i - 1];
    const gap = prev ? c.a - prev.b : 0;
    const cut = SCENES.some((s) => prev && prev.a < s.start && c.a >= s.start);
    if (cur.length && (gap > 0.55 || prev.stop || cut || cur.length >= 8 || width([...cur, c]) > MAXW)) {
      out.push({words: cur, start: cur[0].a, end: 0});
      cur = [];
    }
    cur.push(c);
  });
  if (cur.length) out.push({words: cur, start: cur[0].a, end: 0});
  out.forEach((p, i) => {
    const last = p.words[p.words.length - 1];
    p.end = i + 1 < out.length ? Math.min(out[i + 1].start, last.b + 0.6) : last.b + 0.8;
  });
  PAGES = out;
  return out;
};

export const Captions: React.FC = () => {
  const t = useSec();
  const page = pages().find((p) => t >= p.start - 0.02 && t < p.end);
  if (!page) return null;
  let active = -1;
  page.words.forEach((w, i) => {
    if (t >= w.a - 0.02) active = i;
  });
  // a single word wider than the line (rare) is the only case that scales down: it can't wrap
  const lineW = measure(page.words.map((w) => w.w).join(' '), SIZE);
  const size = lineW > MAXW - PAD_X * 2 ? Math.floor(SIZE * ((MAXW - PAD_X * 2) / lineW)) : SIZE;
  const k = size / SIZE;
  return (
    <div style={{position: 'absolute', left: 0, width: W, top: BASELINE - Math.round(CAP * k) - Math.round(PAD_T * k), display: 'flex', justifyContent: 'center', whiteSpace: 'nowrap'}}>
      {page.words.map((w, i) => {
        const on = i === active;
        return (
          <span
            key={i}
            style={{
              display: 'inline-block',
              position: 'relative',
              fontFamily: KARAOKE_FONT,
              fontWeight: 700,
              fontSize: size,
              letterSpacing: '-0.01em',
              textTransform: 'uppercase',
              lineHeight: `${Math.round((CAP + PAD_T + PAD_B) * k)}px`,
              height: Math.round((CAP + PAD_T + PAD_B) * k),
              padding: `0 ${Math.round(PAD_X * k)}px`,
              marginRight: i < page.words.length - 1 ? Math.round(size * 0.22 - PAD_X * 2 * k) : 0,
              color: on ? '#000' : '#FFFFFF',
              background: on ? YELLOW : 'transparent',
              WebkitTextStroke: on ? '0' : `${OUT * 2 * k}px #000`,
              paintOrder: 'stroke fill',
            }}
          >
            <span style={{position: 'relative', top: Math.round(((PAD_T - PAD_B) / 2) * k) + Math.round(CAP * 0.06 * k)}}>{w.w}</span>
          </span>
        );
      })}
    </div>
  );
};

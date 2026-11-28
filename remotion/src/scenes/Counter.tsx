import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, MUTED} from '../lib/palette';
import {clamp01, lerp, power3Out, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {HostLogos} from '../components/Logos';

type Item = {label: string; prefix?: string; suffix?: string; to: number; decimals?: number; display_to?: string; value?: string; say?: string};

/**
 * Number beats as a slot machine: every digit is a reel that spins two turns and lands, left to right.
 *
 * Three arrangements (`scene.variant`), because one counter layout for every number is how a film
 * starts looking the same as the last one:
 *   rows    stacked rows, one reel per row (the original)
 *   hero    one number fills the band; the rest become small supporting rows
 *   split   two numbers side by side, before | after, on one baseline
 *
 * The ids (`crow0`, `crow1`, ...) are the spoken-order emphasis contract with build_film.py. Every
 * variant keeps them on the element that holds the item's label, so emphasis and logos still land.
 */
const fmt = (r: Item) =>
  (r.prefix ?? '') +
  Number(r.to).toLocaleString('en-US', {minimumFractionDigits: r.decimals ?? 0, maximumFractionDigits: r.decimals ?? 0}) +
  (r.suffix ?? '');

/** One number rendered as reels. `size` is px per digit cell. */
const Reels: React.FC<{text: string; size: number; color: string; at: number; t: number}> = ({text, size, color, at, t}) => {
  let digitIdx = 0;
  return (
    <div
      style={{
        fontFamily: FONT_HEAD, fontWeight: 900, height: size, lineHeight: 1, fontSize: size, color,
        fontVariantNumeric: 'tabular-nums', letterSpacing: '-2px', display: 'flex', alignItems: 'center', overflow: 'hidden',
      }}
    >
      {text.split('').map((ch, k) => {
        if (!/\d/.test(ch)) return <span key={k} style={{display: 'inline-block'}}>{ch}</span>;
        const j = digitIdx++;
        const d = Number(ch);
        const p = power3Out(clamp01((t - (at + 0.06 + j * 0.045)) / 0.95));
        const offset = -(2 * 10 + d) * size * p;
        return (
          <span key={k} style={{position: 'relative', display: 'inline-block', overflow: 'hidden', width: '0.6em', height: size, lineHeight: `${size}px`, verticalAlign: 'top'}}>
            <span style={{position: 'absolute', left: 0, top: 0, display: 'block', textAlign: 'center', width: '100%', transform: `translateY(${offset}px)`}}>
              {new Array(30).fill(0).map((_, c) => (
                <div key={c} style={{height: size, lineHeight: `${size}px`, textAlign: 'center'}}>{c % 10}</div>
              ))}
            </span>
          </span>
        );
      })}
    </div>
  );
};

/** The largest px size at which `text` fits `width`, so a long number never runs off the grid. */
const fit = (text: string, width: number, max: number, min = 70) => {
  const digits = Math.max(text.replace(/[^0-9]/g, '').length, 1);
  const others = text.replace(/[0-9]/g, '').length;
  const per = digits * 0.6 + others * 0.42;
  return Math.round(Math.max(min, Math.min(max, width / Math.max(per, 0.6))));
};

const Label: React.FC<{id: string; accent: string; text: string; size?: number}> = ({id, accent, text, size = 30}) => (
  <div style={{fontFamily: FONT_UI, fontWeight: 800, fontSize: size, letterSpacing: '0.04em', textTransform: 'uppercase', color: MUTED, lineHeight: `${size + 6}px`}}>
    <Emph id={id} accent={accent} style={{display: 'inline-block'}}>{text}</Emph>
  </div>
);

export const Counter: React.FC = () => {
  const {scene, t} = useScene();
  const rows = (scene.items as Item[]) ?? [];
  const accent = scene.accent;
  const variant = String(scene.variant ?? 'rows');
  const hdr = scene.logo_hdr ?? {};
  const hdrShift = (i: number) => Object.entries(hdr).reduce((a, [k, v]) => (Number(k) <= i ? a + Number(v) : a), 0);
  const guard = (r: Item, text: string) => {
    const want = r.display_to ?? r.value;
    if (want && text !== want) throw new Error(`counter '${r.label}' renders ${JSON.stringify(text)} but displays ${JSON.stringify(want)}`);
  };

  if (variant === 'hero') {
    const [head, ...rest] = rows;
    if (!head) return null;
    const text = fmt(head);
    guard(head, text);
    const size = fit(text, 654, 250);
    const at = 0.16;
    return (
      <>
        <div id="crow0" data-box="crow0" data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: 470 + hdrShift(0), opacity: clamp01((t - at) / 0.12)}}>
          <HostLogos host="crow0" />
          <Label id="crow0" accent={accent} text={head.label} size={34} />
          <div style={{transform: `translateY(${lerp(30, 0, tween(t, at, 0.3, power4Out))}px)`}}>
            <Reels text={text} size={size} color={accent} at={at} t={t} />
          </div>
        </div>
        {rest.slice(0, 3).map((r, k) => {
          const i = k + 1;
          const txt = fmt(r);
          guard(r, txt);
          const at2 = 0.9 + k * 0.22;
          const size2 = fit(txt, 420, 84, 48);
          return (
            <div key={i} id={`crow${i}`} data-box={`crow${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: 800 + k * 92 + hdrShift(i), borderTop: '1px solid rgba(255,255,255,0.12)', paddingTop: 8, opacity: clamp01((t - at2) / 0.14)}}>
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
                <Label id={`crow${i}`} accent={accent} text={r.label} size={26} />
                <Reels text={txt} size={size2} color={accent} at={at2} t={t} />
              </div>
            </div>
          );
        })}
      </>
    );
  }

  if (variant === 'split' && rows.length === 2) {
    const [a, b] = rows;
    const ta = fmt(a);
    const tb = fmt(b);
    guard(a, ta);
    guard(b, tb);
    const size = Math.min(fit(ta, 300, 170), fit(tb, 300, 170));
    const col = (r: Item, txt: string, i: number) => {
      const at = 0.16 + i * 0.42;
      return (
        <div key={i} id={`crow${i}`} data-box={`crow${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126 + i * 340, width: 314, top: 500 + hdrShift(i), opacity: clamp01((t - at) / 0.12)}}>
          <HostLogos host={`crow${i}`} />
          <Label id={`crow${i}`} accent={accent} text={r.label} size={26} />
          <div style={{transform: `translateY(${lerp(34, 0, tween(t, at, 0.3, power4Out))}px)`}}>
            <Reels text={txt} size={size} color={i === 1 ? accent : '#FFFFFF'} at={at} t={t} />
          </div>
        </div>
      );
    };
    return (
      <>
        {col(a, ta, 0)}
        {col(b, tb, 1)}
        <div data-layout-ignore style={{position: 'absolute', left: 440, top: 500, width: 2, height: 260, background: 'rgba(255,255,255,0.14)'}} />
      </>
    );
  }

  // rows (default)
  const size = Number(scene.size ?? 150);
  return (
    <>
      {rows.map((r, i) => {
        const text = fmt(r);
        guard(r, text);
        const y = 430 + i * 210 + hdrShift(i);
        const at = 0.16 + i * 0.34;
        const ent = tween(t, at, 0.3, power4Out);
        const digits = text.split('').filter((c) => /\d/.test(c)).length;
        const last = at + 0.06 + Math.max(digits - 1, 0) * 0.045 + 0.95;
        const recoil = t >= last && t < last + 0.16 ? -6 * Math.sin(clamp01((t - last) / 0.16) * Math.PI) : 0;
        return (
          <div key={i} id={`crow${i}`} data-box={`crow${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: y, borderBottom: '1px solid rgba(255,255,255,0.12)', paddingBottom: 16, opacity: clamp01((t - at) / 0.1), transform: `translateY(${lerp(34, 0, ent) + recoil}px)`}}>
            <HostLogos host={`crow${i}`} />
            <Label id={`crow${i}`} accent={accent} text={r.label} />
            <Reels text={text} size={size} color={accent} at={at} t={t} />
          </div>
        );
      })}
    </>
  );
};

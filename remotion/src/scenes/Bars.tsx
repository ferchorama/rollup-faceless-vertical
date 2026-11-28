import React from 'react';
import {useScene, useFilm} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK} from '../lib/palette';
import {backOut, clamp01, lerp, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {LOOKS} from '../themes/looks';
import {HostLogos} from '../components/Logos';

type Row = {label: string; display: string; value: number; say?: string};

/**
 * Comparison beats.
 *
 * `scene.variant` picks the arrangement. One horizontal bar chart for every comparison is the
 * most repeatable thing in the film, so there are three:
 *   rows      horizontal bars with a live cap (the original)
 *   columns   vertical columns on one baseline, values above, labels under
 *   lollipop  a thin stem to a dot, with the value on the dot's shoulder
 *
 * Every variant keeps `bar0`, `bar1`, ... on the element that holds the item's label (the
 * spoken-order emphasis contract) and one `data-box` per item, inside the safe band, so
 * overlap / edge / logos measure all three the same way.
 */
export const Bars: React.FC = () => {
  const film = useFilm();
  const {scene, t, fps} = useScene();
  const look = LOOKS[film.theme];
  const rows = (scene.rows as Row[]) ?? [];
  if (rows.length > 4) throw new Error('bars: four bars is the readable maximum');
  const scale = Number(scene.scale ?? 10);
  const stagger = Number(scene.stagger ?? 0.38);
  const variant = String(scene.variant ?? 'rows');
  const pctOf = (v: number) => Math.max(Math.min(Number(v) / scale, 1), 0.04);

  if (variant === 'columns') {
    const n = rows.length;
    const gap = 34;
    const w = Math.round((654 - gap * (n - 1)) / n);
    const baseY = 1040 - 96; // the columns stand on this line, labels below it
    const maxH = 400;
    return (
      <>
        <div data-layout-ignore style={{position: 'absolute', left: 126, top: baseY, width: 654, height: 2, background: 'rgba(255,255,255,0.18)'}} />
        {rows.map((r, i) => {
          const at = 0.14 + i * stagger;
          const pct = pctOf(r.value);
          const grow = tween(t, at, 0.55, backOut(1.7));
          const ent = tween(t, at - 0.06, 0.24, power4Out);
          const h = Math.round(maxH * pct * grow);
          return (
            <div
              key={i}
              id={`bar${i}`}
              data-box={`bar${i}`}
              data-kind="row"
              style={{
                position: 'absolute', zIndex: 3, left: 126 + i * (w + gap), width: w, top: 470, height: baseY - 470 + 96,
                opacity: clamp01((t - (at - 0.06)) / 0.12), transform: `translateY(${lerp(26, 0, ent)}px)`,
              }}
            >
              <HostLogos host={`bar${i}`} />
              <div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 46, color: scene.accent, fontVariantNumeric: 'tabular-nums'}}>
                {r.display}
              </div>
              <div style={{position: 'absolute', left: 0, bottom: 96, width: w, height: maxH, display: 'flex', alignItems: 'flex-end'}}>
                <div style={{width: '100%', height: h, background: scene.accent, borderRadius: '6px 6px 0 0'}} />
              </div>
              <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, fontFamily: FONT_UI, fontWeight: 800, fontSize: 26, lineHeight: '30px', letterSpacing: '0.03em', textTransform: 'uppercase', color: INK}}>
                <Emph id={`bar${i}`} accent={scene.accent} style={{display: 'inline-block'}}>{r.label}</Emph>
              </div>
            </div>
          );
        })}
      </>
    );
  }

  if (variant === 'lollipop') {
    // label and value share a left column; the stem starts to their right, so a long value
    // can never land on the dot (it did, once)
    const x0 = 300;
    const trackW = 354;
    return (
      <>
        {rows.map((r, i) => {
          const at = 0.14 + i * stagger;
          const pct = pctOf(r.value);
          const grow = tween(t, at, 0.5, backOut(1.6));
          const ent = tween(t, at - 0.06, 0.24, power4Out);
          const len = Math.round(trackW * pct * grow);
          return (
            <div
              key={i}
              id={`bar${i}`}
              data-box={`bar${i}`}
              data-kind="row"
              style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: 470 + i * 150, height: 128, opacity: clamp01((t - (at - 0.06)) / 0.12), transform: `translateX(${lerp(-24, 0, ent)}px)`}}
            >
              <HostLogos host={`bar${i}`} />
              <div style={{position: 'absolute', left: 0, top: 0, width: 262, fontFamily: FONT_UI, fontWeight: 800, fontSize: 28, lineHeight: '32px', letterSpacing: '0.03em', textTransform: 'uppercase', color: INK}}>
                <Emph id={`bar${i}`} accent={scene.accent} style={{display: 'inline-block'}}>{r.label}</Emph>
              </div>
              <div style={{position: 'absolute', left: 0, top: 34, fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 48, lineHeight: '52px', color: scene.accent, fontVariantNumeric: 'tabular-nums'}}>
                {r.display}
              </div>
              <div data-layout-ignore style={{position: 'absolute', left: x0, top: 58, width: trackW, height: 3, background: 'rgba(255,255,255,0.14)', borderRadius: 2}} />
              <div data-layout-ignore style={{position: 'absolute', left: x0, top: 57, width: len, height: 5, background: scene.accent, borderRadius: 3}} />
              <div
                data-layout-ignore
                style={{position: 'absolute', left: x0 + len - 10, top: 49, width: 20, height: 20, borderRadius: 10, background: scene.accent, opacity: grow}}
              />
            </div>
          );
        })}
      </>
    );
  }

  // rows (default)
  const gapY = ({2: 330, 3: 214, 4: 158} as Record<number, number>)[rows.length] ?? 158;
  const shake = scene.shake_last !== false;
  return (
    <>
      {rows.map((r, i) => {
        const at = 0.14 + i * stagger;
        const pct = pctOf(r.value);
        const fill = tween(t, at, 0.55, backOut(1.7));
        const ent = tween(t, at - 0.06, 0.24, power4Out);
        const trackO = clamp01((t - (0.1 + i * stagger * 0.5)) / 0.24);
        const cap = 1 - 0.65 * Math.abs(Math.sin(clamp01((t - (at + 0.6)) / 1.4) * Math.PI * 3.5 / 1)) * (t > at + 0.6 && t < at + 2 ? 1 : 0);
        const last = i === rows.length - 1;
        const f = Math.floor((t - (at + 0.55)) * fps);
        const sx = shake && last && f >= 0 && f < 3 ? (f % 2 ? 7 : -7) : 0;
        return (
          <div key={i} id={`bar${i}`} data-box={`bar${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: 440 + i * gapY, opacity: clamp01((t - (at - 0.06)) / 0.1), transform: `translateX(${lerp(-30, 0, ent) + sx}px)`}}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
              <Emph id={`bar${i}`} accent={scene.accent}>
                <span style={{fontFamily: FONT_UI, fontWeight: 800, fontSize: 32, letterSpacing: '0.03em', textTransform: 'uppercase', color: INK}}>{r.label}</span>
              </Emph>
              <span style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 64, color: scene.accent, fontVariantNumeric: 'tabular-nums', ...look.barVal}}>{r.display}</span>
            </div>
            <div style={{position: 'relative', marginTop: 20, width: 654, height: look.barH, opacity: trackO, ...look.barTrack}}>
              <div style={{position: 'absolute', left: 0, top: 0, height: look.barH, width: Math.round(654 * pct * fill), ...look.barFill(scene.accent)}}>
                {look.barCap !== 'none' ? (
                  <div style={{position: 'absolute', right: -look.barCapW / 2 - 3, top: -(look.barCapH - look.barH) / 2, width: look.barCapW, height: look.barCapH, background: look.barCap === 'accent' ? scene.accent : '#FFFFFF', opacity: 0.92 * cap}} />
                ) : null}
              </div>
            </div>
            <HostLogos host={`bar${i}`} />
          </div>
        );
      })}
    </>
  );
};

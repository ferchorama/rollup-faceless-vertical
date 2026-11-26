import React from 'react';
import {useFilm, useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI} from '../lib/palette';
import {map, rnd} from '../lib/anim';

/**
 * The theme's guaranteed motion. Two parts: `ThemeBack` lives on the parallax layers (it dollies with the
 * photo) and `ThemeOverlay` is flat decoration between the backdrop and the content. Both sit outside the
 * content bands and ignore layout checks: they can never cover a word.
 */
const TICKER = [
  'NASDAQ 22,713 -4.30', 'S&P 500 6,991 -2.92', 'SOX 7,842 -7.63', 'NVDA 141.61 -14.2', 'KOSPI 4,697 -6.16',
  'TAIEX 27,410 -4.80', 'BTC 58,400 -25.0', 'CORE PCE 3.3', 'FEDWATCH 97.8', 'SPX27 8,150',
];
const LEAF_COLS = ['#FF8A1F', '#E8442E', '#FFC23D', '#B5532A', '#FF6A3D'];

export const ThemeBack: React.FC<{accent: string}> = ({accent}) => {
  const film = useFilm();
  const {scene, t} = useScene();
  const dur = scene.duration;
  const p = t / Math.max(dur, 0.1);
  const ign = {'data-layout-ignore': true} as Record<string, boolean>;
  if (film.theme === 'terminal') {
    return (
      <div
        {...ign}
        style={{
          position: 'absolute', inset: '-10%', opacity: 0.2, pointerEvents: 'none', transform: `translateY(${p * 40}px)`,
          background: 'repeating-linear-gradient(to bottom, rgba(255,255,255,0.16) 0 1px, transparent 1px 4px)',
        }}
      />
    );
  }
  if (film.theme === 'poster') {
    const ghost = String(scene.ghost ?? '24');
    return (
      <>
        <div
          {...ign}
          style={{
            position: 'absolute', inset: '-15%', opacity: 0.16, transform: `translateY(${p * 54}px)`,
            backgroundImage: 'radial-gradient(#FFFFFF 1.2px, transparent 1.3px)', backgroundSize: '18px 18px',
          }}
        />
        <div
          {...ign}
          style={{
            position: 'absolute', left: -40, top: 640, fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 460,
            lineHeight: 0.8, color: accent, letterSpacing: '-20px', whiteSpace: 'nowrap',
            opacity: 0.1 * Math.min(1, p * 8), transform: `translateY(${map(p, 0, 1, 40, -40)}px)`,
          }}
        >
          {ghost}
        </div>
      </>
    );
  }
  if (film.theme === 'harvest') {
    const leaves = new Array(12).fill(0).map((_, i) => {
      const x = 40 + ((i * 89) % 1000);
      const start = (i * 0.37) % 1.5;
      const fall = dur + 0.6 - start;
      const q = Math.max(0, Math.min(1, (t - start) / fall));
      const y0 = (i * 131) % 700;
      const y = y0 + q * (900 + (i % 3) * 160);
      const dx = ((i * 47) % 160) - 80;
      const rot = (i * 41) % 360 + q * (220 + (i % 4) * 60);
      return (
        <div
          key={i}
          {...ign}
          style={{
            position: 'absolute', left: x, top: -60, width: 34, height: 34, borderRadius: '0 70% 0 70%',
            background: LEAF_COLS[i % LEAF_COLS.length], opacity: 0.3, filter: 'blur(0.6px)',
            transform: `translate(${dx * q}px, ${y}px) rotate(${rot}deg)`,
          }}
        />
      );
    });
    return (
      <>
        <div
          {...ign}
          style={{
            position: 'absolute', inset: '-10%',
            transform: `translate(${map(p, 0, 1, -40, 40)}px, ${map(p, 0, 1, 0, -30)}px) scale(${map(p, 0, 1, 1, 1.08)})`,
            background:
              'radial-gradient(ellipse 820px 640px at 20% 18%, rgba(255,150,40,0.30), transparent 70%), radial-gradient(ellipse 760px 700px at 85% 80%, rgba(200,50,30,0.30), transparent 72%)',
          }}
        />
        {leaves}
      </>
    );
  }
  // broadcast: two light sweeps (an id each, so one can never be mistaken for the other)
  const sweep = (start: number, key: string) => {
    const q = Math.max(0, Math.min(1, (t - start) / 1.5));
    const o = q <= 0 || q >= 1 ? 0 : q > 0.87 ? 1 - (q - 0.87) / 0.13 : 1;
    return (
      <div
        key={key}
        {...ign}
        style={{
          position: 'absolute', top: -200, left: 0, width: 220, height: 2400, opacity: o * 0.5,
          transform: `translateX(${map(q, 0, 1, -300, 1500)}px) rotate(18deg)`,
          background: `linear-gradient(90deg, transparent, ${accent}33, transparent)`,
        }}
      />
    );
  };
  return (
    <>
      {sweep(0.1, 's1')}
      {sweep(dur * 0.55, 's2')}
    </>
  );
};

export const ThemeOverlay: React.FC<{accent: string}> = ({accent}) => {
  const film = useFilm();
  const {scene, t} = useScene();
  const dur = scene.duration;
  const p = t / Math.max(dur, 0.1);
  const ign = {'data-layout-ignore': true} as Record<string, boolean>;
  if (film.theme === 'terminal') {
    const items = film.ticker && film.ticker.length ? film.ticker : TICKER;
    const strip = [...items, ...items];
    const closer = scene.type === 'closer';
    const blink = Math.floor(t / 0.24) % 2 === 0 ? 0.95 : 0;
    const brk = (style: React.CSSProperties, key: string) => (
      <div key={key} {...ign} style={{position: 'absolute', width: 34, height: 34, borderColor: accent, borderStyle: 'solid', borderWidth: 0, opacity: 0.8, ...style}} />
    );
    return (
      <>
        <div {...ign} style={{position: 'absolute', left: 0, right: 0, top: 1268, height: 44, overflow: 'hidden', borderTop: '1px solid rgba(255,255,255,0.14)', borderBottom: '1px solid rgba(255,255,255,0.14)'}}>
          <div style={{position: 'absolute', top: 0, left: 0, whiteSpace: 'nowrap', fontFamily: FONT_UI, fontWeight: 700, fontSize: 26, letterSpacing: '0.10em', lineHeight: '44px', color: accent, opacity: 0.85, transform: `translateX(${-1560 * Math.min(1, t / (dur * 0.9))}px)`}}>
            {strip.map((s, i) => (
              <span key={i} style={{paddingRight: 44}}>{s}</span>
            ))}
          </div>
        </div>
        {brk({left: 96, top: 190, borderLeftWidth: 2, borderTopWidth: 2}, 'tl')}
        {brk({right: 96, top: 190, borderRightWidth: 2, borderTopWidth: 2}, 'tr')}
        {brk({left: 96, bottom: 640, borderLeftWidth: 2, borderBottomWidth: 2}, 'bl')}
        {brk({right: 96, bottom: 640, borderRightWidth: 2, borderBottomWidth: 2}, 'br')}
        {!closer ? (
          <>
            <div {...ign} style={{position: 'absolute', left: 126, top: 304, width: 40, fontFamily: FONT_UI, fontWeight: 800, fontSize: 52, lineHeight: 1.05, color: accent}}>{'>'}</div>
            <div {...ign} style={{position: 'absolute', left: 172, top: 300, width: 16, height: 62, background: accent, opacity: blink, borderRadius: 1}} />
          </>
        ) : null}
      </>
    );
  }
  if (film.theme === 'poster') {
    const bar1x = t < 0.75 ? map(t, 0.05, 0.75, -420, 60) : 60 + map(t, 0.75, Math.max(dur, 1), 0, 90);
    return (
      <>
        <div {...ign} style={{position: 'absolute', left: -160, top: 1268, width: 1500, height: 54, background: accent, opacity: 0.85, transform: `translateX(${bar1x}px) rotate(-8deg)`}} />
        <div {...ign} style={{position: 'absolute', left: -160, top: 1352, width: 1500, height: 16, background: accent, opacity: 0.45, transform: `translateX(${map(p, 0, 1, 300, -120)}px) rotate(-8deg)`}} />
      </>
    );
  }
  if (film.theme === 'harvest') {
    const hasText = Boolean(scene.text);
    return (
      <>
        <div {...ign} style={{position: 'absolute', left: -200, width: 1600, top: 1290, height: 58, opacity: 0.85, transform: `translateX(${map(p, 0, 1, 0, -240)}px)`, background: 'repeating-linear-gradient(90deg, rgba(255,255,255,0) 0 22px, rgba(255,240,210,0.30) 22px 28px), repeating-linear-gradient(90deg, #8E2A17 0 60px, #C2541E 60px 120px, #E3A13A 120px 140px)'}} />
        <div {...ign} style={{position: 'absolute', left: -200, width: 1600, top: 1356, height: 10, background: accent, opacity: 0.6, transform: `translateX(${map(p, 0, 1, -200, 40)}px)`}} />
        {hasText ? (
          <div {...ign} style={{position: 'absolute', left: 126, top: 276, width: 180, height: 10, borderRadius: 5, background: `linear-gradient(90deg, ${accent}, #E8442E)`, transform: `scaleX(${Math.max(0.001, Math.min(1, (t - 0.12) / 0.45))})`, transformOrigin: '0% 50%'}} />
        ) : null}
      </>
    );
  }
  return null;
};

export const leafSeed = rnd;

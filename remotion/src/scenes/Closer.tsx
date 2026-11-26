import React from 'react';
import {Img, staticFile} from 'remotion';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK, MINT, RED} from '../lib/palette';
import {backOut, clamp01, lerp, power4Out, tween} from '../lib/anim';
import {KineticWords} from '../components/BeatText';

const DOT = 26;
type Dot = {up?: boolean; label?: string};

/** The warm close: short lines, the brand mark large, one dot per data point rising like confetti. Its own graphic type and photo, so it never reads as the hook. */
export const Closer: React.FC = () => {
  const {scene, t} = useScene();
  const lines = (scene.lines as string[]) ?? ['THANK YOU'];
  const lineAt = (scene.line_at as number[]) ?? [0.1, 0.5, 2.2, 2.6];
  const dots = (scene.dots as Dot[]) ?? [];
  const logo = String(scene.brand_logo ?? 'brand/the_rollup_logo_white_dropshadow.png');
  const lw = Number(scene.brand_w ?? 560);
  const brandAt = Number(scene.brand_at ?? 0.6);
  const bp = tween(t, brandAt, 0.5, backOut(1.8));
  const bobT = clamp01((t - brandAt - 0.5) / 4.8);
  const bob = t > brandAt + 0.5 ? -10 * (0.5 - 0.5 * Math.cos(bobT * Math.PI * 4)) : 0;
  const n = Math.max(dots.length, 1);
  const dotsTop = Number(scene.dots_top ?? 930);
  return (
    <>
      <div style={{position: 'absolute', zIndex: 3, left: 126, top: 300, width: 660}} data-box="closewrap" data-kind="text">
        {lines.map((ln, i) => {
          const at = i < 4 ? lineAt[i] ?? 0.1 + i * 0.4 : 0.1 + i * 0.4;
          const p = tween(t, at, 0.34, power4Out);
          return (
            <div key={i} id={`cl${i}`} style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 92, lineHeight: 0.98, letterSpacing: '-2.5px', textTransform: 'uppercase', width: 'fit-content', textShadow: '0 5px 0 rgba(0,0,0,0.4)', color: i % 2 === 0 ? INK : scene.accent, opacity: clamp01((t - at) / 0.12), transform: `translateY(${lerp(40, 0, p)}px) scale(${lerp(1.08, 1, p)})`}}>
              <KineticWords text={ln} at={at} stagger={0.06} />
            </div>
          );
        })}
      </div>
      <div id="closebrand" data-box="closebrand" data-kind="logo-brand" style={{position: 'absolute', zIndex: 3, width: lw, left: Number(scene.brand_left ?? 126), top: Number(scene.brand_top ?? 700), opacity: clamp01((t - brandAt) / 0.12), transform: `translateY(${bob}px) scale(${lerp(0.7, 1, bp)})`}}>
        <Img src={staticFile(logo)} style={{width: '100%', display: 'block', filter: 'drop-shadow(0 8px 28px rgba(0,0,0,0.6))'}} />
      </div>
      <div style={{position: 'absolute', inset: 0, zIndex: 2, pointerEvents: 'none'}} data-layout-ignore>
        {dots.map((d, i) => {
          const x = 150 + Math.round(((600 - DOT) * i) / Math.max(n - 1, 1));
          const top = dotsTop - (i % 3) * 18;
          const at = 0.15 + i * 0.12;
          const p = tween(t, at, 0.5, backOut(2));
          const dy = -18 - ((i * 37) % 30);
          const dx = ((i * 53) % 40) - 20;
          const drift = tween(t, at + 0.6, 3.6, (x) => 0.5 - Math.cos(x * Math.PI) / 2);
          return (
            <React.Fragment key={i}>
              <div style={{position: 'absolute', left: x, top, width: DOT, height: DOT, borderRadius: '50%', background: d.up ? MINT : RED, boxShadow: '0 0 18px rgba(255,255,255,0.25)', opacity: clamp01((t - at) / 0.1), transform: `translate(${dx * drift}px, ${lerp(160, 0, p) + dy * drift}px) scale(${p})`}} />
              <div style={{position: 'absolute', left: x + DOT / 2, top: top + 32, transform: `translate(calc(-50% + ${dx * drift}px), ${dy * drift}px)`, fontFamily: FONT_UI, fontWeight: 800, fontSize: 18, color: 'rgba(255,255,255,0.75)', whiteSpace: 'nowrap', opacity: clamp01((t - at - 0.2) / 0.3) * lerp(0.75, 0.35, drift) / 0.75}}>{String(d.label ?? '')}</div>
            </React.Fragment>
          );
        })}
      </div>
    </>
  );
};

import React from 'react';
import {useScene, useFilm} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK} from '../lib/palette';
import {backOut, clamp01, lerp, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {LOOKS} from '../themes/looks';
import {HostLogos} from '../components/Logos';

type Row = {label: string; display: string; value: number; say?: string};

export const Bars: React.FC = () => {
  const film = useFilm();
  const {scene, t, fps} = useScene();
  const look = LOOKS[film.theme];
  const rows = (scene.rows as Row[]) ?? [];
  if (rows.length > 4) throw new Error('bars: four bars is the readable maximum');
  const scale = Number(scene.scale ?? 10);
  const stagger = Number(scene.stagger ?? 0.38);
  const gap = ({2: 330, 3: 214, 4: 158} as Record<number, number>)[rows.length] ?? 158;
  const shake = scene.shake_last !== false;
  return (
    <>
      {rows.map((r, i) => {
        const at = 0.14 + i * stagger;
        const pct = Math.max(Math.min(Number(r.value) / scale, 1), 0.04);
        const fill = tween(t, at, 0.55, backOut(1.7));
        const ent = tween(t, at - 0.06, 0.24, power4Out);
        const trackO = clamp01((t - (0.1 + i * stagger * 0.5)) / 0.24);
        const cap = 1 - 0.65 * Math.abs(Math.sin(clamp01((t - (at + 0.6)) / 1.4) * Math.PI * 3.5 / 1)) * (t > at + 0.6 && t < at + 2 ? 1 : 0);
        const last = i === rows.length - 1;
        const f = Math.floor((t - (at + 0.55)) * fps);
        const sx = shake && last && f >= 0 && f < 3 ? (f % 2 ? 7 : -7) : 0;
        return (
          <div key={i} id={`bar${i}`} data-box={`bar${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: 440 + i * gap, opacity: clamp01((t - (at - 0.06)) / 0.1), transform: `translateX(${lerp(-30, 0, ent) + sx}px)`}}>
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

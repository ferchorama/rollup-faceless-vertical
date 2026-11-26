import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK, MUTED, YELLOW} from '../lib/palette';
import {backOut, clamp01, lerp, map, power3Out, tween} from '../lib/anim';

export const Prob: React.FC = () => {
  const {scene, t} = useScene();
  const pct = Number(scene.probability);
  const fill = power3Out(clamp01((t - 0.3) / 0.9));
  const lab = tween(t, 1.0, 0.24);
  const alt = tween(t, 1.2, 0.24);
  const chip = tween(t, 1.25, 0.24, backOut(2.2));
  const stripe = map(t, 1.25, 2.75, -140, 900);
  return (
    <div id="probwrap" data-box="probwrap" data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, top: 500, width: 654}}>
      <div style={{position: 'relative', width: 654, height: 84, background: '#2A2420'}}>
        <div style={{position: 'relative', height: 84, width: 654 * pct * fill, background: scene.accent, overflow: 'hidden'}}>
          <div style={{position: 'absolute', top: 0, left: 0, width: 90, height: 84, transform: `translateX(${stripe}px)`, background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.45), transparent)'}} />
        </div>
      </div>
      <div id="problab" data-box="problab" data-kind="text" style={{marginTop: 22, fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 54, color: INK, opacity: lab, transform: `translateY(${lerp(16, 0, lab)}px)`}}>{String(scene.label ?? '')}</div>
      <div id="probalt" data-box="probalt" data-kind="text" style={{marginTop: 8, fontFamily: FONT_UI, fontWeight: 700, fontSize: 28, color: MUTED, opacity: alt}}>{String(scene.alt ?? '')}</div>
      <div id="probchip" data-box="probchip" data-kind="chip" style={{position: 'absolute', right: 0, top: -70, background: YELLOW, color: '#000', fontFamily: FONT_UI, fontWeight: 900, fontSize: 32, padding: '9px 18px', borderRadius: 4, letterSpacing: '0.06em', opacity: clamp01(chip), transform: `scale(${lerp(1.5, 1, chip)})`}}>{String(scene.chip ?? '')}</div>
    </div>
  );
};

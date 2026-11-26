import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK, MUTED} from '../lib/palette';
import {clamp01, lerp, power3Out, tween} from '../lib/anim';
import {HostLogos} from '../components/Logos';

export const quoteSize = (q: string) => {
  const n = q.length;
  return n <= 90 ? 62 : Math.round(Math.max(46, 62 * Math.sqrt(90 / n)));
};

export const Quote: React.FC = () => {
  const {scene, t} = useScene();
  const quote = String(scene.quote ?? '');
  const p = tween(t, 0.08, 0.32, power3Out);
  const creditAt = Number(scene.credit_at ?? 1.8);
  const cp = tween(t, creditAt, 0.26);
  const mark = 1 + 0.1 * Math.abs(Math.sin(clamp01((t - 0.5) / 1.2) * Math.PI * 1.5)) * (t > 0.5 && t < 1.7 ? 1 : 0);
  return (
    <div id="qwrap" data-box="qwrap" data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, top: 392, width: 648, opacity: p, transform: `translateY(${lerp(30, 0, p)}px) scale(${lerp(0.97, 1, p)})`}}>
      <HostLogos host="qwrap" />
      <div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 170, lineHeight: 0.55, color: scene.accent, height: 112, paddingLeft: 34, transform: `scale(${mark})`, transformOrigin: '0% 60%'}}>“</div>
      <div data-box="qtext" data-kind="text" style={{fontFamily: FONT_HEAD, fontWeight: 800, fontSize: quoteSize(quote), lineHeight: 1.12, letterSpacing: '-0.8px', color: INK, opacity: clamp01((t - 0.2) / 0.4)}}>{quote}</div>
      <div id="qcredit" data-box="qcredit" data-kind="text" style={{position: 'relative', marginTop: 30, fontFamily: FONT_UI, fontWeight: 700, fontSize: 28, lineHeight: 1.35, color: MUTED, opacity: cp, transform: `translateY(${lerp(12, 0, cp)}px)`}}>
        {String(scene.credit ?? '')}
        <HostLogos host="qcredit" />
      </div>
    </div>
  );
};

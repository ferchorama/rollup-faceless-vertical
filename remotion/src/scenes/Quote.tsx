import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK, MUTED} from '../lib/palette';
import {clamp01, lerp, power3Out, tween} from '../lib/anim';
import {HostLogos} from '../components/Logos';
import {PersonQuote} from '../components/PersonQuote';

export const quoteSize = (q: string) => {
  const n = q.length;
  return n <= 90 ? 62 : Math.round(Math.max(46, 62 * Math.sqrt(90 / n)));
};

/**
 * A quote beat. Two forms, one type:
 *
 *  - a WRITTEN quote with no person on screen: the plain card (a document, a filing);
 *  - a NAMED PERSON: the house quotation format from references/quoting.md - kicker,
 *    `NAME · ROLE` attribution, the quote with one accent phrase swept to black-on-accent,
 *    a stat pill, and the bottom-anchored black-and-white cut-out portrait with its baked
 *    white keyline. A spec with `kicker` (or `portrait`/`mark`) selects it.
 */
export const Quote: React.FC = () => {
  const {scene, t, startFrame} = useScene();

  if (scene.kicker || scene.portrait || scene.mark) {
    return (
      <PersonQuote
        kicker={String(scene.kicker ?? '')}
        attribution={String(scene.attribution ?? scene.credit ?? '')}
        lines={(scene.lines as {text: string; accent?: string}[]) ?? []}
        pill={String(scene.pill ?? '')}
        portrait={scene.portrait ? String(scene.portrait) : undefined}
        mark={scene.mark ? String(scene.mark) : undefined}
        size={Number(scene.size ?? 100)}
        portraitH={Number(scene.portrait_h ?? 900)}
        from={startFrame}
      />
    );
  }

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

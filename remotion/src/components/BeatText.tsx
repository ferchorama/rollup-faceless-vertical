import React from 'react';
import {fitText} from '@remotion/layout-utils';
import {useFilm, useScene} from '../lib/ctx';
import {FONT_HEAD, INK} from '../lib/palette';
import {backOut, clamp01, lerp, power4Out, tween} from '../lib/anim';
import {LOOKS} from '../themes/looks';
import {treatmentOf} from '../lib/treatments';

/**
 * The beat line (64 / 56 / 48 px by length, text-wrap balance, top 300). Kinetic: every word springs in on
 * the voice's first spoken word of the beat (per-word rise + blur + a few degrees of rotation). The words
 * never move once they have landed, so the layout audit measures the final box.
 */
export const beatSize = (text: string, scale: number) => {
  const n = text.length;
  const size = n <= 26 ? 64 : n <= 36 ? 56 : 48;
  return Math.round(size * scale);
};

export const KineticWords: React.FC<{text: string; at: number; style?: React.CSSProperties; stagger?: number}> = ({text, at, style, stagger = 0.045}) => {
  const {t} = useScene();
  const words = text.split(' ');
  return (
    <>
      {words.map((w, i) => {
        const p = tween(t, at + i * stagger, 0.34, backOut(1.6));
        const o = clamp01((t - (at + i * stagger)) / 0.14);
        return (
          <React.Fragment key={i}>
            {i > 0 ? ' ' : null}
            <span
              style={{
                display: 'inline-block', opacity: o, transform: `translateY(${lerp(34, 0, p)}px) rotate(${lerp(-4, 0, p)}deg)`,
                filter: p < 1 ? `blur(${lerp(6, 0, power4Out(p))}px)` : undefined, ...style,
              }}
            >
              {w}
            </span>
          </React.Fragment>
        );
      })}
    </>
  );
};

export const BeatText: React.FC = () => {
  const film = useFilm();
  const {scene} = useScene();
  const text = String(scene.text ?? '');
  if (!text) return null;
  const look = LOOKS[film.theme];
  const treatment = treatmentOf(scene.treatment, film.default_treatment);
  const size = Math.round(beatSize(text, film.text_scale) * treatment.text.scale);
  const at = Number(scene.first_word_at ?? 0.1);
  return (
    <div
      data-box="beat-text"
      data-kind="text"
      data-treatment={treatment.label}
      style={{
        position: 'absolute', left: 126, top: treatment.text.top, width: 648, zIndex: 3, transformOrigin: '0% 50%',
        textWrap: 'balance', textAlign: treatment.text.align,
        fontFamily: FONT_HEAD, fontWeight: 900, fontSize: size, lineHeight: 1.02, letterSpacing: '-1.8px', textTransform: 'uppercase',
        color: INK, ...look.beatText, ...(look.beatText.fontSize ? {fontSize: look.beatText.fontSize} : {}),
      }}
    >
      <KineticWords text={text} at={at} />
    </div>
  );
};

/** Largest size at which `text` fits one line in `width` px (fitText, measured with the loaded face). */
export const fitOneLine = (text: string, width: number, min: number, max: number, weight = 900): number => {
  const {fontSize} = fitText({text, withinWidth: width, fontFamily: 'RollupBarlow', fontWeight: String(weight), letterSpacing: '-3px', textTransform: 'uppercase'});
  return Math.round(Math.max(min, Math.min(max, fontSize)));
};

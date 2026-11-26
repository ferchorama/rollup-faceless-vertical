import React from 'react';
import {useFilm, useScene} from '../lib/ctx';
import {clamp01} from '../lib/anim';

export const DIM = 0.35;
const EMPH_DUR = 0.22;

type State = {hl: number; sweepIn: number; sweepOut: number; opacity: number; spoken: boolean};

/**
 * Spoken-order emphasis. Every dim, un-dim and highlight is snapped to the word the voice says it on
 * (scene.emph, resolved from the transcript by build_film.py), never to typed seconds.
 *  - highlight (default): nothing ever dims; a translucent accent bar wipes behind the item's key number
 *    or label, the text lifts. No outline, no scale on text (subtle) or a 1.08 pop + glow (strong).
 *  - dialogue: the others dim, the spoken item un-dims, in spoken order.
 *  - none: every element stays at full opacity after its entrance.
 */
export const useEmph = (id: string): State => {
  const film = useFilm();
  const {scene, t} = useScene();
  const mode = (scene.emphasis_mode as string | undefined) ?? film.emphasis;
  const ev = scene.emph;
  const idx = ev.findIndex((e) => e.sel === id);
  const base: State = {hl: 0, sweepIn: 0, sweepOut: 0, opacity: 1, spoken: idx >= 0};
  if (mode === 'none' || ev.length === 0) return base;
  const at = idx >= 0 ? ev[idx].at : Infinity;
  const nextAt = idx >= 0 && idx + 1 < ev.length ? ev[idx + 1].at : Infinity;
  if (mode === 'highlight') {
    if (idx < 0) return base;
    const hold = Math.max(0.55, Math.min(nextAt - at, 1.6));
    const inP = clamp01((t - at) / 0.3);
    const outP = clamp01((t - (at + hold)) / 0.25);
    return {...base, hl: inP * (1 - outP), sweepIn: inP, sweepOut: outP};
  }
  // dialogue
  const first = ev[0].at;
  const pre = idx === 0 ? 0 : clamp01((t - first) / EMPH_DUR) * (idx > 0 ? 1 - clamp01((t - at) / EMPH_DUR) : 1);
  const post = nextAt === Infinity ? 0 : clamp01((t - nextAt) / EMPH_DUR);
  const op = 1 - (1 - DIM) * Math.max(pre, post);
  return {...base, opacity: op};
};

/** Wrap an item's key text with its emphasis. `bar` draws the highlighter sweep behind it. */
export const Emph: React.FC<{id: string; accent: string; children: React.ReactNode; style?: React.CSSProperties; bar?: boolean}> = ({
  id,
  accent,
  children,
  style,
  bar = true,
}) => {
  const film = useFilm();
  const {scene} = useScene();
  const e = useEmph(id);
  const strong = ((scene.highlight_strength as string | undefined) ?? film.highlight_strength) === 'strong';
  const mode = (scene.emphasis_mode as string | undefined) ?? film.emphasis;
  const lift = mode === 'highlight' ? 1 + (strong ? 0.3 : 0.15) * e.hl : 1;
  const scale = mode === 'highlight' && strong ? 1 + 0.08 * e.hl : 1;
  const barOn = bar && mode === 'highlight' && e.hl > 0;
  const barScale = e.sweepOut > 0 ? 1 - e.sweepOut : e.sweepIn;
  return (
    <div
      data-emph={id}
      style={{
        position: 'relative',
        isolation: 'isolate',
        opacity: mode === 'dialogue' ? e.opacity : 1,
        transform: `scale(${scale})`,
        transformOrigin: '0% 50%',
        filter: lift !== 1 ? `brightness(${lift})${strong ? ` drop-shadow(0 0 ${14 * e.hl}px ${accent})` : ''}` : undefined,
        ...style,
      }}
    >
      {barOn ? (
        <div
          data-layout-ignore
          style={{
            position: 'absolute',
            inset: '2px -12px',
            zIndex: -1,
            borderRadius: 8,
            background: accent,
            opacity: strong ? 0.4 : 0.3,
            transform: `skewX(-10deg) scaleX(${Math.max(barScale, 0.001)})`,
            transformOrigin: e.sweepOut > 0 ? '100% 50%' : '0% 50%',
          }}
        />
      ) : null}
      {children}
    </div>
  );
};

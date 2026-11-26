import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {useFilm} from '../lib/ctx';
import type {CapGroup} from '../lib/types';

/**
 * The skill's karaoke captions. `captions.py` writes the page plan and the word times (skill_captions.json),
 * this component only draws them.
 *  - One page visible at a time, opening 40 ms before its first word and closing 180 ms after its last word
 *    (or 40 ms before the next page).
 *  - Barlow ExtraBold 800, UPPERCASE, 76 px, letter-spacing -1 px, line-height 1.12, max 3 words a page.
 *  - Every word is an inline-block pill (padding 1px 7px, radius 3, margin 0 1px).
 *  - Inactive: white, 6 px black stroke (paint-order stroke fill), transparent pill.
 *  - Active (from the word's forced-alignment onset): black text on the accent pill, stroke removed.
 */
export const CAP = {size: 76, stroke: 6, accent: '#FFED00', ink: '#FFFFFF', activeInk: '#000000', left: 120, width: 660};

export const pageAt = (groups: CapGroup[], t: number): number => groups.findIndex((g) => t >= g.start && t < g.end);

export const SkillCaptions: React.FC = () => {
  const film = useFilm();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const groups = film.captions.groups;
  const gi = pageAt(groups, t);
  const g = gi >= 0 ? groups[gi] : null;
  return (
    <div
      data-box="captions"
      data-kind="caption"
      style={{
        position: 'absolute', left: CAP.left, top: film.caption_top, width: CAP.width, height: film.caption_height,
        display: 'flex', alignItems: 'flex-end', justifyContent: 'center', fontFamily: 'RollupBarlow, Barlow, sans-serif',
        fontWeight: 800, fontSize: CAP.size, lineHeight: 1.12, letterSpacing: '-1px', textTransform: 'uppercase',
        textAlign: 'center', overflow: 'visible', zIndex: 40,
      }}
    >
      {g ? (
        <div style={{width: '100%'}}>
          {g.words.map((w, i) => {
            const active = t >= w.at && t < w.off;
            return (
              <React.Fragment key={`${gi}-${i}`}>
                {i > 0 ? ' ' : null}
                <span
                  data-caption-word
                  data-active={active ? 1 : 0}
                  style={{
                    display: 'inline-block', padding: '1px 7px', borderRadius: 3, margin: '0 1px',
                    background: active ? CAP.accent : 'rgba(0,0,0,0)', color: active ? CAP.activeInk : CAP.ink,
                    WebkitTextStroke: `${active ? 0 : CAP.stroke}px #000`, paintOrder: 'stroke fill',
                  }}
                >
                  {w.text}
                </span>
              </React.Fragment>
            );
          })}
        </div>
      ) : null}
    </div>
  );
};

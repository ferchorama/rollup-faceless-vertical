import React from 'react';
import {useScene, useFilm} from '../lib/ctx';
import {FONT_HEAD, INK} from '../lib/palette';
import {backOut, clamp01, lerp, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {HostLogos} from '../components/Logos';
import {LOOKS} from '../themes/looks';

export const Stack: React.FC = () => {
  const film = useFilm();
  const look = LOOKS[film.theme];
  const {scene, t} = useScene();
  const blocks = (scene.blocks as string[]) ?? [];
  return (
    <div id="stackwrap" data-box="stackwrap" data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, top: 500, width: 648}}>
      <HostLogos host="stackwrap" />
      {blocks.map((b, i) => {
        const at = 0.24 + i * 0.24;
        const p = tween(t, at, 0.26, backOut(1.6));
        return (
          <div key={i} id={`sb${i}`} data-box={`sb${i}`} data-kind="row" style={{position: 'relative', height: 122, marginBottom: 18, background: 'rgba(255,255,255,0.06)', borderLeft: `10px solid ${scene.accent}`, display: 'flex', alignItems: 'center', paddingLeft: 28, fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 50, color: INK, letterSpacing: '0.02em', opacity: clamp01((t - at) / 0.1), transform: `translateY(${lerp(-30, 0, p)}px) scaleX(${lerp(0.8, 1, p)})`, transformOrigin: '0% 50%', ...look.sblock}}>
            <Emph id={`sb${i}`} accent={scene.accent}>
              <span>{b}</span>
            </Emph>
            <HostLogos host={`sb${i}`} />
          </div>
        );
      })}
    </div>
  );
};

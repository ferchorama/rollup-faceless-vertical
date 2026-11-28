import React from 'react';
import {Img, staticFile} from 'remotion';
import {useFilm} from '../lib/ctx';
import {FONT_COND} from '../lib/palette';

/** The Rollup bug (on for the whole VO, at least 270 px wide) and the always-on disclaimer under the caption band. */
export const Brand: React.FC = () => {
  const film = useFilm();
  return (
    <div data-box="brand" data-kind="brand" style={{position: 'absolute', top: film.brand.top, right: film.brand.right, width: film.brand.width, opacity: 0.95, zIndex: 45}}>
      <Img src={staticFile(film.brand.logo)} style={{width: '100%', display: 'block'}} />
    </div>
  );
};

export const Disclaimer: React.FC = () => {
  const film = useFilm();
  if (!film.disclaimer) return null;
  return (
    <div
      data-box="disclaimer"
      data-kind="disclaimer"
      style={{
        position: 'absolute', top: film.disclaimer_top, width: 'fit-content', maxWidth: 660,
        ...(film.disclaimer_center
          ? {left: '50%', transform: 'translateX(-50%)'}
          : {left: film.disclaimer_left}),
        fontFamily: FONT_COND, fontWeight: 700, fontSize: 28, lineHeight: '30px', letterSpacing: '0.01em',
        color: 'rgba(255,255,255,0.86)', textShadow: '0 1px 3px rgba(0,0,0,0.9)', whiteSpace: 'nowrap', padding: '0 10px',
        borderRadius: 4, background: 'rgba(0,0,0,0.55)', zIndex: 50,
      }}
    >
      {film.disclaimer}
    </div>
  );
};

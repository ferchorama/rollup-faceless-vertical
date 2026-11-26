import React from 'react';
import {Audio, Sequence, staticFile} from 'remotion';
import {useFilm} from '../lib/ctx';

/** Count uses per file; impact.wav at most once, every other file at most twice (qc.py timing enforces it too). */
export const sfxCounts = (hits: {src: string}[]) => {
  const c: Record<string, number> = {};
  for (const h of hits) c[h.src] = (c[h.src] ?? 0) + 1;
  return c;
};

export const Sfx: React.FC = () => {
  const film = useFilm();
  for (const [k, n] of Object.entries(sfxCounts(film.sfx))) {
    if (/(^|\/)impact\.wav$/.test(k) ? n > 1 : n > 2) throw new Error(`SFX budget broken: ${k} used ${n}x`);
  }
  return (
    <>
      {film.sfx.map((h, i) => (
        <Sequence key={i} from={Math.round(h.at * film.fps)} durationInFrames={Math.max(1, Math.round(h.duration * film.fps))} layout="none">
          <Audio src={staticFile(h.src)} volume={h.volume} />
        </Sequence>
      ))}
    </>
  );
};

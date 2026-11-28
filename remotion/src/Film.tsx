import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {TransitionSeries, linearTiming} from '@remotion/transitions';
import type {TransitionPresentation} from '@remotion/transitions';
import {slide} from '@remotion/transitions/slide';
import {fade} from '@remotion/transitions/fade';
import {wipe} from '@remotion/transitions/wipe';
import {clockWipe} from '@remotion/transitions/clock-wipe';
import {FilmContext} from './lib/ctx';
import {musicVolume} from './lib/audio';
import type {Film} from './lib/types';
import {useFontsReady} from './lib/fonts';
import {SceneView} from './scenes/SceneView';
import {SkillCaptions} from './components/SkillCaptions';
import {Brand, Disclaimer} from './components/Chrome';
import {Grain} from './components/Grain';
import {Sfx} from './components/Sfx';
import {BoxProbe} from './components/BoxProbe';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Presentation = TransitionPresentation<any>;

const presentationFor = (kind: string, w: number, h: number): Presentation => {
  switch (kind) {
    case 'fade':
      return fade();
    case 'wipe':
      return wipe({direction: 'from-left'});
    case 'clockWipe':
      return clockWipe({width: w, height: h});
    case 'slide-up':
      return slide({direction: 'from-bottom'});
    default:
      return slide({direction: 'from-right'});
  }
};

/** Frames where each beat starts. The voice is the clock: beats come from beats.resolved.json, never typed. */
export const boundaries = (film: Film): number[] => {
  const total = Math.ceil(film.total * film.fps);
  const b = film.scenes.map((s, i) => (i === 0 ? 0 : Math.round(s.start * film.fps)));
  b.push(total);
  return b;
};

/**
 * Scenes sit in a TransitionSeries (slide / fade / wipe / clockWipe, `transition.kind` and per-beat overrides).
 * Each transition is centred on the beat boundary, so every beat still starts exactly on its word:
 *   D_first = b1 + T/2,  D_i = (b_{i+1} + T/2) - (b_i - T/2),  D_last = total - (b_last - T/2).
 * Each scene is shifted back (`Sequence from={-start}`) so it sees the absolute film frame.
 */
const Scenes: React.FC<{film: Film}> = ({film}) => {
  const b = boundaries(film);
  const n = film.scenes.length;
  const T = Math.max(0, Math.floor(film.transition.frames / 2) * 2);
  if (T === 0 || n < 2) {
    return (
      <>
        {film.scenes.map((s, i) => (
          <Sequence key={s.beat} from={b[i]} durationInFrames={Math.max(1, b[i + 1] - b[i])} layout="none">
            <Sequence from={-b[i]} layout="none">
              <SceneView scene={s} />
            </Sequence>
          </Sequence>
        ))}
      </>
    );
  }
  const half = T / 2;
  const items: React.ReactNode[] = [];
  film.scenes.forEach((s, i) => {
    const seqStart = i === 0 ? 0 : b[i] - half;
    const end = i === n - 1 ? b[n] : b[i + 1] + half;
    items.push(
      <TransitionSeries.Sequence key={`s${s.beat}`} durationInFrames={Math.max(T + 1, end - seqStart)}>
        <Sequence from={-seqStart} layout="none">
          <SceneView scene={s} />
        </Sequence>
      </TransitionSeries.Sequence>,
    );
    if (i < n - 1) {
      const kind = film.transition.per[film.scenes[i + 1].beat] ?? film.transition.kind;
      items.push(
        <TransitionSeries.Transition
          key={`t${s.beat}`}
          presentation={presentationFor(kind, film.width, film.height)}
          timing={linearTiming({durationInFrames: T})}
        />,
      );
    }
  });
  return <TransitionSeries>{items}</TransitionSeries>;
};

export const FilmComposition: React.FC<Film> = (film) => {
  const ready = useFontsReady();
  return (
    <FilmContext.Provider value={film}>
      <AbsoluteFill style={{background: '#0F0A08'}}>
        {ready ? (
          <>
            <Scenes film={film} />
            <Grain />
            <Brand />
            <Disclaimer />
            <SkillCaptions />
            <BoxProbe />
          </>
        ) : null}
        <Audio src={staticFile(film.vo)} />
        {film.music ? <Audio src={staticFile(film.music)} volume={(f) => musicVolume(film, f)} /> : null}
        <Sfx />
      </AbsoluteFill>
    </FilmContext.Provider>
  );
};

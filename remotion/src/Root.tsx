import React from 'react';
import {Composition, staticFile} from 'remotion';
import {getAudioDurationInSeconds} from '@remotion/media-utils';
import {FilmComposition} from './Film';
import {AiCryptoPrompt} from './prompts/AiCryptoPrompt';
import {TOTAL as AICRYPTO_TOTAL} from './prompts/aicrypto.data';
import type {Film} from './lib/types';
import {stubFilm} from './lib/stub';

const MAX_TOTAL_S = 89; // platform window: the whole film (VO + tail, outro excluded) stays under 90 s

/**
 * calculateMetadata clamps the film to the VO limits: 61-81 s of VO with a designed outro, 61-89 s with no
 * outro, and never more than 89 s in total. Over the limit it fails the render: do not time-stretch the voice.
 */
export const calculateMetadata = async ({props}: {props: Film}) => {
  const film = props;
  let vo = film.vo_duration;
  if (film.vo && typeof window !== 'undefined') {
    try {
      vo = await getAudioDurationInSeconds(staticFile(film.vo));
    } catch {
      vo = film.vo_duration;
    }
  }
  const [lo, hi] = film.vo_limit;
  if (vo > hi + 0.05) throw new Error(`VO is ${vo.toFixed(2)} s, over the ${hi} s limit for ending "${film.ending}". Stop and report; never speed up the voice.`);
  if (vo < lo - 0.05) throw new Error(`VO is ${vo.toFixed(2)} s, under the ${lo} s minimum for a 60 s+ short.`);
  const seconds = Math.min(film.total, MAX_TOTAL_S);
  return {durationInFrames: Math.ceil(seconds * film.fps), fps: film.fps, width: film.width, height: film.height};
};

export const Root: React.FC = () => (
  <><Composition
    id="Film"
    component={FilmComposition}
    durationInFrames={90}
    fps={30}
    width={1080}
    height={1920}
    defaultProps={stubFilm as Film}
    calculateMetadata={calculateMetadata}
  />
  <Composition id="AiCrypto" component={AiCryptoPrompt} durationInFrames={Math.ceil(AICRYPTO_TOTAL * 30)} fps={30} width={1080} height={1920} />
  </>
);


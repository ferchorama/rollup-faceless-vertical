import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {FilmContext, SceneContext, useFilm} from '../lib/ctx';
import type {SceneSpec} from '../lib/types';
import {Backdrop} from '../components/Backdrop';
import {LightLeaks} from '../components/LightLeaks';
import {BeatText} from '../components/BeatText';
import {FreeLogos} from '../components/Logos';
import {LOOKS} from '../themes/looks';
import {bodyStyle, treatmentOf} from '../lib/treatments';
import {FONT_UI, SOURCE_Y} from '../lib/palette';
import {Hook} from './Hook';
import {Bars} from './Bars';
import {Counter} from './Counter';
import {Quote} from './Quote';
import {Step} from './Step';
import {Gauge} from './Gauge';
import {Prob} from './Prob';
import {Stack} from './Stack';
import {Closer} from './Closer';

const BY_TYPE: Record<SceneSpec['type'], React.FC> = {
  hook: Hook, bars: Bars, counter: Counter, quote: Quote, step: Step, gauge: Gauge, prob: Prob, stack: Stack, closer: Closer,
};

/**
 * One beat. `useCurrentFrame()` is the ABSOLUTE film frame here (Film shifts the sequence back to frame 0),
 * so `t` is simply seconds since the beat's own start and every effect sits on a word from the transcript.
 */
export const SceneView: React.FC<{scene: SceneSpec}> = ({scene}) => {
  const film = useFilm();
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const startFrame = Math.round(scene.start * fps);
  const t = (frame - startFrame) / fps;
  const look = LOOKS[film.theme];
  const treatment = treatmentOf(scene.treatment, film.default_treatment);
  const Body = BY_TYPE[scene.type];
  if (!Body) throw new Error(`unknown scene type '${scene.type}' for beat ${scene.beat}`);
  return (
    <SceneContext.Provider value={{scene, t, frame, fps, startFrame}}>
      <AbsoluteFill>
        <Backdrop />
        <LightLeaks />
        <AbsoluteFill>
          <BeatText />
          <div style={bodyStyle(treatment)}>
            <Body />
          </div>
          <FreeLogos />
          {scene.source ? (
            <div
              data-box="source"
              data-kind="text"
              style={{position: 'absolute', left: 126, bottom: 1920 - SOURCE_Y - 34, width: 654, zIndex: 3, fontFamily: FONT_UI, fontWeight: 600, fontSize: 28, lineHeight: 1.16, color: 'rgba(255,255,255,0.62)', ...look.src}}
            >
              {look.srcPrefix}
              {String(scene.source)}
            </div>
          ) : null}
        </AbsoluteFill>
      </AbsoluteFill>
    </SceneContext.Provider>
  );
};

export {FilmContext};



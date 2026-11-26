import React from 'react';
import {AbsoluteFill, random, staticFile, useCurrentFrame} from 'remotion';

/** Film grain over the stage (never over captions): a tiled noise PNG with a new random offset every frame, plus a vignette. */
export const Grain: React.FC = () => {
  const frame = useCurrentFrame();
  const dx = random(`gx${frame}`) * 256;
  const dy = random(`gy${frame}`) * 256;
  return (
    <AbsoluteFill style={{pointerEvents: 'none'}} data-layout-ignore>
      <div
        style={{
          position: 'absolute', inset: -256, backgroundImage: `url(${staticFile('fx/grain.png')})`, backgroundSize: '256px 256px',
          backgroundPosition: `${dx}px ${dy}px`, mixBlendMode: 'overlay', opacity: 0.17, pointerEvents: 'none',
        }}
      />
      <AbsoluteFill style={{background: 'radial-gradient(ellipse 78% 74% at 50% 48%, rgba(5,3,2,0) 52%, rgba(5,3,2,0.62) 100%)'}} />
    </AbsoluteFill>
  );
};

import React from 'react';
import {Sequence, interpolate, useCurrentFrame} from 'remotion';
import {LightLeak} from '@remotion/light-leaks';
import {useScene} from '../lib/ctx';

const LEN = 45;
const Leak: React.FC<{seed: number; hue: number}> = ({seed, hue}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, LEN * 0.4, LEN], [0, 0.26, 0], {extrapolateRight: 'clamp'});
  return (
    <div data-layout-ignore style={{position: 'absolute', inset: 0, opacity: o, mixBlendMode: 'screen', pointerEvents: 'none'}}>
      <LightLeak seed={seed} hueShift={hue} />
    </div>
  );
};

/**
 * Slow warm light-leak washes (@remotion/light-leaks, WebGL: render with --gl=angle) on the spoken word a scene
 * names in `leak_say` (or scene `leak: true` = on entry). 45 frames, screen blend, opacity <= 0.26. No flashing.
 */
export const LightLeaks: React.FC = () => {
  const {scene, fps} = useScene();
  const leaks = (scene.leaks as {at: number; seed?: number; hue?: number}[] | undefined) ?? [];
  return (
    <>
      {leaks.slice(0, 3).map((l, i) => {
        const from = Math.max(0, Math.round((scene.start + l.at) * fps) - 4);
        return (
          <Sequence key={i} from={from} durationInFrames={LEN} layout="none">
            <Leak seed={l.seed ?? 5 + i * 7} hue={((l.hue ?? 20) + 360) % 360} />
          </Sequence>
        );
      })}
    </>
  );
};

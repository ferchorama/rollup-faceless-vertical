import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile} from 'remotion';
import {CameraMotionBlur} from '@remotion/motion-blur';
import {noise2D} from '@remotion/noise';
import {useFilm, useScene} from '../lib/ctx';
import {ACCENT_SECOND, GROUNDS, RAIL_Y, YELLOW} from '../lib/palette';
import {clamp01, map, rnd} from '../lib/anim';
import {energyAt, onsetPulse} from '../lib/audio';
import {scrimStyle, treatmentOf} from '../lib/treatments';
import {ThemeBack, ThemeOverlay} from '../themes/ThemeDecor';

/**
 * The scenery. v5 look: warm ink ground, a real topic photo under a black tint (slight blur, slow push-in),
 * drifting accent light (@remotion/noise), a rising skyline of columns, and a 2.5D dolly: three CSS layers at
 * different depths (back -110, mid 0, front +85) so the push has real parallax. Motion blur (3 samples) only
 * runs while a spoken-word punch moves the camera. Content never moves: only decoration is on the camera.
 */
const P = 1400;
const LZ = {back: -110, mid: 0, front: 85};
const ORIGIN = '540px 760px';

const punch = (t: number, events: {at: number}[]) => {
  let v = 0;
  for (const e of events.slice(0, 8)) v += Math.max(0, Math.sin(clamp01((t - e.at) / 0.42) * Math.PI)) * 0.03;
  return v;
};

const Layers: React.FC = () => {
  const film = useFilm();
  const {scene, t} = useScene();
  const accent = scene.accent;
  const dur = scene.duration;
  const p = clamp01(t / Math.max(dur, 0.1));
  // the voice moves the scenery: loudness breathes the dolly, an onset gives it a kick.
  // Content never moves (only this layer is on the camera).
  const loud = energyAt(film, t);
  const wake = onsetPulse(film, t, 0.34);
  const s = 1 + 0.1 * p + punch(t, scene.emph) + 0.018 * loud + 0.022 * wake;
  const dz = P * (1 - 1 / s);
  const treatmentName = String(scene.treatment ?? film.default_treatment ?? 'chart-led');
  const tr = treatmentOf(scene.treatment, film.default_treatment);
  const photoTint = Number(scene.bg_tint ?? (treatmentName === 'chart-led' ? film.bg_tint : tr.photo.tint));
  const scrim = scrimStyle(tr);
  const push = map(p, 0, 1, 1, 1.08);
  const drift = {x: noise2D('ox', t * 0.12, 1) * 120, y: noise2D('oy', t * 0.1, 5) * 140};
  const layer = (z: number, node: React.ReactNode, key: string) => (
    <div key={key} style={{position: 'absolute', inset: 0, transformOrigin: ORIGIN, transform: `translateZ(${z}px) scale(${(P - z) / P})`}}>
      {node}
    </div>
  );
  const photo = scene.bg ? (
    <div style={{position: 'absolute', inset: -120, overflow: 'hidden'}} data-layout-ignore>
      <Img
        src={staticFile(String(scene.bg))}
        style={{
          position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover',
          objectPosition: String(scene.bg_pos ?? '50% 50%'), filter: `blur(${tr.photo.blur}px) saturate(0.85)`,
          transform: `scale(${push})`, transformOrigin: '50% 45%',
        }}
      />
      <div style={{position: 'absolute', inset: 0, background: `rgba(0,0,0,${photoTint})`}} />
      {scrim ? <div style={scrim} /> : null}
    </div>
  ) : null;
  const cols = new Array(13).fill(0).map((_, i) => {
    const h = 90 + ((i * 137) % 210);
    const rise = 0.05 + (i % 5) * 0.07;
    const grow = clamp01((t - rise) / 0.55);
    const breathe = 1 + 0.22 * Math.sin(clamp01((t - rise - 0.55) / Math.max(dur * 0.84, 1)) * Math.PI);
    return (
      <div
        key={i}
        style={{
          position: 'absolute', left: -60 + i * 100 - 180 * p, bottom: -20, width: 64, height: h, background: accent,
          borderRadius: '8px 8px 0 0', opacity: 0.17 * grow, filter: 'blur(6px)',
          transform: `scaleY(${grow * breathe})`, transformOrigin: '50% 100%',
        }}
      />
    );
  });
  const mid = (
    <div style={{position: 'absolute', inset: -80}} data-layout-ignore>
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(ellipse 1100px 1300px at 50% 42%, ${accent}22, transparent 72%)`, opacity: 0.1 + 0.26 * loud + 0.12 * wake}} />
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(ellipse 900px 1100px at 25% 12%, ${accent}1f, transparent 72%)`}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: 900, height: 900, borderRadius: '50%', filter: 'blur(8px)', background: `radial-gradient(circle, ${accent}26, transparent 68%)`, transform: `translate(${map(p, 0, 1, -260, 210) + drift.x}px, ${map(p, 0, 1, -160, 240) + drift.y}px) scale(${map(p, 0, 1, 0.8, 1.25)})`}} />
      <div style={{position: 'absolute', left: 0, top: 0, width: 640, height: 640, borderRadius: '50%', filter: 'blur(8px)', background: `radial-gradient(circle, ${ACCENT_SECOND}22, transparent 70%)`, transform: `translate(${map(p, 0, 1, 420, -160)}px, ${map(p, 0, 1, 900, 420)}px) scale(${map(p, 0, 1, 1.1, 0.8)})`}} />
      <div style={{position: 'absolute', left: 80, right: 80, top: 1480, bottom: 0, overflow: 'hidden'}}>{cols}</div>
    </div>
  );
  const front = (
    <div style={{position: 'absolute', inset: -80}} data-layout-ignore>
      <ThemeBack accent={accent} />
      {new Array(6).fill(0).map((_, i) => (
        <div
          key={i}
          style={{
            position: 'absolute', left: 60 + rnd(i, 3) * 960, top: 80 + rnd(i, 9) * 1600, width: 10 + rnd(i, 5) * 14, height: 10 + rnd(i, 5) * 14,
            borderRadius: '50%', background: accent, opacity: 0.1 + 0.08 * Math.sin(t * 0.9 + i),
            filter: 'blur(3px)', transform: `translateY(${-p * (80 + rnd(i, 7) * 160)}px)`,
          }}
        />
      ))}
    </div>
  );
  return (
    <div style={{position: 'absolute', inset: 0, perspective: P, perspectiveOrigin: ORIGIN}}>
      <div style={{position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transformOrigin: ORIGIN, transform: `translate3d(${-18 * p}px, ${-22 * p}px, ${dz}px)`}}>
        {layer(LZ.back, photo, 'b')}
        {layer(LZ.mid, mid, 'm')}
        {layer(LZ.front, front, 'f')}
      </div>
    </div>
  );
};

export const Backdrop: React.FC = () => {
  const {scene, t} = useScene();
  const ground = GROUNDS[String(scene.ground ?? 'black')] ?? GROUNDS.black;
  const accent = scene.accent || YELLOW;
  const dur = scene.duration;
  const moving = scene.emph.slice(0, 8).some((e) => t >= e.at - 0.02 && t <= e.at + 0.46);
  const flash = scene.type === 'hook' ? 0 : interpolate(t, [0, 0.22], [0.4, 0], {extrapolateRight: 'clamp'});
  const rail = clamp01(t / Math.max(dur, 0.1));
  return (
    <AbsoluteFill style={{background: ground}} data-layout-ignore>
      {moving ? (
        <CameraMotionBlur samples={3} shutterAngle={90}>
          <Layers />
        </CameraMotionBlur>
      ) : (
        <Layers />
      )}
      <ThemeOverlay accent={accent} />
      <AbsoluteFill style={{background: accent, opacity: flash, pointerEvents: 'none'}} />
      <div style={{position: 'absolute', left: 120, top: RAIL_Y, width: 660, height: 6, background: 'rgba(255,255,255,0.10)', borderRadius: 3}}>
        <div style={{width: 660 * rail, height: 6, background: accent, borderRadius: 3, position: 'relative'}}>
          <div style={{position: 'absolute', right: -6, top: -4, width: 14, height: 14, borderRadius: 7, background: '#FFFFFF', opacity: 0.9}} />
        </div>
      </div>
    </AbsoluteFill>
  );
};

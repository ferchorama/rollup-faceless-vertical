import {Easing, interpolate, spring} from 'remotion';

export const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
export const sec = (f: number, fps: number) => f / fps;

/** progress 0..1 of a tween starting at `at` seconds lasting `dur`, eased. */
export const tween = (t: number, at: number, dur: number, ease: (x: number) => number = Easing.out(Easing.cubic)) =>
  ease(clamp01((t - at) / dur));

export const power4Out = Easing.out(Easing.poly(4));
export const power3Out = Easing.out(Easing.cubic);
export const power2Out = Easing.out(Easing.quad);
export const backOut = (s = 1.7) => Easing.out(Easing.back(s));
export const inOut = Easing.inOut(Easing.quad);
export const sineInOut = Easing.inOut(Easing.sin);

export const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

export const pop = (frame: number, fps: number, startFrame: number, damping = 12, stiffness = 170) =>
  spring({frame: frame - startFrame, fps, config: {damping, stiffness, mass: 0.8}});

export const map = (v: number, a: number, b: number, c: number, d: number) =>
  interpolate(v, [a, b], [c, d], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

/** deterministic pseudo-random in [0,1): same value on every render, no Math.random. */
export const rnd = (i: number, salt = 1) => {
  const x = Math.sin(i * 127.1 + salt * 311.7) * 43758.5453;
  return x - Math.floor(x);
};

import type {Film} from './types';

/**
 * Audio reactivity, read from `film.energy` (written by scripts/audio_analysis.py).
 *
 * The voice is already the clock: every beat, caption and emphasis sits on a spoken word.
 * This makes it the *energy* too — the camera breathes with the loudness, decoration lifts
 * on the stressed syllable, and the music ducks under the speech.
 *
 * Rules kept from the house style: audio may move decoration only. Type never moves once it
 * has landed, so nothing here is allowed to touch a text transform.
 */
export type Energy = {
  fps: number;
  duration: number;
  frames: number;
  rms: number[];
  smooth: number[];
  onsets: {t: number; strength: number}[];
};

const EMPTY: Energy = {fps: 30, duration: 0, frames: 0, rms: [], smooth: [], onsets: []};

export const energyOf = (film: Film): Energy => (film.energy as Energy) ?? EMPTY;

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);

/** Loudness at a time, linearly interpolated between analysis frames. 0..1, 0 when absent. */
export const energyAt = (film: Film, t: number, smooth = true): number => {
  const e = energyOf(film);
  const arr = smooth && e.smooth.length ? e.smooth : e.rms;
  if (!arr.length) return 0;
  const x = Math.max(0, t) * (e.fps || film.fps);
  const i = Math.floor(x);
  if (i >= arr.length - 1) return clamp01(arr[arr.length - 1] ?? 0);
  const f = x - i;
  return clamp01((arr[i] ?? 0) * (1 - f) + (arr[i + 1] ?? 0) * f);
};

/** 1 right after an onset, decaying to 0 over `decay` seconds. A finite accent, never a loop. */
export const onsetPulse = (film: Film, t: number, decay = 0.3): number => {
  const e = energyOf(film);
  const list = e.onsets;
  if (!list.length) return 0;
  let lo = 0;
  let hi = list.length - 1;
  let best = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (list[mid].t <= t) {
      best = mid;
      lo = mid + 1;
    } else {
      hi = mid - 1;
    }
  }
  if (best < 0) return 0;
  const dt = t - list[best].t;
  if (dt < 0 || dt > decay) return 0;
  const k = 1 - dt / decay;
  return clamp01(k * Math.min(1.4, Math.max(0.25, list[best].strength)));
};

/** Mean loudness over a window ending at `t` — steadier than the instant value. */
export const energyWindow = (film: Film, t: number, seconds = 0.6): number => {
  const e = energyOf(film);
  if (!e.rms.length) return 0;
  const step = 1 / (e.fps || film.fps);
  let sum = 0;
  let n = 0;
  for (let s = Math.max(0, t - seconds); s <= t; s += step) {
    sum += energyAt(film, s);
    n++;
  }
  return n ? clamp01(sum / n) : 0;
};

/**
 * The music bed's gain on a frame: a low base, ducked while the voice is speaking, faded in
 * and out so a cut never starts or ends on a click.
 */
export const musicVolume = (film: Film, frame: number): number => {
  const base = Number(film.music_gain ?? 0.14);
  const duckTo = Number(film.music_duck ?? 0.45);
  const t = frame / film.fps;
  const e = energyWindow(film, t, 0.35);
  const duck = 1 - (1 - duckTo) * Math.min(1, e * 1.8);
  const fadeIn = Math.min(1, t / 0.8);
  const fadeOut = Math.min(1, Math.max(0, (film.total - t) / 0.9));
  return Math.max(0, base * duck * Math.min(fadeIn, fadeOut));
};

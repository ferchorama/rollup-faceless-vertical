/** Frame-driven animation helpers. Everything is seek-safe: no state, no CSS transitions. */
import {Easing, interpolate, spring} from 'remotion';

export const EASE = Easing.inOut(Easing.cubic);
/** Slow at the end only — the mechanical "slide into the stop" of a printed block. */
export const EASE_OUT = Easing.out(Easing.cubic);

type RampOpts = {ease?: (t: number) => number};

/** Scalar interpolation (not frame-based). */
export const lerp = (a: number, b: number, k: number): number => a + (b - a) * k;

/** Clamped 0→1 ramp between two frames. */
export const ramp = (
	f: number,
	from: number,
	to: number,
	{from: a = 0, to: b = 1}: {from?: number; to?: number} = {},
	opts: RampOpts = {},
): number => {
	if (to === from) return f >= to ? b : a;
	return interpolate(f, [from, to], [a, b], {
		extrapolateLeft: 'clamp',
		extrapolateRight: 'clamp',
		easing: opts.ease,
	});
};

/** Linear (no easing) ramp. */
export const lin = (f: number, from: number, to: number, a = 0, b = 1): number =>
	interpolate(f, [from, to], [a, b], {
		extrapolateLeft: 'clamp',
		extrapolateRight: 'clamp',
	});

/** Eased cubic ramp. */
export const ease = (f: number, from: number, to: number, a = 0, b = 1): number =>
	ramp(f, from, to, {from: a, to: b}, {ease: EASE});

/** Eased-out ramp: starts moving at once, settles into the line. */
export const easeOut = (f: number, from: number, to: number, a = 0, b = 1): number =>
	ramp(f, from, to, {from: a, to: b}, {ease: EASE_OUT});

/**
 * Mechanical count: `steps` equal jumps between `a` and `b` over [from, to].
 * No easing inside a step, so a numeral ticks like a counter rather than gliding.
 */
export const count = (
	f: number,
	from: number,
	to: number,
	a: number,
	b: number,
	steps = 0,
): number => {
	const k = lin(f, from, to);
	if (steps <= 0) return lerp(a, b, k);
	const q = Math.round(k * steps) / steps;
	return lerp(a, b, q);
};

/** Spring 0→1, 0 before `start`. Damped hard: blocks slide, they do not bounce. */
export const pop = (
	f: number,
	start: number,
	config: {damping?: number; mass?: number; stiffness?: number} = {},
): number => {
	if (f < start) return 0;
	return spring({
		frame: f - start,
		fps: 30,
		config: {damping: 26, mass: 0.5, stiffness: 150, ...config},
	});
};

/** A rule drawing itself: 0→1 in `dur` frames, eased out, so it lands with a snap. */
export const draw = (f: number, from: number, dur = 10): number =>
	easeOut(f, from, from + dur);

/** Fade in then out over a window. */
export const inOut = (f: number, start: number, end: number, fadeIn = 8, fadeOut = 8): number =>
	Math.min(ramp(f, start, start + fadeIn), ramp(f, end - fadeOut, end, {from: 1, to: 0}));

/** Deterministic pseudo-random in [0,1) — seeded, never Math.random(). */
export const seeded = (seed: string): number => {
	let h = 2166136261;
	for (let i = 0; i < seed.length; i++) {
		h ^= seed.charCodeAt(i);
		h = Math.imul(h, 16777619);
	}
	h ^= h >>> 13;
	h = Math.imul(h, 0x5bd1e995);
	h ^= h >>> 15;
	return (h >>> 0) / 4294967296;
};

/** 1 while `f` is inside [from, to), else 0 — for hard cuts that must not tween. */
export const gate = (f: number, from: number, to: number): number =>
	f >= from && f < to ? 1 : 0;

/**
 * Fit a headline: biggest size in [min,max] whose longest line fits `maxWidth`.
 * Barlow Condensed 800 uppercase runs ~0.455 em per character at default tracking; the −1px
 * letter-spacing used on headlines is folded in.
 */
export const fitHead = (lines: string[], maxWidth = 960, max = 126, min = 64): number => {
	const longest = Math.max(...lines.map((l) => l.length), 1);
	const size = Math.floor(maxWidth / (longest * 0.455));
	return Math.max(min, Math.min(max, size));
};

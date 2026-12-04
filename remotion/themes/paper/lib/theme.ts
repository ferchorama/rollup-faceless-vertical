/** The printed page: stock, ink, one accent, hairline rules. Single source of truth. */
import type {CSSProperties} from 'react';
import {FONT} from './fonts';

export const W = 1080;
export const H = 1920;
export const FPS = 30;

/** Paper stock, ink, accent. Stance colours are used for verdicts only (recession / no recession). */
export const P = {
	paper: '#F4F1EA',
	/** a half-tone of the paper, for knocked-out panels over photography */
	paperDim: '#E8E3D7',
	ink: '#14100E',
	/** ink at a few weights — always via rgba so it composites over stock and photo alike */
	ink90: 'rgba(20,16,14,0.90)',
	ink70: 'rgba(20,16,14,0.70)',
	ink55: 'rgba(20,16,14,0.55)',
	ink35: 'rgba(20,16,14,0.35)',
	rule: 'rgba(20,16,14,0.18)',
	ruleStrong: 'rgba(20,16,14,0.34)',
	accent: '#F7931A',
	/** orange type = the accent itself (user's pick: the colour of the 1-2-3 numerals) — white v2 */
	accentInk: '#F7931A',
	red: '#B3271E',
	green: '#1E7A4B',
	white: '#FFFFFF',
} as const;

/** Live area. Every glyph in the film sits inside this box (y 250 is the top of the UI cut). */
export const SAFE = {x0: 60, x1: 1020, y0: 250, y1: 1570} as const;

/** Content width and gutters — the page is a 12-column grid, 60 px margins. */
export const GRID = {
	x0: 60,
	x1: 1020,
	width: 960,
	col: 960 / 12,
	/** the two-column split used on every act that has a margin note */
	colRule: 552,
} as const;

/**
 * Vertical furniture. The masthead (logo chip) owns the top of the sheet; the printed
 * furniture starts at the UI cut and ends above the caption band.
 */
export const ZONE = {
	/** chip = 280 px of white artwork + 16 px of ink all round; right edge on the 1020 grid */
	logo: {top: 40, right: 60, width: 280, pad: 16},
	ruleTop: 246,
	kicker: 262,
	head: 306,
	headFloor: 508,
	ruleMid: 528,
	panel: {y0: 548, y1: 1290},
	ruleBot: 1302,
	captions: {y0: 1320, y1: 1520},
	disclaimer: {y0: 1528, y1: 1568},
} as const;

/** Type scale, px. Condensed for anything shouted or counted, Barlow for anything read. */
export const T = {
	kicker: 25,
	dateline: 24,
	headline: 118,
	deck: 34,
	label: 23,
	body: 32,
	quote: 56,
	attrib: 25,
	caption: 76,
	disclaimer: 27,
} as const;

export const DISCLAIMER_TEXT = 'Not financial advice.';

/** Small-caps kicker / label treatment used all over the sheet. */
export const smallCaps = (size: number = T.label, alpha = 0.7): CSSProperties => ({
	fontFamily: FONT.body,
	fontWeight: 500,
	fontSize: size,
	lineHeight: 1.1,
	letterSpacing: '0.20em',
	textTransform: 'uppercase',
	color: `rgba(20,16,14,${alpha})`,
	whiteSpace: 'nowrap',
});

/** Numbers never shift width between frames. */
export const tabular: CSSProperties = {fontVariantNumeric: 'tabular-nums'};

/** Outcome → stance colour. Used by the test table's stamps and the closing question. */
export const outcomeColor = (tag: string): string => {
	if (tag === 'RECESSION') return P.red;
	if (tag === 'SOFT LANDING' || tag === 'NO RECESSION') return P.green;
	return P.ink;
};

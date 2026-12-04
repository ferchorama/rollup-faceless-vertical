import React from 'react';
import {useCurrentFrame} from 'remotion';
import {CAPS, FPS} from '../data/timing';
import {FONT} from '../lib/fonts';
import {P, T, ZONE} from '../lib/theme';

/**
 * Paper captions (2026-11-27 A cut): 2-4 words a page, Barlow Condensed 800 caps 76 px, ink glyphs
 * knocked out of a 6 px paper stroke, the active word reversed out of an ink pill in white.
 * Pages are built from the forced-aligned word list: a page breaks at sentence end, on a gap
 * over 0.35 s, at 4 words, or when it would pass 22 characters.
 */
type Tok = {text: string; a: number; b: number};
type Page = {tokens: Tok[]; start: number; end: number};

const PAGES: Page[] = (() => {
	const pages: Page[] = [];
	let cur: Tok[] = [];
	const flush = () => {
		if (cur.length) pages.push({tokens: cur, start: cur[0].a, end: cur[cur.length - 1].b});
		cur = [];
	};
	CAPS.forEach((c, i) => {
		const prev = CAPS[i - 1];
		const len = cur.reduce((n, t) => n + t.text.length + 1, 0) + c.w.length;
		if (cur.length && (cur.length >= 4 || len > 22 || (prev && c.a - prev.b > 0.35))) flush();
		cur.push({text: c.w, a: c.a, b: c.b});
		if (c.stop) flush();
	});
	flush();
	// a page holds until the next one starts (or 0.3 s after its last word)
	pages.forEach((p, i) => {
		const next = pages[i + 1];
		p.end = next ? Math.min(next.start, p.end + 0.6) : p.end + 0.3;
	});
	return pages;
})();

export const Captions: React.FC<{top?: number}> = ({top = ZONE.captions.y0}) => {
	const t = useCurrentFrame() / FPS;
	const page = PAGES.find((p) => t >= p.start && t < p.end);
	if (!page) return null;
	let active = page.tokens.findIndex((tok) => t < tok.a);
	active = active === -1 ? page.tokens.length - 1 : Math.max(0, active - 1);
	return (
		<div style={{position: 'absolute', left: 60, width: 960, top, height: ZONE.captions.y1 - ZONE.captions.y0, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
			<div
				style={{
					display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignItems: 'center', maxWidth: 960,
					fontFamily: FONT.caption, fontWeight: 800, fontSize: T.caption, lineHeight: 1.1, letterSpacing: '-0.5px',
					textTransform: 'uppercase', textAlign: 'center',
				}}
			>
				{page.tokens.map((tok, i) => {
					const on = i === active;
					return (
						<span
							key={`${tok.a}-${i}`}
							style={{
								display: 'inline-block', padding: '1px 8px 3px', borderRadius: 2, margin: '0 2px',
								background: on ? P.ink : 'transparent', color: on ? P.white : P.ink,
								WebkitTextStroke: on ? '0px transparent' : `6px ${P.paper}`, paintOrder: 'stroke fill',
								transform: on ? 'translateY(-4px)' : 'none', whiteSpace: 'nowrap',
							}}
						>
							{tok.text}
						</span>
					);
				})}
			</div>
		</div>
	);
};

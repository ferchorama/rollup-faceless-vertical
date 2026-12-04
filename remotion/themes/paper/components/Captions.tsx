import React, {useMemo} from 'react';
import {createTikTokStyleCaptions} from '@remotion/captions';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {CAPTIONS} from '../data/captions';
import {FONT, WEIGHT} from '../lib/fonts';
import {P, T, ZONE} from '../lib/theme';

type Token = {text: string; fromMs: number; toMs: number};
type Page = {text: string; startMs: number; endMs: number; tokens: Token[]};

const MAX_TOKENS = 4;
const MIN_TOKENS = 2;

/**
 * Pages from the real word timings — the same pipeline as the B cut, because the timing is the
 * part that was right. createTikTokStyleCaptions() groups on a 900 ms gap; the design caps a
 * page at four words, so over-long pages are split again on token boundaries (each sub-page
 * keeps its own word times, so the karaoke highlight stays exact).
 */
const buildPages = (): Page[] => {
	const {pages: rawPages} = createTikTokStyleCaptions({
		captions: CAPTIONS,
		combineTokensWithinMilliseconds: 900,
	});
	const pages: Page[] = [];
	for (const page of rawPages) {
		const toks: Token[] = page.tokens.map((t) => ({
			text: t.text,
			fromMs: t.fromMs,
			toMs: t.toMs,
		}));
		for (let i = 0; i < toks.length; i += MAX_TOKENS) {
			const slice = toks.slice(i, i + MAX_TOKENS);
			if (slice.length === 0) continue;
			// a 1-word tail reads badly; fold it into the previous page when that keeps ≤5
			const prev = pages[pages.length - 1];
			if (slice.length < MIN_TOKENS && prev && prev.tokens.length + slice.length <= MAX_TOKENS + 1) {
				prev.tokens.push(...slice);
				prev.text = prev.tokens.map((t) => t.text).join(' ');
				prev.endMs = prev.tokens[prev.tokens.length - 1].toMs;
				continue;
			}
			pages.push({
				text: slice.map((t) => t.text).join(' '),
				startMs: slice[0].fromMs,
				endMs: slice[slice.length - 1].toMs,
				tokens: slice,
			});
		}
	}
	// pages must not overlap in time (a split page's tail can start before the next one)
	for (let i = 0; i < pages.length - 1; i++) {
		if (pages[i].endMs > pages[i + 1].startMs) pages[i].endMs = pages[i + 1].startMs;
	}
	return pages;
};

const PAGES = buildPages();

/**
 * Captions, reset for paper: ink glyphs knocked out of a 6 px paper stroke (so they sit *in* the
 * stock instead of on top of it), and the active word reversed out of an ink pill in white.
 * Same band as before: y 1320–1520, centred, 2–4 words, 76 px.
 */
export const Captions: React.FC<{pages?: Page[]; top?: number}> = ({pages = PAGES, top = ZONE.captions.y0}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = (frame / fps) * 1000;

	const page = useMemo(() => pages.find((p) => t >= p.startMs && t < p.endMs) ?? null, [pages, t]);
	if (!page) return null;

	// karaoke: the last token that has started is the active one
	let active = page.tokens.findIndex((tok) => t < tok.fromMs);
	active = active === -1 ? page.tokens.length - 1 : Math.max(0, active - 1);

	return (
		<div
			style={{
				position: 'absolute',
				left: 60,
				width: 960,
				top,
				height: ZONE.captions.y1 - ZONE.captions.y0,
				display: 'flex',
				alignItems: 'center',
				justifyContent: 'center',
			}}
		>
			<div
				style={{
					display: 'flex',
					flexWrap: 'wrap',
					justifyContent: 'center',
					alignItems: 'center',
					maxWidth: 960,
					fontFamily: FONT.caption,
					fontWeight: WEIGHT.head,
					fontSize: T.caption,
					lineHeight: 1.1,
					letterSpacing: '-0.5px',
					textTransform: 'uppercase',
					textAlign: 'center',
				}}
			>
				{page.tokens.map((tok, i) => {
					const isActive = i === active;
					return (
						<span
							key={`${tok.fromMs}-${i}`}
							style={{
								display: 'inline-block',
								padding: '1px 8px 3px',
								borderRadius: 2,
								margin: '0 2px',
								background: isActive ? P.ink : 'transparent',
								color: isActive ? P.white : P.ink,
								WebkitTextStroke: isActive ? '0px transparent' : `6px ${P.paper}`,
								paintOrder: 'stroke fill',
								transform: isActive ? 'translateY(-4px)' : 'none',
								whiteSpace: 'nowrap',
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

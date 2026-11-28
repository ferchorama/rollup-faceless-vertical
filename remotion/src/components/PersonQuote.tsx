import React from 'react';
import {Img, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {map, pop as springPop} from '../lib/anim';
import {FONT_HEAD, FONT_UI, INK, YELLOW} from '../lib/palette';

// This component was authored against an older animation API (`ease`, `lin`, `pop(frame,
// start, {damping, stiffness})`, plus a `FONT`/`C` token object that this template does not
// have). The shims below map those names onto what `lib/anim.ts` and `lib/palette.ts`
// actually export, so the JSX below is unchanged. `mass` is fixed at 0.8 by `anim.pop`.
const ease = (f: number, a: number, b: number, c: number, d: number) => map(f, a, b, c, d);
const lin = (f: number, a: number, b: number) => map(f, a, b, 0, 1);
// no serif face is bundled: Barlow carries both roles here
const FONT = {head: FONT_HEAD, body: FONT_UI, serif: FONT_HEAD};
const C = {white: INK, yellow: YELLOW};

export type QuoteLine = {
	/** Line text as it will be drawn (keep the typographic quotes in the strings). */
	text: string;
	/** Exact substring of `text` that gets the solid accent block in black type. */
	accent?: string;
};

export type PersonQuoteProps = {
	/** Small accent line at the top, e.g. `DEC 9: HIKE, NOT CUT`. */
	kicker: string;
	/** `NAME · ROLE, ON TOPIC`, drawn under the kicker. */
	attribution: string;
	/** 2–3 serif lines; the accent phrase sweeps to black-on-yellow as it lands. */
	lines: QuoteLine[];
	/** Accent stat pill under the quote. */
	pill: string;
	/** Portrait photo (arch-cropped, white keyline) OR a logo mark in the same slot. */
	portrait?: string;
	mark?: string;
	/** Dark logo SVGs need inverting to read on the dark plate; white ones do not. */
	markInvert?: boolean;
	/** Custom watermark (e.g. a handle wordmark) when no asset exists for the person. */
	markNode?: React.ReactNode;
	/** Serif size (default 100). */
	size?: number;
	from?: number;
};

const L = 90;
const W = 900;

/**
 * The user's person-quote format: kicker, attribution, big serif quote with a sweeping accent
 * block, stat pill, and a bottom-anchored black-and-white portrait in an arch frame with a white
 * keyline. Everything is frame-driven; the card assembles itself (no fades to black).
 */
export const PersonQuote: React.FC<PersonQuoteProps> = ({
	kicker,
	attribution,
	lines,
	pill,
	portrait,
	mark,
	markInvert = true,
	markNode,
	size = 100,
	from = 0,
}) => {
	const frame = useCurrentFrame();
	const f = frame - from;

	// `anim.pop` takes positional spring config and needs fps; the call sites below pass a
	// config object, so this local keeps them unchanged.
	const {fps} = useVideoConfig();
	const pop = (fr: number, start: number, cfg: {damping?: number; stiffness?: number; mass?: number}) =>
		springPop(fr, fps, start, cfg.damping ?? 12, cfg.stiffness ?? 170);

	const kickerWipe = ease(frame, from, from + 9, 0, 1);
	const attrIn = lin(frame, from + 8, from + 20);
	const pillIn = pop(frame, from + 34, {damping: 9, stiffness: 200, mass: 0.5});
	const rise = pop(frame, from, {damping: 16, stiffness: 90, mass: 1.1});

	// word timing: continuous across lines so the rise reads as one sentence
	const wordStart = 14;
	const stagger = 2.0;
	let wordIndex = 0;

	return (
		<div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}}>
			{portrait ? (
				/* a soft shadow pool so the cut-out sits inside the scene instead of on top of it */
				<div
					style={{
						position: 'absolute',
						left: 540,
						bottom: -40,
						width: 1040,
						height: 760,
						transform: 'translateX(-50%)',
						opacity: Math.min(1, rise * 1.6) * 0.85,
						background:
							'radial-gradient(ellipse 46% 52% at 50% 62%, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0.42) 45%, rgba(0,0,0,0) 78%)',
						pointerEvents: 'none',
					}}
				/>
			) : null}
			{portrait ? (
				/* sticker cut-out: no frame, no arch — the silhouette carries its own baked white
				   keyline and is cropped by the bottom edge, as in the reference */
				<div
					style={{
						position: 'absolute',
						left: 540,
						bottom: -48,
						height: 900,
						transform: `translate(-50%, ${(1 - rise) * 320}px)`,
						opacity: Math.min(1, rise * 2.2),
						filter: 'drop-shadow(0 16px 44px rgba(0,0,0,0.6))',
					}}
				>
					<Img
						src={staticFile(portrait)}
						style={{height: 900, width: 'auto', display: 'block'}}
					/>
				</div>
			) : mark || markNode ? (
				/* no face available: the mark / wordmark is a large feathered watermark in the
				   portrait zone, never a fake photo frame */
				<div
					style={{
						position: 'absolute',
						left: 0,
						top: 960,
						width: 1080,
						height: 760,
						display: 'flex',
						alignItems: 'center',
						justifyContent: 'center',
						opacity: Math.min(1, rise * 2) * 0.9,
						transform: `translateY(${(1 - rise) * 120}px)`,
						WebkitMaskImage:
							'radial-gradient(ellipse 62% 58% at 50% 50%, rgba(0,0,0,1) 0%, rgba(0,0,0,0.85) 48%, rgba(0,0,0,0) 82%)',
						maskImage:
							'radial-gradient(ellipse 62% 58% at 50% 50%, rgba(0,0,0,1) 0%, rgba(0,0,0,0.85) 48%, rgba(0,0,0,0) 82%)',
					}}
				>
					{markNode ? (
						markNode
					) : mark ? (
						<Img
							src={staticFile(mark)}
							style={{
								width: 760,
								height: 'auto',
								filter: markInvert
									? 'invert(1) brightness(1.9)'
									: 'grayscale(1) brightness(2.3) contrast(0.95)',
								opacity: 0.22,
							}}
						/>
					) : null}
				</div>
			) : null}

			{/* kicker */}
			<div
				style={{
					position: 'absolute',
					left: L,
					top: 300,
					width: W,
					fontFamily: FONT.head,
					fontWeight: 800,
					fontSize: 40,
					letterSpacing: '0.16em',
					textTransform: 'uppercase',
					color: C.yellow,
					whiteSpace: 'nowrap',
					clipPath: `inset(0 ${(1 - kickerWipe) * 100}% 0 0)`,
					opacity: f >= 0 ? 1 : 0,
				}}
			>
				{kicker}
			</div>

			{/* attribution */}
			<div
				style={{
					position: 'absolute',
					left: L,
					top: 356,
					width: W,
					fontFamily: FONT.body,
					fontWeight: 700,
					fontSize: 26,
					letterSpacing: '0.12em',
					textTransform: 'uppercase',
					color: C.yellow,
					opacity: attrIn,
					transform: `translateY(${(1 - attrIn) * 12}px)`,
					whiteSpace: 'nowrap',
				}}
			>
				{attribution}
			</div>

			{/* serif quote */}
			<div style={{position: 'absolute', left: L, top: 432, width: W}}>
				{lines.map((line, li) => {
					const words = line.text.split(' ');
					// locate the accent phrase inside the line, in words
					let accFrom = -1;
					let accTo = -2;
					if (line.accent) {
						const at = line.text.indexOf(line.accent);
						if (at >= 0) {
							accFrom = line.text.slice(0, at).split(' ').length - 1;
							accTo = accFrom + line.accent.split(' ').length - 1;
						}
					}
					// group consecutive words so the accent phrase sits on ONE continuous bar
					const groups: {words: string[]; accent: boolean; first: number}[] = [];
					words.forEach((w, i) => {
						const acc = i >= accFrom && i <= accTo;
						const last = groups[groups.length - 1];
						if (last && last.accent === acc) last.words.push(w);
						else groups.push({words: [w], accent: acc, first: wordIndex + i});
					});
					wordIndex += words.length;

					return (
						<div
							key={`${li}-${line.text}`}
							style={{
								display: 'flex',
								flexWrap: 'wrap',
								alignItems: 'baseline',
								gap: '0 14px',
								fontFamily: FONT.serif,
								fontWeight: 800,
								fontSize: size,
								lineHeight: 1.06,
								color: C.white,
								marginBottom: 2,
							}}
						>
							{groups.map((g, gi) => {
								const start = wordStart + g.first * stagger;
								const w = pop(frame - from, start, {damping: 15, stiffness: 120, mass: 0.7});
								const sweep = g.accent ? ease(frame - from, start + 4, start + 13, 0, 1) : 0;
								const text = g.words.join(' ');
								const punctOnly = /^[.,;:!?"”’)]/.test(text);
								const pad = punctOnly ? '0 4px' : '0 15px';
								const shared: React.CSSProperties = {
									display: 'inline-flex',
									gap: '0 14px',
									padding: pad,
									whiteSpace: 'nowrap',
								};
								return (
									<span
										key={`${gi}-${text}`}
										style={{
											position: 'relative',
											display: 'inline-block',
											marginLeft: punctOnly ? -14 : 0,
											opacity: Math.min(1, w * 1.6),
											transform: `translateY(${(1 - w) * 34}px)`,
										}}
									>
										{g.accent ? (
											<span
												style={{
													position: 'absolute',
													left: 0,
													top: 0,
													bottom: -48,
													right: 0,
													transform: `scaleX(${sweep})`,
													transformOrigin: 'left center',
													background: C.yellow,
													borderRadius: 6,
												}}
											/>
										) : null}
										<span style={{...shared, position: 'relative', color: C.white}}>
											{g.words.map((t) => (
												<span key={t}>{t}</span>
											))}
										</span>
										{g.accent ? (
											<span
												style={{
													...shared,
													position: 'absolute',
													left: 0,
													top: 0,
													color: '#000000',
													clipPath: `inset(0 ${(1 - sweep) * 100}% 0 0)`,
												}}
											>
												{g.words.map((t) => (
													<span key={t}>{t}</span>
												))}
											</span>
										) : null}
									</span>
								);
							})}
						</div>
					);
				})}
			</div>

			{/* stat pill */}
			<div
				style={{
					position: 'absolute',
					left: L,
					top: 800,
					opacity: Math.min(1, pillIn * 1.5),
					transform: `scale(${0.72 + 0.28 * pillIn})`,
					transformOrigin: 'left center',
				}}
			>
				<div
					style={{
						display: 'inline-block',
						padding: '10px 20px 11px',
						borderRadius: 999,
						background: C.yellow,
						color: '#000000',
						fontFamily: FONT.head,
						fontWeight: 800,
						fontSize: 28,
						letterSpacing: '0.02em',
						whiteSpace: 'nowrap',
						boxShadow: '0 10px 30px rgba(0,0,0,0.45)',
					}}
				>
					{pill}
				</div>
			</div>
		</div>
	);
};

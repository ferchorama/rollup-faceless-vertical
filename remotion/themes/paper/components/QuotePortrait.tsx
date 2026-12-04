import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {ease, lin, pop, ramp} from '../lib/anim';
import {FONT} from '../lib/fonts';
import {P, smallCaps} from '../lib/theme';

/**
 * The house quotation, on paper. `references/quoting.md` fixes the order and the behaviour:
 *
 *   1 kicker (ALL CAPS, accent, 40 px, wide tracking — the claim, not the subject)
 *   2 attribution (26 px, ALL CAPS, accent — `NAME · ROLE, ON TOPIC`)
 *   3 the quote, serif, 2–3 lines, with its key phrase black on a solid accent block
 *   4 a stat pill (accent fill, black text)
 *   5 the portrait, black and white, cut out with a white keyline, bottom-anchored and cropped
 *     by the edge of the frame
 *
 * Two deliberate translations for this film's cream ground, both recorded in REPORT.md:
 *   · the quotation is set in **ink** rather than white — white serif on #F4F1EA is invisible and
 *     the QC gate is that the quote must be readable;
 *   · the key phrase keeps the spec exactly: **black on a solid accent block**.
 *
 * The animation is the spec's: kicker wipes, attribution fades up four frames later, quote lines
 * rise word by word two frames apart, the accent block sweeps left→right as its phrase lands, the
 * pill pops with a small overshoot, the portrait springs up from below and settles with one bounce.
 */

export type QWord = {t: string; key?: boolean};

export type QPortrait = {
	src: string;
	/** rendered width in px; height follows the artwork */
	width: number;
	/** y of the sticker's bottom edge — 1920 crops it by the frame, 1290 sits it on the rule */
	bottom: number;
	/** horizontal centre of the sticker */
	cx: number;
	/** true for the Pershing mark, which is not a face */
	mark?: boolean;
};

/** A mark set small, inline with the attribution — a credit, never the picture. */
export type QCredit = string;

export const QuotePortrait: React.FC<{
	kicker: string;
	attribution: string;
	lines: QWord[][];
	pill: string;
	portrait: QPortrait;
	/** optional mark set small beside the attribution */
	creditMark?: string;
	from: number;
	/** full = the page's own card; margin = the act keeps its table and the card sits beneath it */
	variant?: 'full' | 'margin';
	/** measure for the quote; defaults per variant */
	measure?: number;
	y?: {kicker: number; attribution: number; quote: number; pill: number};
}> = ({kicker, attribution, lines, pill, portrait, creditMark, from, variant = 'full', measure, y}) => {
	const frame = useCurrentFrame();
	const full = variant === 'full';

	const geo = y ?? (full ? {kicker: 262, attribution: 322, quote: 374, pill: 700} : {kicker: 766, attribution: 816, quote: 852, pill: 1160});
	const measureW = measure ?? (full ? 960 : 640);

	// type sizes: the kicker/attribution/pill are fixed by the format; the quote is fitted
	const kickerSize = full ? 40 : 40;
	const attribSize = full ? 26 : 26;
	const pillSize = full ? 28 : 26;

	const longest = Math.max(...lines.map((l) => l.reduce((n, w) => n + w.t.length + 1, -1)), 1);
	const quoteSize = Math.max(56, Math.min(104, Math.floor(measureW / (longest * 0.5))));
	const lineH = Math.round(quoteSize * 1.04);
	// the pill sits under the quotation's last line, whatever size the quotation was fitted to
	const pillY = geo.quote + lines.length * lineH + (full ? 20 : 18);

	// --- the beats of the assembly
	const wipe = ease(frame, from, from + 9); // 1 · kicker
	const attribIn = lin(frame, from + 4, from + 12); // 2 · attribution
	const quoteFrom = from + 8; // 3 · words, two frames apart
	const pillFrom = quoteFrom + lines.reduce((n, l) => n + l.length, 0) * 2 + 4; // 4 · pill
	const stickerFrom = from + 16; // 5 · portrait

	let wordIndex = 0;

	return (
		<>
			{/* 1 · kicker, wiped on from the left */}
			<div
				style={{
					position: 'absolute',
					left: 60,
					top: geo.kicker,
					width: 960,
					overflow: 'hidden',
					clipPath: `inset(0 ${Math.round((1 - wipe) * 100)}% 0 0)`,
				}}
			>
				<div
					style={{
						fontFamily: FONT.body,
						fontWeight: 700,
						fontSize: kickerSize,
						lineHeight: 1.04,
						letterSpacing: '0.14em',
						textTransform: 'uppercase',
						color: P.accent,
						whiteSpace: 'nowrap',
					}}
				>
					{kicker}
				</div>
			</div>

			{/* 2 · attribution */}
			<div
				style={{
					position: 'absolute',
					left: 60,
					top: geo.attribution,
					width: 960,
					opacity: attribIn,
					transform: `translateY(${(1 - attribIn) * 10}px)`,
					...smallCaps(attribSize, 1),
					color: P.accent,
					fontWeight: 600,
					letterSpacing: '0.16em',
					whiteSpace: 'normal',
					lineHeight: 1.2,
				}}
			>
				{creditMark ? (
					<img
						src={staticFile(creditMark)}
						style={{
							display: 'inline-block',
							height: 26,
							width: 'auto',
							marginRight: 12,
							verticalAlign: 'middle',
							opacity: 0.85,
						}}
					/>
				) : null}
				{attribution}
			</div>

			{/* 3 · the quotation, word by word, key phrase on its accent block */}
			<div style={{position: 'absolute', left: 60, top: geo.quote, width: measureW}}>
				{lines.map((line, li) => (
					<div
						key={`l-${li}`}
						style={{
							display: 'flex',
							flexWrap: 'nowrap',
							alignItems: 'baseline',
							gap: quoteSize * 0.26,
							height: lineH,
							fontFamily: FONT.quote,
							fontWeight: 700,
							fontSize: quoteSize,
							lineHeight: 1,
							letterSpacing: '-0.012em',
							color: P.ink,
						}}
					>
						{line.map((w) => {
							const i = wordIndex++;
							const at = quoteFrom + i * 2;
							const k = pop(frame, at, {damping: 22, stiffness: 190, mass: 0.5});
							const rise = (1 - k) * 34;
							const o = Math.min(1, Math.max(0, (frame - at) / 5));
							// the accent block sweeps as its own phrase lands
							const sweep = ease(frame, at + 3, at + 13);
							return (
								<span
									key={`${w.t}-${i}`}
									style={{
										position: 'relative',
										display: 'inline-block',
										transform: `translateY(${rise}px)`,
										opacity: o,
										whiteSpace: 'nowrap',
									}}
								>
									{w.key ? (
										<span
											style={{
												position: 'absolute',
												left: '-0.07em',
												right: '-0.07em',
												top: '0.2em',
												height: '0.74em',
												background: P.accent,
												transform: `scaleX(${sweep})`,
												transformOrigin: '0% 50%',
											}}
										/>
									) : null}
									<span
										style={{
											position: 'relative',
											color: w.key ? '#000000' : P.ink,
											zIndex: 1,
										}}
									>
										{w.t}
									</span>
								</span>
							);
						})}
					</div>
				))}
			</div>

			{/* 4 · the number the quote is about */}
			<div
				style={{
					position: 'absolute',
					left: 60,
					top: pillY,
					opacity: Math.min(1, Math.max(0, (frame - pillFrom) / 4)),
					transform: `scale(${0.86 + 0.14 * pop(frame, pillFrom, {damping: 11, stiffness: 220, mass: 0.4})})`,
					transformOrigin: '0% 50%',
				}}
			>
				<div
					style={{
						display: 'inline-block',
						background: P.accent,
						color: '#000000',
						padding: full ? '12px 26px 13px' : '9px 20px 10px',
						fontFamily: FONT.body,
						fontWeight: 700,
						fontSize: pillSize,
						lineHeight: 1,
						letterSpacing: '0.16em',
						textTransform: 'uppercase',
						whiteSpace: 'nowrap',
					}}
				>
					{pill}
				</div>
			</div>

			{/* 5 · the sticker: springs up from below and settles with one bounce */}
			<Sticker portrait={portrait} from={stickerFrom} />
		</>
	);
};

/** The portrait plate. B&W artwork with the white keyline already baked into the PNG. */
const Sticker: React.FC<{portrait: QPortrait; from: number}> = ({portrait, from}) => {
	const frame = useCurrentFrame();
	const k = pop(frame, from, {damping: 15, stiffness: 120, mass: 0.9});
	if (k <= 0.001) return null;
	const lift = (1 - k) * 260;
	const o = Math.min(1, Math.max(0, (frame - from) / 6));
	return (
		<div
			style={{
				position: 'absolute',
				left: portrait.cx - portrait.width / 2,
				bottom: 1920 - portrait.bottom,
				width: portrait.width,
				opacity: o,
				transform: `translateY(${lift}px)`,
			}}
		>
			<Img
				src={staticFile(portrait.src)}
				style={{
					width: '100%',
					height: 'auto',
					display: 'block',
					filter: portrait.mark ? 'none' : 'grayscale(1) contrast(1.06)',
				}}
			/>
		</div>
	);
};

/** Kept for the page grammar: a hairline that closes the quotation block. */
export const QuoteRule: React.FC<{y: number; from: number; x0?: number; x1?: number}> = ({y, from, x0 = 60, x1 = 1020}) => {
	const frame = useCurrentFrame();
	const k = ramp(frame, from, from + 12);
	return (
		<div
			style={{
				position: 'absolute',
				left: x0,
				top: y,
				width: (x1 - x0) * k,
				height: 2,
				background: 'rgba(20,16,14,0.32)',
			}}
		/>
	);
};

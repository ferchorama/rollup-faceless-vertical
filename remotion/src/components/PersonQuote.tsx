import React from 'react';
import {Img, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {map, pop as springPop} from '../lib/anim';
import {FONT_HEAD, FONT_UI, INK, MUTED, YELLOW} from '../lib/palette';

/**
 * Person-quote card for this film.
 *
 * Composition (1080x1920), built to leave no dead band:
 *   296  accent rule -> kicker
 *   344  NAME (48 px)  /  400  ROLE (26 px)
 *   466  the quote (104-116 px, 2-3 lines, key phrase in accent)
 *   ~900 stat block (label over a 58 px value)
 *   1240 portrait band, full width, bleeding off the bottom edge
 *
 * Motion inside the beat (the voice is the clock, but the frame must never sit still):
 *   - the rule wipes, the name lifts, the role fades;
 *   - every quote word springs up on its own word;
 *   - the accent phrase gets a hi-vis block that sweeps in *after* its words land;
 *   - the portrait does a slow 1.00 -> 1.05 push over the beat;
 *   - the stat block rises last.
 */
const L = 126;
const TYPE_W = 828;
const KICKER_TOP = 296;
const NAME_TOP = 344;
const ROLE_TOP = 400;
const QUOTE_TOP = 466;
const STAT_TOP = 902;

export type QuoteLine = {text: string; accent?: string};

export type PersonQuoteProps = {
	kicker: string;
	attribution: string;
	lines: QuoteLine[];
	pill: string;
	portrait?: string;
	mark?: string;
	markInvert?: boolean;
	markNode?: React.ReactNode;
	size?: number;
	portraitH?: number;
	from?: number;
};

export const PersonQuote: React.FC<PersonQuoteProps> = ({
	kicker,
	attribution,
	lines,
	pill,
	portrait,
	mark,
	markInvert = true,
	markNode,
	size = 104,
	portraitH = 720,
	from = 0,
}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = Math.max(0, frame - from);
	const pop = (fr: number, start: number, cfg: {damping?: number; stiffness?: number}) =>
		springPop(fr, fps, start, cfg.damping ?? 12, cfg.stiffness ?? 170);

	const [name, ...rest] = attribution.split('·');
	const role = rest.join('·').trim();

	const ruleIn = map(f, 0, 10, 0, 1);
	const nameIn = map(f, 5, 17, 0, 1);
	const roleIn = map(f, 9, 21, 0, 1);
	const statIn = pop(f, 30, {damping: 10, stiffness: 190});
	const rise = pop(f, 0, {damping: 18, stiffness: 95});
	// slow push across the whole beat so the portrait is never a still
	const push = 1 + 0.05 * Math.min(1, f / (fps * 11));

	const wordStart = 8;
	const stagger = 2.0;
	let cursor = 0;
	const lineStarts: number[] = [];
	for (const l of lines) {
		lineStarts.push(cursor);
		cursor += l.text.split(' ').length;
	}

	return (
		<div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}}>
			{/* legibility plate: strong behind the type, gone by the portrait band */}
			<div
				style={{
					position: 'absolute', left: 0, right: 0, top: 210, height: 1010,
					background:
						'linear-gradient(to bottom, rgba(11,11,15,0.95) 0%, rgba(11,11,15,0.86) 55%, rgba(11,11,15,0.45) 82%, rgba(11,11,15,0) 100%)',
					pointerEvents: 'none',
				}}
			/>

			{/* portrait band: full width, bleeds off the bottom, slow push */}
			{portrait ? (
				<div
					style={{
						position: 'absolute', left: 540, bottom: -46, height: portraitH,
						transform: `translate(-50%, ${(1 - rise) * 300}px) scale(${rise < 0.999 ? 1 : push})`,
						transformOrigin: '50% 100%',
						opacity: Math.min(1, rise * 2.2),
						filter: 'drop-shadow(0 20px 46px rgba(0,0,0,0.72))',
					}}
				>
					<Img src={staticFile(portrait)} style={{height: portraitH, width: 'auto', display: 'block'}} />
				</div>
			) : mark || markNode ? (
				<div
					style={{
						position: 'absolute', left: 0, bottom: -20, width: 1080, height: 620,
						display: 'flex', alignItems: 'flex-end', justifyContent: 'center',
						opacity: Math.min(1, rise * 2) * 0.9,
					}}
				>
					{markNode ? markNode : mark ? (
						<Img src={staticFile(mark)} style={{width: 520, height: 'auto', filter: markInvert ? 'invert(1) brightness(1.9)' : 'grayscale(1) brightness(2.3)', opacity: 0.28}} />
					) : null}
				</div>
			) : null}

			{/* rule + kicker */}
			<div style={{position: 'absolute', left: L, top: KICKER_TOP - 30, width: 150 * ruleIn, height: 5, background: YELLOW}} />
			<div
				style={{
					position: 'absolute', left: L, top: KICKER_TOP, width: TYPE_W,
					fontFamily: FONT_UI, fontWeight: 800, fontSize: 28, letterSpacing: '0.24em',
					textTransform: 'uppercase', color: YELLOW, whiteSpace: 'nowrap',
					opacity: ruleIn, transform: `translateY(${(1 - ruleIn) * 8}px)`,
				}}
			>
				{kicker}
			</div>

			{/* NAME / ROLE */}
			<div style={{position: 'absolute', left: L, top: NAME_TOP, width: TYPE_W, opacity: nameIn, transform: `translateY(${(1 - nameIn) * 12}px)`}}>
				<div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 50, letterSpacing: '-1px', color: INK, textTransform: 'uppercase', whiteSpace: 'nowrap', lineHeight: 1}}>
					{name.trim()}
				</div>
			</div>
			<div style={{position: 'absolute', left: L, top: ROLE_TOP, width: TYPE_W, opacity: roleIn}}>
				<div style={{fontFamily: FONT_UI, fontWeight: 600, fontSize: 25, letterSpacing: '0.12em', color: MUTED, textTransform: 'uppercase', whiteSpace: 'nowrap'}}>
					{role}
				</div>
			</div>

			{/* the quote */}
			<div style={{position: 'absolute', left: L, top: QUOTE_TOP, width: TYPE_W}}>
				{lines.map((line, li) => {
					const words = line.text.split(' ');
					let accFrom = -1;
					let accTo = -2;
					if (line.accent) {
						const at = line.text.indexOf(line.accent);
						if (at >= 0) {
							accFrom = line.text.slice(0, at).split(' ').length - 1;
							accTo = accFrom + line.accent.split(' ').length - 1;
						}
					}
					const accFirst = accFrom >= 0 ? wordStart + (lineStarts[li] + accFrom) * stagger : 0;
					const accLast = accTo >= 0 ? wordStart + (lineStarts[li] + accTo) * stagger : 0;
					const sweep = accFrom >= 0 ? map(f, accLast + 6, accLast + 18, 0, 1) : 0;

					return (
						<div
							key={`${li}-${line.text}`}
							style={{
								position: 'relative', display: 'flex', flexWrap: 'wrap', alignItems: 'baseline',
								gap: '0 14px', fontFamily: FONT_HEAD, fontWeight: 900, fontSize: size,
								lineHeight: 1.04, letterSpacing: '-2.6px', textTransform: 'uppercase', marginBottom: 6,
							}}
						>
							{words.map((w, wi) => {
								const start = wordStart + (lineStarts[li] + wi) * stagger;
								const p = pop(f, start, {damping: 15, stiffness: 120});
								const isAcc = wi >= accFrom && wi <= accTo;
								return (
									<span
										key={`${wi}-${w}`}
										style={{
											position: 'relative', display: 'inline-block',
											color: isAcc ? '#0B0B0F' : INK,
											opacity: Math.min(1, p * 1.6),
											transform: `translateY(${(1 - p) * 40}px)`,
										}}
									>
										{isAcc ? (
											<span
												style={{
													position: 'absolute', left: -8, right: -8, top: 4, bottom: -2,
													background: YELLOW, borderRadius: 4, transform: `scaleX(${sweep})`,
													transformOrigin: 'left center', zIndex: 0,
												}}
											/>
										) : null}
										<span style={{position: 'relative', zIndex: 1}}>{w}</span>
									</span>
								);
							})}
						</div>
					);
				})}
			</div>

			{/* stat block */}
			<div style={{position: 'absolute', left: L, top: STAT_TOP, opacity: Math.min(1, statIn * 1.6), transform: `translateY(${(1 - statIn) * 18}px)`}}>
				<div style={{borderTop: `6px solid ${YELLOW}`, paddingTop: 20, marginTop: -26}}>
					<div style={{fontFamily: FONT_UI, fontWeight: 700, fontSize: 23, letterSpacing: '0.18em', color: MUTED, textTransform: 'uppercase'}}>
						{pillLabel(pill)}
					</div>
					<div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 58, letterSpacing: '-1.2px', color: INK, fontVariantNumeric: 'tabular-nums', lineHeight: 1.05}}>
						{pill}
					</div>
				</div>
			</div>
		</div>
	);
};

/** "NOV 26" -> "THE DATE", "RSA-2048" -> "THE CLAIM": a quiet label above the value. */
function pillLabel(v: string): string {
	return /rsa/i.test(v) ? 'THE CLAIM' : 'THE DATE';
}


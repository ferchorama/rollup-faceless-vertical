import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {fitHead, lin, ramp} from '../lib/anim';
import {FONT} from '../lib/fonts';
import {P, T, ZONE, smallCaps, tabular} from '../lib/theme';
import {AS_OF} from '../data/timing';
import {Rule} from './Bits';

/* ---------------------------------------------------------------- masthead */

/**
 * The Rollup mark is white artwork, so it lives on an ink chip — the only dark block on the
 * sheet, which is what makes it read as a masthead rather than a logo bug. 280 px of artwork,
 * 16 px of ink all round, right edge on the 1020 grid, every single frame.
 */
export const Masthead: React.FC = () => (
	<div
		style={{
			position: 'absolute',
			top: ZONE.logo.top,
			right: ZONE.logo.right,
			background: P.ink,
			padding: ZONE.logo.pad,
			lineHeight: 0,
		}}
	>
		<Img
			src={staticFile('rollup_white.png')}
			style={{width: ZONE.logo.width, height: 'auto', display: 'block'}}
		/>
	</div>
);

/* ------------------------------------------------------------------ header */

export type HeadLine = {text: string; color?: string};

/**
 * Act furniture: hairline rule, kicker + dateline, the headline, then the rule that closes the
 * header block. Sizes are chosen so one or two lines always land on the rule at y 528 — the
 * page's type block never reflows between acts.
 */
export const ActHead: React.FC<{
	numeral: string;
	act: string;
	dateline: string;
	lines: HeadLine[];
	from?: number;
}> = ({numeral, act, dateline, lines, from = 0}) => {
	const frame = useCurrentFrame();
	const n = Math.max(1, lines.length);
	const byWidth = fitHead(
		lines.map((l) => l.text),
		960,
		126,
		58,
	);
	const byHeight = Math.floor(200 / (n * 0.9));
	const size = Math.max(56, Math.min(byWidth, byHeight, n === 1 ? 126 : 112));
	const o = lin(frame, from, from + 8);
	const lift = (1 - ramp(frame, from, from + 9, {from: 0, to: 1}, {ease: (t) => 1 - (1 - t) * (1 - t)})) * 12;

	return (
		<>
			<Rule y={ZONE.ruleTop} from={from} dur={14} weight={2.5} color={P.accent} />

			{/* kicker row: act number + section name, then the act's dateline on the right */}
			<div style={{position: 'absolute', left: 60, top: ZONE.kicker, display: 'flex', alignItems: 'baseline', gap: 13, opacity: o}}>
				<span
					style={{
						fontFamily: FONT.head,
						fontWeight: 800,
						fontSize: 30,
						lineHeight: 1,
						letterSpacing: '0.02em',
						color: P.accentInk,
					}}
				>
					{numeral}
				</span>
				<span style={{width: 26, height: 2, background: P.accent, opacity: 1, transform: 'translateY(-8px)'}} />
				<span style={{...smallCaps(T.kicker, 0.82), fontWeight: 600}}>{act}</span>
			</div>
			<div style={{position: 'absolute', right: 60, top: 268, ...smallCaps(T.dateline, 0.5), fontWeight: 500, opacity: o}}>
				{dateline}
			</div>

			{/* the headline block */}
			<div
				style={{
					position: 'absolute',
					left: 60,
					top: 300,
					width: 960,
					transform: `translateY(${lift}px)`,
					opacity: o,
				}}
			>
				{lines.map((l, i) => (
					<div
						key={`${l.text}-${i}`}
						style={{
							fontFamily: FONT.head,
							fontWeight: 800,
							fontSize: size,
							lineHeight: 0.9,
							letterSpacing: '-0.025em',
							textTransform: 'uppercase',
							color: l.color ?? P.ink,
							whiteSpace: 'nowrap',
						}}
					>
						{l.text}
					</div>
				))}
			</div>

			<Rule y={ZONE.ruleMid} from={from + 4} dur={13} weight={1} alpha={0.28} />
		</>
	);
};

/* ------------------------------------------------------------------ footer */

/**
 * The dateline at the foot of the data block: when the page was set. It is a date, not a
 * citation — provenance lives in SOURCES.md and never on the sheet.
 */
export const BottomDateline: React.FC<{from?: number; extra?: string; y?: number}> = ({from = 0, extra, y = 1266}) => {
	const frame = useCurrentFrame();
	const o = lin(frame, from, from + 10);
	return (
		<div style={{position: 'absolute', left: 60, right: 60, top: y, display: 'flex', justifyContent: 'space-between', opacity: o * 0.62}}>
			<div style={{...smallCaps(20, 0.85), letterSpacing: '0.18em', color: P.accentInk}}>{extra ?? 'THE ROLLUP'}</div>
			<div style={{...smallCaps(20, 0.85), letterSpacing: '0.18em'}}>AS OF {AS_OF}</div>
		</div>
	);
};

/* -------------------------------------------------------------- disclaimer */

/**
 * `Not financial advice.` — 27 px, 60 % ink, centred on the frame by construction: the box's
 * centre is pinned to x = 540 with left + translateX, so text metrics cannot move it.
 */
export const Disclaimer: React.FC<{text?: string; label?: boolean}> = ({text = 'Not financial advice.', label = false}) => (
	<div style={{position: 'absolute', left: 0, top: ZONE.disclaimer.y0, width: 1080, height: 40}}>
		<div
			style={{
				position: 'absolute',
				left: 540,
				top: '50%',
				transform: 'translate(-50%, -50%)',
				fontFamily: FONT.body,
				fontWeight: 500,
				fontSize: T.disclaimer,
				lineHeight: 1,
				letterSpacing: '0.015em',
				color: 'rgba(20,16,14,0.60)',
				whiteSpace: 'nowrap',
				textAlign: 'center',
				// a printed label, not a shadow: invisible on bare stock, a clean knockout where a
				// portrait sticker sits under it (the quotation beats)
				background: label ? 'rgba(244,241,234,0.94)' : 'transparent',
				padding: label ? '5px 13px 6px' : '0',
				textShadow: '0 0 6px rgba(244,241,234,0.9)',
			}}
		>
			{text}
		</div>
	</div>
);

/* ---------------------------------------------------------------- end card */

/** End of page: the handle set as a colophon, with the three numbers the page turned on. */
export type Recap = {label: string; value: string; sub: string};
export const EndCard: React.FC<{from: number; recap: Recap[]}> = ({from, recap}) => {
	const frame = useCurrentFrame();
	const o = lin(frame, from, from + 10);
	const k = ramp(frame, from, from + 16);
	return (
		<>
			<Rule y={560} from={from} dur={16} weight={2.5} alpha={0.42} />
			<Rule y={1258} from={from + 6} dur={16} weight={2.5} alpha={0.42} />
			<div
				style={{
					position: 'absolute',
					left: 60,
					top: 612,
					width: 960,
					textAlign: 'center',
					opacity: o,
				}}
			>
				<div style={{...smallCaps(24, 0.55), letterSpacing: '0.34em'}}>END OF PAGE</div>
				<div
					style={{
						marginTop: 30,
						fontFamily: FONT.head,
						fontWeight: 800,
						fontSize: 122,
						lineHeight: 0.9,
						letterSpacing: '-0.03em',
						color: P.ink,
						transform: `scale(${0.96 + 0.04 * k})`,
						...tabular,
					}}
				>
					@therollupco
				</div>
			</div>

			{/* the three numbers the page turned on */}
			<div style={{position: 'absolute', left: 60, top: 880, width: 960, display: 'flex', justifyContent: 'space-between', opacity: lin(frame, from + 10, from + 22)}}>
				{recap.map((r) => (
					<div key={r.label} style={{width: 300}}>
						<div style={{...smallCaps(17, 0.45), letterSpacing: '0.18em'}}>{r.label}</div>
						<div style={{fontFamily: FONT.num, fontWeight: 800, fontSize: 62, lineHeight: 1, color: r.value.startsWith('−') ? P.red : P.accentInk, marginTop: 8, ...tabular}}>{r.value}</div>
						<div style={{...smallCaps(15, 0.35), letterSpacing: '0.16em', marginTop: 6}}>{r.sub}</div>
					</div>
				))}
			</div>

			<div style={{position: 'absolute', left: 60, top: 1112, width: 960, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 16, opacity: lin(frame, from + 18, from + 30)}}>
				<div style={{width: 46, height: 2, background: P.accent}} />
				<div style={{...smallCaps(24, 0.8), fontWeight: 600, letterSpacing: '0.2em'}}>THE ROLLUP · MARKETS DESK</div>
				<div style={{width: 46, height: 2, background: P.accent}} />
			</div>
		</>
	);
};

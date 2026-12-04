import React from 'react';
import {useCurrentFrame} from 'remotion';
import {draw, pop, easeOut, lin} from '../lib/anim';
import {FONT} from '../lib/fonts';
import {P, T, smallCaps, tabular} from '../lib/theme';

/* ------------------------------------------------------------------- rules */

/** A hairline that draws itself left-to-right in `dur` frames and then holds. */
export const Rule: React.FC<{
	y: number;
	x0?: number;
	x1?: number;
	from?: number;
	dur?: number;
	weight?: number;
	alpha?: number;
	color?: string;
}> = ({y, x0 = 60, x1 = 1020, from = 0, dur = 12, weight = 1, alpha = 0.18, color}) => {
	const frame = useCurrentFrame();
	const k = draw(frame, from, dur);
	return (
		<div
			style={{
				position: 'absolute',
				left: x0,
				top: y,
				width: x1 - x0,
				height: weight,
				background: color ?? `rgba(20,16,14,${alpha})`,
				transform: `scaleX(${k})`,
				transformOrigin: '0% 50%',
			}}
		/>
	);
};

/** A vertical column rule. */
export const VRule: React.FC<{x: number; y0: number; y1: number; from?: number; alpha?: number}> = ({
	x,
	y0,
	y1,
	from = 0,
	alpha = 0.18,
}) => {
	const frame = useCurrentFrame();
	const k = draw(frame, from, 12);
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y0,
				width: 1,
				height: (y1 - y0) * k,
				background: `rgba(20,16,14,${alpha})`,
			}}
		/>
	);
};

/* -------------------------------------------------------------------- type */

/** Small-caps kicker / label. Always letterspaced, never more than a line. */
export const Label: React.FC<{
	children: React.ReactNode;
	x?: number;
	y?: number;
	size?: number;
	alpha?: number;
	right?: number;
	style?: React.CSSProperties;
}> = ({children, x = 60, y, size = T.label, alpha = 0.7, right, style}) => (
	<div
		style={{
			position: 'absolute',
			left: x,
			top: y,
			...(right !== undefined ? {right, left: undefined} : {}),
			...smallCaps(size, alpha),
			...style,
		}}
	>
		{children}
	</div>
);

/** A giant condensed numeral. Tabular, so a counting figure never reflows its neighbours. */
export const Num: React.FC<{
	children: React.ReactNode;
	x?: number;
	y?: number;
	size: number;
	color?: string;
	alpha?: number;
	right?: number;
	style?: React.CSSProperties;
}> = ({children, x = 60, y, size, color = P.ink, alpha = 1, right, style}) => (
	<div
		style={{
			position: 'absolute',
			left: right !== undefined ? undefined : x,
			right,
			top: y,
			fontFamily: FONT.num,
			fontWeight: 800,
			fontSize: size,
			lineHeight: 0.86,
			letterSpacing: '-0.02em',
			color,
			opacity: alpha,
			...tabular,
			...style,
		}}
	>
		{children}
	</div>
);

/* ------------------------------------------------------------------- stamp */

/**
 * The rubber stamp: a letterpress rectangle laid over the page at an angle. It arrives in six
 * frames with no bounce — the stamp is pressed, not thrown — and sits at 92 % opacity so the
 * paper shows through the ink.
 */
export const Stamp: React.FC<{
	text: string;
	from: number;
	x: number;
	y: number;
	color?: string;
	size?: number;
	rotate?: number;
	width?: number;
}> = ({text, from, x, y, color = P.red, size = 26, rotate = -4.5, width}) => {
	const frame = useCurrentFrame();
	const k = pop(frame, from, {damping: 30, stiffness: 260, mass: 0.4});
	if (k <= 0.001) return null;
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y,
				width,
				display: 'flex',
				justifyContent: 'center',
				transform: `rotate(${rotate}deg) scale(${1.22 - 0.22 * k})`,
				opacity: 0.94 * Math.min(1, k * 1.6),
			}}
		>
			<div
				style={{
					border: `3px solid ${color}`,
					borderRadius: 2,
					padding: '7px 13px 6px',
					fontFamily: FONT.head,
					fontWeight: 800,
					fontSize: size,
					lineHeight: 1,
					letterSpacing: '0.13em',
					color,
					textTransform: 'uppercase',
					whiteSpace: 'nowrap',
					boxShadow: `inset 0 0 0 1px rgba(244,241,234,0.55)`,
				}}
			>
				{text}
			</div>
		</div>
	);
};

/* -------------------------------------------------------------- pull quote */

/**
 * A pull-quote set the way a page sets one: a hanging quote mark in the accent, the sentence in
 * the reading face at sentence case (so it is visibly *not* the headline), then a rule and the
 * attribution in small caps.
 */
export const PullQuote: React.FC<{
	text: string;
	who: string;
	role?: string;
	x?: number;
	y?: number;
	width?: number;
	size?: number;
	from?: number;
	ruleColor?: string;
}> = ({text, who, role, x = 60, y, width = 960, size = T.quote, from = 0, ruleColor = P.accent}) => {
	const frame = useCurrentFrame();
	const k = easeOut(frame, from, from + 12);
	const o = lin(frame, from, from + 8);
	return (
		<div style={{position: 'absolute', left: x, top: y, width, opacity: o}}>
			<div
				style={{
					position: 'absolute',
					left: -10,
					top: -size * 0.62,
					fontFamily: FONT.head,
					fontWeight: 800,
					fontSize: size * 2.1,
					lineHeight: 1,
					color: ruleColor,
					opacity: 0.9,
				}}
			>
				”
			</div>
			<div
				style={{
					fontFamily: FONT.body,
					fontWeight: 500,
					fontSize: size,
					lineHeight: 1.24,
					letterSpacing: '-0.012em',
					color: P.ink,
					transform: `translateY(${(1 - k) * 10}px)`,
				}}
			>
				{text}
			</div>
			<div style={{display: 'flex', alignItems: 'center', gap: 14, marginTop: 26}}>
				<div style={{width: 34, height: 2, background: ruleColor}} />
				<div style={{...smallCaps(T.attrib, 0.86), fontWeight: 600}}>{who}</div>
				{role ? <div style={{...smallCaps(T.attrib, 0.5), letterSpacing: '0.16em'}}>{role}</div> : null}
			</div>
		</div>
	);
};

/* ------------------------------------------------------------------- charts */

/** One measured bar: a track rule, a fill that wipes in from the origin, and a cap tick. */
export const Bar: React.FC<{
	x: number;
	y: number;
	w: number;
	h: number;
	from: number;
	color?: string;
	alpha?: number;
	cap?: boolean;
}> = ({x, y, w, h, from, color = P.accent, alpha = 1, cap = true}) => {
	const frame = useCurrentFrame();
	const k = easeOut(frame, from, from + 14);
	return (
		<>
			<div
				style={{
					position: 'absolute',
					left: x,
					top: y,
					width: Math.max(0, w * k),
					height: h,
					background: color,
					opacity: alpha,
				}}
			/>
			{cap ? (
				<div
					style={{
						position: 'absolute',
						left: x + Math.max(0, w * k) - 1,
						top: y - 6,
						width: 2,
						height: h + 12,
						background: color,
						opacity: k,
					}}
				/>
			) : null}
		</>
	);
};

/** Axis ticks + numerals under a measured scale. `ticks` are values in data units. */
export const Scale: React.FC<{
	x: number;
	y: number;
	w: number;
	min: number;
	max: number;
	ticks: number[];
	labels?: string[];
	from?: number;
	size?: number;
	tickHeight?: number;
	labelBelow?: boolean;
	alpha?: number;
}> = ({x, y, w, min, max, ticks, labels, from = 0, size = 21, tickHeight = 7, labelBelow = true, alpha = 0.55}) => {
	const frame = useCurrentFrame();
	const k = draw(frame, from, 12);
	const px = (v: number) => x + ((v - min) / (max - min)) * w;
	return (
		<>
			<div
				style={{
					position: 'absolute',
					left: x,
					top: y,
					width: w * k,
					height: 1,
					background: `rgba(20,16,14,${alpha})`,
				}}
			/>
			{ticks.map((v, i) => {
				const left = px(v);
				if (left > x + w * k + 0.5) return null;
				return (
					<React.Fragment key={`t-${v}-${i}`}>
						<div
							style={{
								position: 'absolute',
								left,
								top: labelBelow ? y : y - tickHeight,
								width: 1,
								height: tickHeight,
								background: `rgba(20,16,14,${alpha})`,
							}}
						/>
						<div
							style={{
								position: 'absolute',
								left,
								top: labelBelow ? y + tickHeight + 7 : y - tickHeight - size - 6,
								transform: 'translateX(-50%)',
								fontFamily: FONT.body,
								fontWeight: 500,
								fontSize: size,
								letterSpacing: '0.06em',
								color: `rgba(20,16,14,${alpha + 0.12})`,
								whiteSpace: 'nowrap',
								...tabular,
							}}
						>
							{labels ? labels[i] : String(v)}
						</div>
					</React.Fragment>
				);
			})}
		</>
	);
};

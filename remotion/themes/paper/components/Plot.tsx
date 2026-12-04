import React from 'react';
import {line as d3line, curveMonotoneX} from 'd3-shape';
import {scaleLinear, scaleUtc} from 'd3-scale';
import {useCurrentFrame} from 'remotion';
import {ease, easeOut, lin} from '../lib/anim';
import {FONT, WEIGHT} from '../lib/fonts';
import {P, smallCaps, tabular} from '../lib/theme';

export type PlotPoint = {date: string; value: number};

type Tick = {date: string; label: string};

/**
 * The one chart engine in the film: hairline axes, a zero rule, a monotone key-close line that
 * reveals left-to-right through a clip, anchor dots, and an optional playhead (a printed rule
 * with a date tab) that can be swept and then parked.
 *
 * Everything is SVG in page coordinates, so a graphic can put a DOM callout card on top of the
 * exact point the line reached.
 */
export const Plot: React.FC<{
	id: string;
	points: PlotPoint[];
	x0: number;
	x1: number;
	y0: number;
	y1: number;
	xDomain: [string, string];
	yDomain: [number, number];
	lineColor?: string;
	lineWidth?: number;
	drawFrom?: number;
	drawDur?: number;
	zeroRule?: boolean;
	zeroLabel?: string;
	xTicks?: Tick[];
	yTicks?: {value: number; label: string}[];
	yTickSide?: 'left' | 'right' | 'none';
	dotIndexes?: number[];
	dotRadius?: number;
	/** 0..1 across the x domain; undefined = no playhead */
	playhead?: number;
	playheadLabel?: string;
	playheadFrom?: number;
	/** vertical dashed rule at this date (target lines, event rules) */
	markers?: {date: string; color?: string; dashed?: boolean}[];
	axisColor?: string;
}> = ({
	id,
	points,
	x0,
	x1,
	y0,
	y1,
	xDomain,
	yDomain,
	lineColor = P.accent,
	lineWidth = 3.5,
	drawFrom = 0,
	drawDur = 40,
	zeroRule = false,
	zeroLabel,
	xTicks = [],
	yTicks = [],
	yTickSide = 'none',
	dotIndexes = [],
	dotRadius = 5,
	playhead,
	playheadLabel,
	playheadFrom = 0,
	markers = [],
	axisColor,
}) => {
	const frame = useCurrentFrame();
	const axis = axisColor ?? 'rgba(20,16,14,0.45)';

	const sx = scaleUtc()
		.domain([new Date(`${xDomain[0]}T00:00:00Z`), new Date(`${xDomain[1]}T00:00:00Z`)])
		.range([x0, x1]);
	const sy = scaleLinear().domain(yDomain).range([y1, y0]);

	const pts = points.map((p) => ({x: sx(new Date(`${p.date}T00:00:00Z`)), y: sy(p.value)}));
	const path = d3line<{x: number; y: number}>()
		.x((p) => p.x)
		.y((p) => p.y)
		.curve(curveMonotoneX)(pts);

	const reveal = easeOut(frame, drawFrom, drawFrom + drawDur);
	const zeroY = sy(0);
	const clipId = `clip-${id}`;

	const phX = playhead !== undefined ? x0 + (x1 - x0) * Math.min(1, Math.max(0, playhead)) : null;
	const phO = playhead !== undefined ? ease(frame, playheadFrom, playheadFrom + 8) : 0;

	return (
		<>
			<svg
				width={1080}
				height={1920}
				style={{position: 'absolute', left: 0, top: 0, pointerEvents: 'none'}}
			>
				<defs>
					<clipPath id={clipId}>
						<rect x={x0 - 4} y={y0 - 40} width={Math.max(0, (x1 - x0 + 8) * reveal)} height={y1 - y0 + 80} />
					</clipPath>
				</defs>

				{/* horizontal rules for the y ticks */}
				{yTicks.map((t) => (
					<line
						key={`gy-${t.value}`}
						x1={x0}
						x2={x1}
						y1={sy(t.value)}
						y2={sy(t.value)}
						stroke="rgba(20,16,14,0.12)"
						strokeWidth={1}
					/>
				))}

				{/* the zero rule is the only emphasised horizontal line on a market page */}
				{zeroRule ? (
					<line x1={x0} x2={x1} y1={zeroY} y2={zeroY} stroke="rgba(20,16,14,0.42)" strokeWidth={1.5} />
				) : null}

				{/* marker rules (targets) */}
				{markers.map((m, i) => {
					const mx = sx(new Date(`${m.date}T00:00:00Z`));
					return (
						<line
							key={`m-${i}`}
							x1={mx}
							x2={mx}
							y1={y0}
							y2={y1}
							stroke={m.color ?? P.ink}
							strokeWidth={1.5}
							strokeDasharray={m.dashed === false ? undefined : '5 5'}
							opacity={0.5 * lin(frame, drawFrom, drawFrom + 10)}
						/>
					);
				})}

				{/* the line */}
				<g clipPath={`url(#${clipId})`}>
					{path ? (
						<path d={path} fill="none" stroke={lineColor} strokeWidth={lineWidth} strokeLinecap="round" strokeLinejoin="round" />
					) : null}
				</g>

				{/* anchor dots — revealed with the line */}
				{dotIndexes.map((i) => {
					const p = pts[i];
					if (!p) return null;
					if (reveal * (x1 - x0) + x0 < p.x - 1) return null;
					return <circle key={`d-${i}`} cx={p.x} cy={p.y} r={dotRadius} fill={lineColor} />;
				})}

				{/* playhead */}
				{phX !== null ? (
					<g opacity={phO}>
						<line x1={phX} x2={phX} y1={y0 - 22} y2={y1} stroke={P.ink} strokeWidth={1.75} />
					</g>
				) : null}

				{/* axes */}
				<line x1={x0} x2={x1} y1={y1} y2={y1} stroke={axis} strokeWidth={1} />
				{xTicks.map((t) => {
					const tx = sx(new Date(`${t.date}T00:00:00Z`));
					return (
						<g key={`x-${t.date}`}>
							<line x1={tx} x2={tx} y1={y1} y2={y1 + 7} stroke={axis} strokeWidth={1} />
							<text
								x={tx}
								y={y1 + 30}
								textAnchor="middle"
								style={{
									fontFamily: FONT.body,
									fontWeight: WEIGHT.body,
									fontSize: 21,
									letterSpacing: '0.08em',
									fill: 'rgba(20,16,14,0.6)',
								}}
							>
								{t.label}
							</text>
						</g>
					);
				})}
				{yTicks.map((t) => (
					<text
						key={`y-${t.value}`}
						x={yTickSide === 'right' ? x1 + 10 : x0 - 12}
						y={sy(t.value) + 7}
						textAnchor={yTickSide === 'right' ? 'start' : 'end'}
						style={{
							fontFamily: FONT.body,
							fontWeight: WEIGHT.body,
							fontSize: 21,
							letterSpacing: '0.04em',
							fill: 'rgba(20,16,14,0.55)',
							...tabular,
						}}
					>
						{t.label}
					</text>
				))}
				{zeroRule && zeroLabel ? (
					<text
						x={x0 - 12}
						y={zeroY + 7}
						textAnchor="end"
						style={{
							fontFamily: FONT.body,
							fontWeight: 500,
							fontSize: 21,
							fill: 'rgba(20,16,14,0.7)',
						}}
					>
						{zeroLabel}
					</text>
				) : null}
			</svg>

			{/* the playhead's date tab, in DOM so it can use the page's type */}
			{phX !== null && playheadLabel ? (
				<div
					style={{
						position: 'absolute',
						left: phX,
						top: y0 - 56,
						transform: 'translateX(-50%)',
						opacity: phO,
						...smallCaps(21, 0.9),
						fontWeight: 600,
						background: P.ink,
						color: P.paper,
						padding: '4px 9px 3px',
						letterSpacing: '0.14em',
					}}
				>
					{playheadLabel}
				</div>
			) : null}
		</>
	);
};

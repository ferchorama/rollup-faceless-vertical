/** White v3 motion kit: Lucide icons that land and keep moving, paths that draw, things that travel.
 *  Everything is a pure function of the frame (seek-safe). Ink and the #F7931A accent only. */
import React from 'react';
import {useCurrentFrame} from 'remotion';
import type {LucideIcon} from 'lucide-react';
import {easeOut, lin, pop} from '../lib/anim';
import {P} from '../lib/theme';

/** A Lucide icon placed by its top-left corner. Lands with a damped pop (scale 0.5 -> 1, -14° -> 0),
 *  then idles: `wobble` degrees of sway, `bob` px of float, `spin` degrees per frame. */
export const Ico: React.FC<{
	I: LucideIcon; at: number; x: number; y: number; size: number; color?: string; sw?: number;
	wobble?: number; bob?: number; spin?: number; alpha?: number; phase?: number;
}> = ({I, at, x, y, size, color = P.ink, sw = 2, wobble = 0, bob = 0, spin = 0, alpha = 1, phase = 0}) => {
	const f = useCurrentFrame();
	if (f < at) return null;
	const k = pop(f, at, {damping: 14, stiffness: 170, mass: 0.6});
	const t = f - at + phase;
	const rot = (1 - Math.min(1, k)) * -14 + wobble * Math.sin(t / 7) + spin * t;
	const dy = bob * Math.sin(t / 9);
	return (
		<div style={{position: 'absolute', left: x, top: y, width: size, height: size, opacity: alpha * Math.min(1, k * 1.8),
			transform: `translateY(${dy}px) rotate(${rot}deg) scale(${0.5 + 0.5 * k})`}}>
			<I size={size} color={color} strokeWidth={sw} absoluteStrokeWidth={false} />
		</div>
	);
};

/** An SVG path that draws itself (solid: stroke reveal; dashed: left-to-right wipe). */
export const DrawPath: React.FC<{
	d: string; at: number; dur?: number; x: number; y: number; w: number; h: number; color?: string; sw?: number;
	dashed?: boolean; arrow?: boolean; alpha?: number;
}> = ({d, at, dur = 16, x, y, w, h, color = P.ink, sw = 3, dashed = false, arrow = false, alpha = 1}) => {
	const f = useCurrentFrame();
	if (f < at) return null;
	const k = easeOut(f, at, at + dur);
	const id = `m${Math.abs(Math.round(x * 7 + y * 13 + w))}`;
	return (
		<svg style={{position: 'absolute', left: x, top: y, overflow: 'visible', opacity: alpha}} width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
			{arrow ? (
				<defs>
					<marker id={id} viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
						<path d="M0,0 L10,5 L0,10 z" fill={color} />
					</marker>
				</defs>
			) : null}
			{dashed ? (
				<>
					<clipPath id={`${id}c`}><rect x={-20} y={-40} width={(w + 40) * k} height={h + 80} /></clipPath>
					<path d={d} fill="none" stroke={color} strokeWidth={sw} strokeDasharray="10 9" strokeLinecap="round" clipPath={`url(#${id}c)`} markerEnd={arrow && k > 0.98 ? `url(#${id})` : undefined} />
				</>
			) : (
				<path d={d} fill="none" stroke={color} strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" pathLength={1}
					strokeDasharray={1} strokeDashoffset={1 - k} markerEnd={arrow && k > 0.98 ? `url(#${id})` : undefined} />
			)}
		</svg>
	);
};

/** A circle outline drawing itself around a point (cx, cy). */
export const Ring: React.FC<{at: number; cx: number; cy: number; r: number; color?: string; sw?: number; dur?: number}> = ({at, cx, cy, r, color = P.ink, sw = 3, dur = 16}) => {
	const f = useCurrentFrame();
	if (f < at) return null;
	const k = easeOut(f, at, at + dur);
	return (
		<svg style={{position: 'absolute', left: cx - r - sw, top: cy - r - sw, overflow: 'visible'}} width={2 * (r + sw)} height={2 * (r + sw)}>
			<circle cx={r + sw} cy={r + sw} r={r} fill="none" stroke={color} strokeWidth={sw} pathLength={1} strokeDasharray={1} strokeDashoffset={1 - k}
				transform={`rotate(-90 ${r + sw} ${r + sw})`} />
		</svg>
	);
};

/** Position along a polyline at progress k (0..1). */
export const along = (pts: [number, number][], k: number): [number, number] => {
	const seg = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
	let d = Math.max(0, Math.min(1, k)) * seg.reduce((a, b) => a + b, 0);
	for (let i = 0; i < seg.length; i++) {
		if (d <= seg[i] || i === seg.length - 1) {
			const u = seg[i] ? Math.min(1, d / seg[i]) : 0;
			return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * u, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * u];
		}
		d -= seg[i];
	}
	return pts[pts.length - 1];
};

/** Something that travels a polyline between frames `a` and `b` (eased out), centred on the path. */
export const Travel: React.FC<{a: number; b: number; pts: [number, number][]; size: number; hold?: boolean; children: React.ReactNode}> = ({a, b, pts, size, hold = true, children}) => {
	const f = useCurrentFrame();
	if (f < a || (!hold && f > b)) return null;
	const [x, y] = along(pts, easeOut(f, a, b));
	return <div style={{position: 'absolute', left: x - size / 2, top: y - size / 2, width: size, height: size, opacity: lin(f, a, a + 4)}}>{children}</div>;
};

/** A count that ticks to a views figure like "406K" / "6.1M" in quantised steps. */
export const views = (f: number, at: number, v: string): string => {
	const m = v.match(/^([\d.]+)([KM])$/);
	if (!m) return v;
	const n = parseFloat(m[1]);
	const dec = m[1].includes('.') ? 1 : 0;
	const k = Math.round(lin(f, at, at + 20) * 20) / 20;
	return `${(n * k).toFixed(dec)}${m[2]}`;
};

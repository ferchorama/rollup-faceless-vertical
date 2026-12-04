import React from 'react';
import {Img, staticFile, useCurrentFrame} from 'remotion';
import {easeOut, lin, pop} from '../lib/anim';
import {FONT} from '../lib/fonts';
import {P, smallCaps, tabular} from '../lib/theme';
import {views as tick} from './Motion';

/** A movement: the page's data block for one stretch of the act. It slides 12 px into place and
 *  is cut (not cross-faded) when the next movement starts. */
export const Mv: React.FC<{a: number; b?: number; children: React.ReactNode}> = ({a, b = 1e9, children}) => {
	const f = useCurrentFrame();
	if (f < a || f >= b) return null;
	const k = easeOut(f, a, a + 12);
	return (
		<div style={{position: 'absolute', inset: 0, opacity: lin(f, a, a + 8), transform: `translateY(${(1 - k) * 12}px)`}}>
			{children}
		</div>
	);
};

/** Row ink: set on the page in a light ink from the start, inked to full when the voice reaches it. */
export const ink = (f: number, at: number): number => lin(f, at, at + 8, 0.3, 1);

/** Shown only from `at`, sliding 10 px up into its line. */
export const In: React.FC<{at: number; x?: number; y: number; w?: number; style?: React.CSSProperties; children: React.ReactNode}> = ({at, x = 60, y, w, style, children}) => {
	const f = useCurrentFrame();
	if (f < at) return null;
	const k = easeOut(f, at, at + 12);
	return <div style={{position: 'absolute', left: x, top: y, width: w, opacity: lin(f, at, at + 8), transform: `translateY(${(1 - k) * 10}px)`, ...style}}>{children}</div>;
};

export const Head: React.FC<{size?: number; color?: string; style?: React.CSSProperties; children: React.ReactNode}> = ({size = 64, color = P.ink, style, children}) => (
	<div style={{fontFamily: FONT.head, fontWeight: 800, fontSize: size, lineHeight: 0.92, letterSpacing: '-0.02em', textTransform: 'uppercase', color, ...tabular, ...style}}>{children}</div>
);

export const Body: React.FC<{size?: number; alpha?: number; style?: React.CSSProperties; children: React.ReactNode}> = ({size = 32, alpha = 1, style, children}) => (
	<div style={{fontFamily: FONT.body, fontWeight: 500, fontSize: size, lineHeight: 1.28, letterSpacing: '-0.005em', color: `rgba(20,16,14,${alpha})`, ...style}}>{children}</div>
);

export const Small: React.FC<{size?: number; alpha?: number; y?: number; style?: React.CSSProperties; children: React.ReactNode}> = ({size = 23, alpha = 0.7, y, style, children}) => (
	<div style={{...smallCaps(size, alpha), ...(y !== undefined ? {top: y} : {}), ...style}}>{children}</div>
);

/** An X profile picture as a printed halftone-ish circle: grayscale, ink keyline. */
export const Pfp: React.FC<{handle: string; size?: number}> = ({handle, size = 76}) => (
	<Img
		src={staticFile(`avatars/${handle.replace(/^@/, '').toLowerCase()}.jpg`)}
		style={{width: size, height: size, borderRadius: size / 2, objectFit: 'cover', flex: 'none', filter: 'grayscale(1) contrast(1.05)', border: `2px solid ${P.accent}`, boxSizing: 'border-box'}}
	/>
);

/** A brand mark at credit size, on the paper. */
export const Mark: React.FC<{src: string; size?: number}> = ({src, size = 44}) => (
	<div style={{width: size, height: size, display: 'flex', alignItems: 'center', justifyContent: 'center', flex: 'none'}}>
		<Img src={staticFile(src)} style={{maxWidth: size, maxHeight: size, objectFit: 'contain'}} />
	</div>
);

/** The stop-press block: a quoted X post set as a bordered block on the page. */
export const StopPress: React.FC<{
	at: number; y: number; handle: string; name: string; role?: string; date: string; views?: string; children: React.ReactNode;
}> = ({at, y, handle, name, role, date, views, children}) => {
	const f = useCurrentFrame();
	if (f < at) return null;
	const k = pop(f, at);
	return (
		<div style={{position: 'absolute', left: 60, top: y, width: 960, boxSizing: 'border-box', border: `2px solid ${P.accent}`, padding: '20px 28px 20px',
			background: P.paper, opacity: Math.min(1, k * 1.6), transform: `translateX(${(1 - Math.min(1, k)) * 90}px)`}}>
			<div style={{display: 'flex', alignItems: 'center', gap: 20}}>
				<Pfp handle={handle} />
				<div style={{flex: 1, minWidth: 0}}>
					<div style={{display: 'flex', alignItems: 'baseline', gap: 14}}>
						<Head size={40}>{name}</Head>
						<Small size={23} alpha={0.55}>{handle}</Small>
					</div>
					{role ? <Small size={23} alpha={0.55} style={{marginTop: 6}}>{role}</Small> : null}
				</div>
				<div style={{textAlign: 'right'}}>
					<Small size={20} alpha={0.5}>{date}</Small>
					{views ? <Small size={22} alpha={0.75} style={{marginTop: 6, color: P.accentInk}}>{tick(f, at + 6, views)} VIEWS</Small> : null}
				</div>
			</div>
			<div style={{marginTop: 14}}>{children}</div>
		</div>
	);
};

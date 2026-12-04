import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {lin} from '../lib/anim';
import {FONT} from '../lib/fonts';
import {P} from '../lib/theme';

/**
 * The sheet: flat paper stock, one printed cut, then the fibre plate over everything.
 *
 * The photograph is **confined to a framed window** in the lower grid — a plate with a hairline
 * rule above it and a caption line beneath, the way a picture is set into a printed page. The rest
 * of the page is paper at full brightness, so no line of type ever sits on a photograph.
 *
 * It still pushes in 1.00 → 1.06 across the act: the camera never settles, it just creeps.
 */
export const PLATE = {x: 60, y0: 1500, h: 268, w: 960};

export const Sheet: React.FC<{
	photo: string;
	dur: number;
	/** `false` on portrait acts: the portrait is that act's picture. */
	plate?: boolean;
	/** Small caption under the plate. */
	plateCaption?: string;
}> = ({photo, dur, plate = true, plateCaption = ''}) => {
	const frame = useCurrentFrame();
	const t = dur > 1 ? Math.min(1, Math.max(0, frame / (dur - 1))) : 0;
	const scale = 1 + 0.06 * t;
	const inAt = lin(frame, 6, 26);

	return (
		<AbsoluteFill style={{backgroundColor: P.paper, overflow: 'hidden'}}>
			{/* 1 · the printed cut: one framed window, hairline rule, caption line */}
			{plate ? (
				<div style={{position: 'absolute', left: PLATE.x, top: PLATE.y0, width: PLATE.w}}>
					<div style={{height: 1, background: 'rgba(20,16,14,0.42)', opacity: inAt}} />
					<div style={{height: PLATE.h, overflow: 'hidden', marginTop: 0}}>
						<div
							style={{
								width: '100%',
								height: '100%',
								transform: `scale(${scale})`,
								transformOrigin: '50% 50%',
								opacity: inAt,
							}}
						>
							<Img
								src={staticFile(photo)}
								style={{
									width: '100%',
									height: '100%',
									objectFit: 'cover',
									display: 'block',
									filter: 'grayscale(1) contrast(1.04) brightness(0.98)',
								}}
							/>
						</div>
					</div>
					<div
						style={{
							marginTop: 10,
							fontFamily: FONT.caption,
							fontWeight: 600,
							fontSize: 15,
							letterSpacing: '0.22em',
							textTransform: 'uppercase',
							color: 'rgba(20,16,14,0.52)',
							opacity: inAt,
							whiteSpace: 'nowrap',
						}}
					>
						{plateCaption}
					</div>
				</div>
			) : null}

			{/* 2 · fibre, in multiply so it stays a texture in the stock rather than a grey film */}
			<AbsoluteFill style={{mixBlendMode: 'multiply', opacity: 0.42}}>
				<Img
					src={staticFile('paper-grain.png')}
					style={{width: '100%', height: '100%', objectFit: 'cover', display: 'block'}}
				/>
			</AbsoluteFill>

			{/* 3 · a whisper of ink at the edges, the way a press lays down its margin */}
			<AbsoluteFill
				style={{
					background:
						'radial-gradient(ellipse 78% 68% at 50% 44%, rgba(20,16,14,0) 62%, rgba(20,16,14,0.035) 88%, rgba(20,16,14,0.06) 100%)',
				}}
			/>
		</AbsoluteFill>
	);
};

/** The knocked-back box the data blocks are set in. No border: the rules above and below do that. */
export const Panel: React.FC<{y0: number; y1: number; opacity?: number}> = ({y0, y1, opacity = 0.6}) => (
	<div
		style={{
			position: 'absolute',
			left: 0,
			top: y0,
			width: 1080,
			height: y1 - y0,
			background: `rgba(244,241,234,${opacity})`,
		}}
	/>
);

/** Flat paper, for the end card and anywhere the photo should be gone entirely. */
export const PlainSheet: React.FC = () => {
	const frame = useCurrentFrame();
	const o = lin(frame, 0, 10);
	return (
		<AbsoluteFill style={{backgroundColor: P.paper}}>
			<AbsoluteFill style={{mixBlendMode: 'multiply', opacity: 0.42 * o}}>
				<Img
					src={staticFile('paper-grain.png')}
					style={{width: '100%', height: '100%', objectFit: 'cover', display: 'block'}}
				/>
			</AbsoluteFill>
		</AbsoluteFill>
	);
};

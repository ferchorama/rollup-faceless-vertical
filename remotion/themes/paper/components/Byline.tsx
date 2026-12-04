import React from 'react';
import {Img, staticFile} from 'remotion';
import {HOST} from '../data/talent';
import {FONT} from '../lib/fonts';
import {P, smallCaps} from '../lib/theme';

/** The host's byline, set like a columnist's credit opposite the masthead chip (y 40-148):
 *  a B&W portrait circle with an ink keyline, the name in condensed caps, handle and role in small caps. */
export const Byline: React.FC = () => (
	<div style={{position: 'absolute', left: 60, top: 40, height: 108, display: 'flex', alignItems: 'center', gap: 20}}>
		<Img src={staticFile(HOST.avatar)} style={{width: 100, height: 100, borderRadius: 50, objectFit: 'cover', filter: 'grayscale(1) contrast(1.05)', border: `2.5px solid ${P.ink}`, boxSizing: 'border-box'}} />
		<div>
			<div style={{display: 'flex', alignItems: 'baseline', gap: 14}}>
				<span style={{fontFamily: FONT.head, fontWeight: 800, fontSize: 48, lineHeight: 1, letterSpacing: '-0.01em', color: P.ink}}>{HOST.name}</span>
				<span style={{fontFamily: FONT.body, fontWeight: 500, fontSize: 28, color: P.accentInk}}>{HOST.handle}</span>
			</div>
			<div style={{...smallCaps(22, 0.6), marginTop: 10}}>CO-FOUNDER, THE ROLLUP</div>
		</div>
	</div>
);

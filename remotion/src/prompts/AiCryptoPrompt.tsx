import React from 'react';
import {AbsoluteFill, Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {CAPTIONS, SCENES, TOTAL} from './aicrypto.data';

/**
 * "AI vs your bank" — the prompt house system.
 *
 * Zones: headline 250-520 · main visual 540-1300 · captions 1330-1520 · type x60-1020.
 * The film is a SHOT LIST, not five long scenes: every beat is cut into 4-6 s shots, and each
 * shot changes the headline and the visual (chart, card, grid, bars, portrait, big number), so
 * the frame is never held for longer than a shot.
 */

const BG = '#0B0B0F';
const INK = '#FFFFFF';
const MUTED = '#A1A1AA';
const ACCENT = '#FFED00';
const GREEN = '#22C55E';
const RED = '#EF4444';
const CARD = '#16161D';
const HEAD = 'RollupBarlow, Barlow, sans-serif';
const UI = 'RollupInter, Inter, sans-serif';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const SCENE_ACCENT = ['#FFED00', '#FFB020', '#B57BFF', '#FF4A4A', '#5B8CFF'];
const accentOf = (sec: number) => {
	const i = SCENES.findIndex((s) => sec >= s.start && sec < s.end);
	return SCENE_ACCENT[Math.max(0, i)] ?? ACCENT;
};

const CHAPTER = ['THE QUESTION', 'THE WEEK', 'THE CLAIM', 'THE RECORD', 'THE ASSUMPTION'];

const PHOTO: Record<string, string> = {
	hook: 'bg/secured-laptop.jpg',
	event: 'bg/bank-of-england.jpg',
	mechanism: 'bg/datacenter.jpg',
	stake: 'bg/enigma.jpg',
	next: 'bg/code-monitor.jpg',
};
const PORTRAIT: Record<string, string> = {
	event: 'portraits/bailey_cut.png',
	mechanism: 'portraits/musk_cut.png',
};

type Visual = 'open' | 'chart' | 'rail' | 'cards' | 'grid' | 'bars' | 'big' | 'close';
type Shot = {
	from: number;
	to: number;
	head: [string, string];
	visual: Visual;
	cards?: {title: string; body: string; accent?: string}[];
	big?: {value: string; label: string; color?: string};
	portrait?: boolean;
	chip?: string;
	cta?: boolean;
};

const S = (id: string) => SCENES.find((s) => s.id === id) ?? SCENES[0];
const at = (id: string) => S(id).start;

const SHOTS: Shot[] = [
	{from: 0.38, to: 4.681, head: ["THE BANK OF ENGLAND", "WAS ASKED"], visual: 'open'},
	{from: 4.681, to: 5.922, head: ["HE REFUSED", "TO SAY NO"], visual: 'big', big: {"value": "NO", "label": "HE REFUSED TO SAY IT"}},
	{from: 5.922, to: 7.142, head: ["THAT WAS", "NOVEMBER 26TH"], visual: 'rail'},
	{from: 7.142, to: 11.724, head: ["BAILEY COULD NOT", "COMMENT ON THE MODELS"], visual: 'cards', cards: [{"title": "NOV 26", "body": "COULD NOT COMMENT", "accent": "#FF4A4A"}], portrait: true},
	{from: 12.044, to: 13.664, head: ["NATURE REPORTED", "RUMORS"], visual: 'cards', cards: [{"title": "THIS WEEK", "body": "RUMORS, NOT RESULTS"}]},
	{from: 13.664, to: 20.366, head: ["RSA: THE LOCK ON", "THE INTERNET"], visual: 'grid'},
	{from: 20.566, to: 26.108, head: ["MUSK HEARD IT TOO", "MAY HAVE CRACKED RSA-2048"], visual: 'cards', cards: [{"title": "NOV 29", "body": "“HEARD IT TOO”"}], portrait: true},
	{from: 26.328, to: 31.81, head: ["21 CRYPTOGRAPHERS", "LAUNCHED CIRG"], visual: 'big', big: {"value": "21", "label": "CRYPTOGRAPHERS"}},
	{from: 31.81, to: 33.51, head: ["THEIR FIRST STATEMENT?", "STILL BLANK"], visual: 'cards', cards: [{"title": "CIRG", "body": "STILL BLANK", "accent": "#FF4A4A"}]},
	{from: 33.61, to: 36.231, head: ["NOBODY IS SAYING", "IT LOUDLY ENOUGH"], visual: 'cards', cards: [{"title": "NOW", "body": "THE QUIET PART"}]},
	{from: 36.331, to: 37.652, head: ["NO LAB HAS", "CONFIRMED IT"], visual: 'big', big: {"value": "0", "label": "LABS CONFIRMING", "color": "#22C55E"}},
	{from: 37.692, to: 39.132, head: ["NOTHING HAS", "PUBLICLY FALLEN"], visual: 'big', big: {"value": "0", "label": "SYSTEMS DOWN", "color": "#22C55E"}},
	{from: 39.132, to: 41.553, head: ["THE ONE REAL RESULT", "A STRONGER ATTACK ON HAWK"], visual: 'cards', cards: [{"title": "HAWK", "body": "A STRONGER ATTACK"}]},
	{from: 41.813, to: 44.354, head: ["LANDED ON A DESIGN", "WITHDRAWN THE NEXT DAY"], visual: 'cards', cards: [{"title": "HAWK", "body": "WITHDRAWN NEXT DAY", "accent": "#FF4A4A"}]},
	{from: 44.594, to: 49.275, head: ["FORTY YEARS", "THE MATH IS TOO HARD"], visual: 'big', big: {"value": "40", "label": "YEARS OF ASSUMING"}},
	{from: 49.415, to: 53.537, head: ["NOW BEING TESTED", "BY THE FIRST THING IN DECADES"], visual: 'cards', cards: [{"title": "NOW", "body": "THE ASSUMPTION IS TESTED"}]},
	{from: 53.797, to: 57.998, head: ["YOUR BANK LOGIN", "ALMOST CERTAINLY FINE"], visual: 'big', big: {"value": "0", "label": "ACCOUNTS KNOWN LOST", "color": "#22C55E"}},
	{from: 58.138, to: 58.858, head: ["ALMOST", "CERTAINLY."], visual: 'close'},
	{from: 59.278, to: 65.26, head: ["FOLLOW + SUBSCRIBE", "THE ROLLUP"], visual: 'close', cta: true},
];

const shotAt = (sec: number) => SHOTS.find((s) => sec >= s.from && sec < s.to) ?? SHOTS[SHOTS.length - 1];

const PhotoBg: React.FC<{file: string; start: number; end: number}> = ({file, start, end}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - start * fps;
	const span = Math.max(1, (end - start) * fps);
	const scale = interpolate(f, [0, span], [1.0, 1.09], clamp);
	const x = interpolate(f, [0, span], [0, -22], clamp);
	return (
		<AbsoluteFill style={{overflow: 'hidden'}}>
			<Img src={staticFile(file)} style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${scale}) translateX(${x}px)`, filter: 'blur(2px) saturate(0.9)', opacity: 0.95}} />
			<AbsoluteFill style={{background: 'rgba(11,11,15,0.58)'}} />
			<AbsoluteFill style={{background: 'linear-gradient(to bottom, rgba(11,11,15,0.42) 0%, rgba(11,11,15,0.12) 42%, rgba(11,11,15,0.78) 100%)'}} />
		</AbsoluteFill>
	);
};

const Plate: React.FC = () => (
	<AbsoluteFill style={{background: 'transparent'}}>
		<AbsoluteFill style={{backgroundImage: 'linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px)', backgroundSize: '120px 120px'}} />
		<AbsoluteFill style={{background: 'radial-gradient(ellipse 120% 90% at 50% 50%, transparent 42%, rgba(0,0,0,0.72) 100%)'}} />
	</AbsoluteFill>
);

const Logo: React.FC = () => (
	<div style={{position: 'absolute', right: 60, top: 250, width: 190, opacity: 0.9}}>
		<Img src={staticFile('brand/the_rollup_logo_white_dropshadow.png')} style={{width: '100%', display: 'block'}} />
	</div>
);

const Headline: React.FC<{lines: [string, string]; start: number; accent?: string}> = ({lines, start, accent = ACCENT}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - start * fps;
	return (
		<div style={{position: 'absolute', left: 60, top: 330, width: 900}}>
			{lines.map((ln, i) => {
				const p = spring({frame: f - i * 2, fps, config: {damping: 16, stiffness: 140}});
				const size = Math.min(68, Math.floor(880 / (0.56 * Math.max(ln.length, 1))));
				return (
					<div key={i} style={{fontFamily: HEAD, fontWeight: 900, fontSize: size, lineHeight: 1.04, letterSpacing: '-1.6px', textTransform: 'uppercase', color: i === 0 ? INK : accent, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 22}px)`}}>
						{ln}
					</div>
				);
			})}
		</div>
	);
};

const Card: React.FC<{x: number; y: number; w: number; title: string; body: string; accent?: string; at: number}> = ({x, y, w, title, body, accent = ACCENT, at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const p = spring({frame: frame - at * fps, fps, config: {damping: 14, stiffness: 150}});
	return (
		<div style={{position: 'absolute', left: x, top: y, width: w, padding: '22px 26px', borderRadius: 28, background: CARD, border: `2px solid ${accent}`, boxShadow: '0 18px 44px rgba(0,0,0,0.55)', opacity: Math.min(1, p * 4), transform: `translateY(${(1 - p) * 36}px)`}}>
			<div style={{fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.16em', color: accent, textTransform: 'uppercase'}}>{title}</div>
			<div style={{fontFamily: HEAD, fontWeight: 800, fontSize: 46, lineHeight: 1.1, color: INK, marginTop: 8}}>{body}</div>
		</div>
	);
};

const PortraitCut: React.FC<{file: string; at: number}> = ({file, at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const p = spring({frame: f, fps, config: {damping: 14, stiffness: 110, mass: 0.9}});
	const drift = interpolate(f, [0, fps * 8], [0, -12], clamp);
	const H = 620;
	return (
		<>
			{/* rim light behind the figure */}
			<div style={{position: 'absolute', right: 40, top: 540, width: 520, height: 700, borderRadius: '50%', background: 'radial-gradient(ellipse at 55% 55%, rgba(255,237,0,0.14), rgba(255,237,0,0.03) 46%, transparent 72%)', filter: 'blur(8px)'}} />
			<div
				style={{
					position: 'absolute', right: 90, top: 520 + drift, height: H,
					opacity: Math.min(1, p * 1.8),
					transform: `translateX(${(1 - p) * 170}px) scale(${0.9 + 0.1 * p}) rotate(${(1 - p) * 2.6}deg)`,
					transformOrigin: '70% 50%',
					filter: 'drop-shadow(0 18px 44px rgba(0,0,0,0.75))',
				}}
			>
				<Img src={staticFile(file)} style={{height: H, width: 'auto', display: 'block'}} />
			</div>
		</>
	);
};

/** Always-on graphics: scene counter, a live tick rail, and a progress spine. */
const Chrome: React.FC<{sec: number}> = ({sec}) => {
	const act = accentOf(sec);
	const sceneIdx = Math.max(0, SCENES.findIndex((s) => sec >= s.start && sec < s.end));
	const prog = Math.min(1, sec / TOTAL);
	const tick = Math.floor(sec * 2.2);
	return (
		<>
			<div style={{position: 'absolute', left: 60, top: 262, display: 'flex', alignItems: 'baseline', gap: 10}}>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 34, color: ACCENT, fontVariantNumeric: 'tabular-nums'}}>
					{String(sceneIdx + 1).padStart(2, '0')}
				</div>
				<div style={{fontFamily: UI, fontWeight: 700, fontSize: 20, letterSpacing: '0.24em', color: MUTED}}>/ {String(SCENES.length).padStart(2, '0')}</div>
			</div>
			{Array.from({length: 28}).map((_, i) => {
				const lit = i === tick % 28;
				const near = Math.abs(i - (tick % 28)) <= 2;
				return (
					<div
						key={i}
						style={{
							position: 'absolute', right: 4, top: 556 + i * 28, height: 3,
							width: lit ? 54 : near ? 30 : 14,
							background: lit ? act : 'rgba(255,255,255,0.22)',
							opacity: lit ? 1 : near ? 0.7 : 0.4,
							borderRadius: 2,
						}}
					/>
				);
			})}
			<div style={{position: 'absolute', left: 0, right: 0, bottom: 22, height: 6, background: 'rgba(255,255,255,0.12)'}}>
				<div style={{width: `${prog * 100}%`, height: '100%', background: act}} />
			</div>
		</>
	);
};

const HookOpen: React.FC<{at: number}> = ({at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const slam = spring({frame: f, fps, config: {damping: 12, stiffness: 200, mass: 0.6}});
	const stamp = spring({frame: f - 10, fps, config: {damping: 9, stiffness: 220, mass: 0.5}});
	const zero = spring({frame: f - 4, fps, config: {damping: 13, stiffness: 150}});
	const kicker = interpolate(f, [0, 8], [0, 1], clamp);
	return (
		<>
			{/* the claim, slammed in */}
			<div
				style={{
					position: 'absolute', left: 60, top: 300, width: 960,
					opacity: Math.min(1, slam * 1.6),
					transform: `scale(${0.92 + 0.08 * slam})`, transformOrigin: '0% 20%',
				}}
			>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 30, letterSpacing: '0.22em', color: ACCENT, opacity: kicker}}>
					ASKED ON THE RECORD
				</div>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 104, lineHeight: 0.94, letterSpacing: '-3px', textTransform: 'uppercase', color: INK, marginTop: 14}}>
					BANK OF<br />ENGLAND
				</div>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 104, lineHeight: 0.94, letterSpacing: '-3px', textTransform: 'uppercase', color: ACCENT}}>
					WOULDN&rsquo;T<br />SAY NO
				</div>
			</div>

			{/* the stamp lands over the claim */}
			<div
				style={{
					position: 'absolute', left: 540, top: 700,
					border: '8px solid ' + RED, color: RED, borderRadius: 10,
					fontFamily: HEAD, fontWeight: 900, fontSize: 46, letterSpacing: '0.06em',
					padding: '4px 20px', whiteSpace: 'nowrap',
					opacity: Math.min(1, stamp * 1.6),
					transform: `rotate(-9deg) scale(${1.5 - 0.5 * stamp})`,
					transformOrigin: '50% 50%',
					background: 'rgba(11,11,15,0.55)',
				}}
			>
				UNCONFIRMED
			</div>

			{/* the zero that is the whole story */}
			<div style={{position: 'absolute', left: 60, top: 940, opacity: Math.min(1, zero * 1.5), transform: `translateY(${(1 - zero) * 30}px)`}}>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 240, lineHeight: 0.82, color: GREEN, letterSpacing: '-10px', fontVariantNumeric: 'tabular-nums'}}>0</div>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 30, letterSpacing: '0.2em', color: INK, marginTop: 6}}>CONFIRMED BREAKS</div>
			</div>
		</>
	);
};

const Chart: React.FC<{at: number}> = ({at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const draw = interpolate(f, [4, 40], [0, 1], clamp);
	const L = 60, R = 1020, T = 556, B = 1284;
	const pts = [0, 1, 3, 4];
	const xOf = (i: number) => L + ((R - L) * i) / (pts.length - 1);
	const yOf = (v: number) => B - ((B - T) * v) / 4;
	const path = pts.map((v, i) => `${i ? 'L' : 'M'} ${xOf(i)} ${yOf(v)}`).join(' ');
	return (
		<>
			<svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
				{[0, 1, 2, 3, 4].map((g) => <line key={g} x1={L} y1={yOf(g)} x2={R} y2={yOf(g)} stroke="#FFF" strokeOpacity={0.1} strokeWidth={1.5} />)}
				<line x1={L} y1={yOf(0)} x2={R} y2={yOf(0)} stroke={GREEN} strokeWidth={3} strokeDasharray="10 10" />
				<path d={path} fill="none" stroke={ACCENT} strokeWidth={9} strokeLinecap="round" strokeDasharray={1400} strokeDashoffset={1400 * (1 - draw)} />
				{pts.map((v, i) => (
					<g key={i} opacity={draw >= i / 3 - 0.05 ? 1 : 0}>
						<circle cx={xOf(i)} cy={yOf(v)} r={13} fill={BG} stroke={ACCENT} strokeWidth={5} />
					</g>
				))}
			</svg>
			<div style={{position: 'absolute', right: 70, top: 900, textAlign: 'right'}}>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.18em', color: MUTED}}>PUBLIC CLAIMS</div>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 150, color: ACCENT, fontVariantNumeric: 'tabular-nums', lineHeight: 1}}>{Math.round(4 * draw)}</div>
			</div>
		</>
	);
};

const EVENTS = [
	{date: 'NOV 22', who: 'AARONSON', what: 'CIRCULATING', color: ACCENT},
	{date: 'NOV 25', who: 'NATURE', what: 'REPORTS A RUMOR', color: ACCENT},
	{date: 'NOV 26', who: 'BANK OF ENGLAND', what: 'NO DENIAL', color: RED},
	{date: 'NOV 29', who: 'MUSK + 21', what: 'CIRG LAUNCHES', color: GREEN},
];

/** a full four-column timeline: stems, markers, dated cards, and a claims curve above. */
/** A card shot is a plate, not a lone box: giant date, a document graphic, the card, and a week strip. */
const CardPlate: React.FC<{cards: {title: string; body: string; accent?: string}[]; at: number; withPortrait?: boolean; actAccent?: string}> = ({cards, at, withPortrait = false, actAccent = ACCENT}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const c = cards[0] ?? {title: 'NOW', body: ''};
	const parts = c.title.trim().split(' ');
	const day = parts.length > 1 ? parts[parts.length - 1] : c.title;
	const mono = parts.length > 1 ? parts[0] : '';
	const accent = c.accent ?? actAccent;
	const p1 = spring({frame: f, fps, config: {damping: 14, stiffness: 140}});
	// the date must fit its 440 px column, whatever the label says
	const dateSize = Math.min(230, Math.floor(360 / (0.62 * Math.max(day.length, 1))));
	const p2 = spring({frame: f - 6, fps, config: {damping: 14, stiffness: 150}});
	const p3 = spring({frame: f - 12, fps, config: {damping: 15, stiffness: 150}});
	const docAt = spring({frame: f - 4, fps, config: {damping: 16, stiffness: 120}});

	return (
		<>
			{/* giant date */}
			<div style={{position: 'absolute', left: 40, top: 560, opacity: Math.min(1, p1 * 3), transform: `translateY(${(1 - p1) * 30}px)`}}>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 34, letterSpacing: '0.24em', color: MUTED}}>{mono || 'DATE'}</div>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: dateSize, lineHeight: 0.82, color: accent, letterSpacing: '-6px', fontVariantNumeric: 'tabular-nums'}}>{day}</div>
			</div>

			{/* document graphic: three rules that build like a headline block */}
			<div style={{position: 'absolute', left: 60, top: 940, width: 420, opacity: withPortrait ? 0 : Math.min(1, docAt * 2)}}>
				{[1, 0.86, 0.62].map((w, i) => (
					<div key={i} style={{height: 16, borderRadius: 4, marginBottom: 14, width: `${w * 100}%`, background: i === 0 ? accent : 'rgba(255,255,255,0.30)', transform: `scaleX(${docAt})`, transformOrigin: 'left center'}} />
				))}
			</div>

			{/* the card itself */}
			<div style={{position: 'absolute', left: withPortrait ? 60 : 520, top: withPortrait ? 1150 : 600, width: withPortrait ? 380 : 470, padding: '22px 24px', borderRadius: 28, background: CARD, border: `2px solid ${accent}`, boxShadow: '0 20px 46px rgba(0,0,0,0.6)', opacity: Math.min(1, p2 * 3), transform: `translateY(${(1 - p2) * 40}px)`}}>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.16em', color: accent, textTransform: 'uppercase'}}>{c.title}</div>
				<div style={{fontFamily: HEAD, fontWeight: 800, fontSize: withPortrait ? 38 : 54, lineHeight: 1.06, color: INK, marginTop: 10}}>{c.body}</div>
			</div>

			{/* week strip: where this beat sits in the run */}
			<div style={{position: 'absolute', left: 60, top: 1256, display: withPortrait ? 'none' : 'flex', alignItems: 'center', gap: 12, opacity: Math.min(1, p3 * 3)}}>
				{[0, 1, 2, 3, 4].map((i) => {
					const active = i === 2;
					return <div key={i} style={{width: active ? 64 : 26, height: 10, borderRadius: 5, background: active ? accent : 'rgba(255,255,255,0.28)'}} />;
				})}
				<div style={{fontFamily: UI, fontWeight: 700, fontSize: 20, letterSpacing: '0.18em', color: MUTED, marginLeft: 8}}>THE WEEK</div>
			</div>
		</>
	);
};

const Rail: React.FC<{at: number}> = ({at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const colW = 250, firstX = 150;
	const top = 600, axis = 980, bottom = 1260;
	return (
		<>
			{EVENTS.map((e, i) => {
				const p2 = spring({frame: f - i * 8, fps, config: {damping: 15, stiffness: 130}});
				const x = firstX + i * colW;
				return (
					<div key={i} style={{position: 'absolute', left: x, top, width: 4, height: (bottom - top) * p2, background: i === 2 ? RED : 'rgba(255,255,255,0.28)'}} />
				);
			})}
			{EVENTS.map((e, i) => {
				const p2 = spring({frame: f - i * 8 - 6, fps, config: {damping: 13, stiffness: 160}});
				const x = firstX + i * colW;
				return (
					<React.Fragment key={`m${i}`}>
						<div style={{position: 'absolute', left: x - 13, top: axis - 13, width: 30, height: 30, borderRadius: 15, background: '#0B0B0F', border: `6px solid ${e.color}`, transform: `scale(${p2})`}} />
						<div style={{position: 'absolute', left: x - 90, top: axis - 70, width: 210, opacity: Math.min(1, p2 * 2)}}>
							<div style={{fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.14em', color: MUTED}}>{e.date}</div>
						</div>
						<div style={{position: 'absolute', left: x - 90, top: axis + 40, width: 200, opacity: Math.min(1, p2 * 2), transform: `translateY(${(1 - p2) * 20}px)`}}>
							<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 34, lineHeight: 1.05, color: e.color, textTransform: 'uppercase'}}>{e.who}</div>
							<div style={{fontFamily: UI, fontWeight: 700, fontSize: 22, lineHeight: 1.2, color: INK, marginTop: 6}}>{e.what}</div>
						</div>
					</React.Fragment>
				);
			})}
		</>
	);
};

const Grid: React.FC<{at: number}> = ({at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const fill = interpolate(frame - at * fps, [3, 36], [0, 1], clamp);
	const cols = 26, rows = 16, cell = 34, gap = 3, total = cols * rows;
	return (
		<>
			<div style={{position: 'absolute', left: 70, top: 600, width: cols * (cell + gap) - gap, display: 'flex', flexWrap: 'wrap', gap}}>
				{Array.from({length: total}).map((_, i) => (
					<div key={i} style={{width: cell, height: cell, borderRadius: 3, background: i / total < fill ? ACCENT : 'rgba(255,255,255,0.10)'}} />
				))}
			</div>
			<div style={{position: 'absolute', left: 70, top: 1206, display: 'flex', alignItems: 'baseline', gap: 16}}>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 64, color: ACCENT, fontVariantNumeric: 'tabular-nums'}}>2,048</div>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.2em', color: MUTED}}>BITS · 1 CELL = 1 BIT</div>
			</div>
		</>
	);
};

const Bars: React.FC<{at: number}> = ({at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const rows = [{label: 'LABS CONFIRMING', value: 0, display: '0', color: GREEN}, {label: 'SCHEMES WITHDRAWN', value: 1, display: '1', color: RED}];
	return (
		<>
			{rows.map((r, i) => {
				const p = spring({frame: frame - at * fps - i * 10, fps, config: {damping: 16, stiffness: 110}});
				return (
					<div key={i} style={{position: 'absolute', left: 60, top: 660 + i * 300, width: 960}}>
						<div style={{fontFamily: UI, fontWeight: 800, fontSize: 28, letterSpacing: '0.14em', color: MUTED}}>{r.label}</div>
						<div style={{display: 'flex', alignItems: 'center', gap: 22, marginTop: 12}}>
							<div style={{width: Math.max(8, 900 * (r.value / 1) * p), height: 92, borderRadius: 10, background: r.color}} />
							<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 116, color: r.color, fontVariantNumeric: 'tabular-nums', lineHeight: 1}}>{r.display}</div>
						</div>
					</div>
				);
			})}
		</>
	);
};

const Big: React.FC<{value: string; label: string; color?: string; at: number}> = ({value, label, color = ACCENT, at}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const f = frame - at * fps;
	const p = spring({frame: f, fps, config: {damping: 15, stiffness: 120}});
	const size = value.length > 3 ? 240 : 360;
	const spin = (f / fps) * 6;
	// a ring motif so the number sits inside a graphic, not in a void
	const rings = [0, 1, 2, 3];
	return (
		<>
			{rings.map((i) => {
				const d = 420 + i * 190;
				return (
					<div
						key={i}
						style={{
							position: 'absolute', left: 60 + (d - 420) / 2 - i * 0, top: 540 + (770 - d) / 2,
							width: d, height: d, borderRadius: '50%',
							border: `${i === 0 ? 3 : 2}px ${i % 2 ? 'dashed' : 'solid'} ${i === 0 ? color : 'rgba(255,255,255,0.16)'}`,
							opacity: i === 0 ? 0.55 : 0.38,
							transform: `rotate(${spin * (i % 2 ? -1 : 1)}deg)`,
						}}
					/>
				);
			})}
			{/* baseline ticks */}
			<div style={{position: 'absolute', left: 60, top: 1244, display: 'flex', gap: 10}}>
				{Array.from({length: 22}).map((_, i) => (
					<div key={i} style={{width: 6, height: i % 5 === 0 ? 26 : 12, background: i % 5 === 0 ? ACCENT : 'rgba(255,255,255,0.28)', borderRadius: 2}} />
				))}
			</div>
			<div style={{position: 'absolute', left: 110, top: 660, opacity: Math.min(1, p * 1.5), transform: `scale(${0.9 + 0.1 * p})`, transformOrigin: 'left center'}}>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: size, lineHeight: 0.9, color, letterSpacing: '-8px', fontVariantNumeric: 'tabular-nums'}}>{value}</div>
				<div style={{fontFamily: UI, fontWeight: 800, fontSize: 30, letterSpacing: '0.2em', color: MUTED, marginTop: 18}}>{label}</div>
			</div>
		</>
	);
};

const Close: React.FC<{at: number; cta?: boolean}> = ({at, cta}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const p = spring({frame: frame - at * fps, fps, config: {damping: 15, stiffness: 120}});
	const p2 = spring({frame: frame - at * fps - 14, fps, config: {damping: 14, stiffness: 150}});
	return (
		<>
			<div style={{position: 'absolute', left: 90, top: 700, opacity: Math.min(1, p * 1.5), transform: `translateY(${(1 - p) * 30}px)`}}>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 96, lineHeight: 1, color: ACCENT, textTransform: 'uppercase'}}>ALMOST</div>
				<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 96, lineHeight: 1, color: INK, textTransform: 'uppercase'}}>CERTAINLY.</div>
			</div>
			{cta ? (
				<div style={{position: 'absolute', left: 90, top: 1060, opacity: Math.min(1, p2 * 1.5), transform: `translateY(${(1 - p2) * 20}px)`}}>
					<div style={{display: 'inline-block', padding: '16px 26px', borderRadius: 8, background: ACCENT, color: '#000', fontFamily: UI, fontWeight: 800, fontSize: 30, letterSpacing: '0.06em'}}>FOLLOW + SUBSCRIBE · THE ROLLUP</div>
				</div>
			) : null}
		</>
	);
};

const Captions: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const sec = frame / fps;
	const g = CAPTIONS.find((c) => sec >= c.start - 0.02 && sec < c.end);
	if (!g) return null;
	return (
		<div style={{position: 'absolute', left: 60, top: 1330, width: 960, display: 'flex', flexWrap: 'wrap', gap: '0 14px', justifyContent: 'center'}}>
			{g.words.map((w, i) => {
				const on = sec >= w.a && sec < w.b + 0.10;
				return (
					<span key={i} style={{fontFamily: HEAD, fontWeight: 800, fontSize: 72, lineHeight: 1.16, textTransform: 'uppercase', color: on ? '#000' : INK, background: on ? ACCENT : 'transparent', padding: on ? '2px 12px 4px' : '2px 0 4px', borderRadius: on ? 8 : 0, WebkitTextStroke: on ? '0' : '6px #000', paintOrder: 'stroke fill', textShadow: on ? 'none' : '0 6px 18px rgba(0,0,0,0.65)', display: 'inline-block', whiteSpace: 'nowrap'}}>
						{w.w}
					</span>
				);
			})}
		</div>
	);
};

export const AiCryptoPrompt: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const sec = frame / fps;
	const shot = shotAt(sec);
	const scene = SCENES.find((s) => sec >= s.start && sec < s.end) ?? SCENES[SCENES.length - 1];

	return (
		<AbsoluteFill style={{background: BG}}>
			<PhotoBg file={PHOTO[scene.id] ?? 'bg/code-monitor.jpg'} start={scene.start} end={scene.end} />
			<Plate />
			{/* visual panel: bounds the module so it never floats in the void */}
			<div style={{position: 'absolute', left: 40, top: 540, width: 1000, height: 770, borderRadius: 24, background: 'rgba(8,8,12,0.42)', border: '2px solid rgba(255,255,255,0.07)'}} />
			<Logo />
			<Chrome sec={sec} />
			{/* ghost chapter numeral — fills the mid-frame without adding a claim */}
			<div
				style={{
					position: 'absolute', left: -30, top: 760,
					fontFamily: HEAD, fontWeight: 900, fontSize: 620, lineHeight: 0.8,
					color: 'rgba(255,255,255,0.10)', letterSpacing: '-24px',
					fontVariantNumeric: 'tabular-nums', pointerEvents: 'none',
				}}
			>
				{String(Math.max(0, SCENES.findIndex((s) => sec >= s.start && sec < s.end)) + 1).padStart(2, '0')}
			</div>

			{shot.visual === 'open' ? null : <Headline lines={shot.head} start={shot.from} accent={accentOf(sec)} />}
			{shot.visual === 'open' ? <HookOpen at={shot.from} /> : null}
			{shot.visual === 'chart' ? <Chart at={shot.from} /> : null}
			{shot.visual === 'rail' ? <Rail at={shot.from} /> : null}
			{shot.visual === 'grid' ? <Grid at={shot.from} /> : null}
			{shot.visual === 'bars' ? <Bars at={shot.from} /> : null}
			{shot.visual === 'close' ? <Close at={shot.from} cta={shot.cta} /> : null}
			{shot.visual === 'big' && shot.big ? <Big value={shot.big.value} label={shot.big.label} color={shot.big.color} at={shot.from} /> : null}
			{shot.visual === 'cards' ? <CardPlate cards={shot.cards ?? []} at={shot.from} withPortrait={Boolean(shot.portrait)} actAccent={accentOf(sec)} /> : null}
			{shot.portrait && PORTRAIT[scene.id] ? <PortraitCut file={PORTRAIT[scene.id]} at={shot.from} /> : null}
			{/* lower third: chapter band, fills the band under the captions */}
			<div style={{position: 'absolute', left: 0, right: 0, top: 1560, height: 96, background: 'rgba(11,11,15,0.72)', borderTop: `4px solid ${accentOf(sec)}`}}>
				<div style={{position: 'absolute', left: 60, top: 26, display: 'flex', alignItems: 'center', gap: 18}}>
					<div style={{width: 14, height: 44, background: accentOf(sec)}} />
					<div style={{fontFamily: HEAD, fontWeight: 900, fontSize: 40, letterSpacing: '-0.5px', color: INK, textTransform: 'uppercase'}}>
						{CHAPTER[Math.max(0, SCENES.findIndex((s) => sec >= s.start && sec < s.end))]}
					</div>
				</div>
				<div style={{position: 'absolute', right: 60, top: 34, fontFamily: UI, fontWeight: 800, fontSize: 24, letterSpacing: '0.22em', color: MUTED}}>
					THE ROLLUP
				</div>
			</div>
			<Captions />
		</AbsoluteFill>
	);
};

export {TOTAL};

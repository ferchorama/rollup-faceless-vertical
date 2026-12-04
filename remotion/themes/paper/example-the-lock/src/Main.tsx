import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile} from 'remotion';
import {ActCamps, ActClock, ActLock, ActTheory, ActWarning} from './acts/Acts';
import {Byline} from './components/Byline';
import {Captions} from './components/Captions';
import {EndCard, Masthead} from './components/Chrome';
import {PlainSheet} from './components/Sheet';
import {ACT, ACT_IDS, S, VO_FILE, W, fr} from './data/timing';
import {P} from './lib/theme';

const ACTS = {warning: <ActWarning />, lock: <ActLock />, theory: <ActTheory />, camps: <ActCamps />, clock: <ActClock />};

/** Whooshes only (the 2026-11-27 sound): `clean` on every page or movement cut, `jump` on the three
 *  single entries that must be noticed. Started 4 / 2 frames early so the sweep peaks on the cut. */
const SFX: {file: string; at: number; volume: number}[] = [
	...[S.s03.start, S.s05.start, S.s07.start, S.s09.start, S.s12.start, S.s14.start, S.s19.start, S.s21.start, S.s22.start].map((t) => ({file: 'sfx/whoosh-clean.wav', at: fr(t) - 4, volume: 0.5})),
	{file: 'sfx/whoosh-clean.wav', at: ACT.end.from - 4, volume: 0.45},
	...[W.slid, W.theory2, W.y2030, W.key + 4 / 30, W.hit].map((t) => ({file: 'sfx/whoosh-jump.wav', at: fr(t) - 2, volume: 0.45})),
];

export const Main: React.FC = () => (
	<AbsoluteFill style={{backgroundColor: P.paper}}>
		{ACT_IDS.map((id) => (
			<Sequence key={id} from={ACT[id].from} durationInFrames={ACT[id].duration} name={`${ACT[id].numeral} · ${ACT[id].title}`}>
				{ACTS[id as keyof typeof ACTS]}
			</Sequence>
		))}
		<Sequence from={ACT.end.from} durationInFrames={ACT.end.duration} name="END">
			<PlainSheet />
			<EndCard
				from={0}
				recap={[
					{label: 'THE SIGNATORIES', value: '8', sub: 'TECH GIANTS, DEC 2'},
					{label: 'BITCOIN, DEC 3', value: '−11%', sub: 'PER CNBC'},
					{label: 'THE DEADLINE', value: '2030', sub: 'MOST SENSITIVE SYSTEMS'},
				]}
			/>
		</Sequence>
		<Masthead />
		<Byline />
		<Captions />
		<Audio src={staticFile(VO_FILE)} />
		{SFX.map((s) => (
			<Sequence key={`${s.file}-${s.at}`} from={Math.max(0, s.at)} durationInFrames={40}>
				<Audio src={staticFile(s.file)} volume={s.volume} />
			</Sequence>
		))}
	</AbsoluteFill>
);

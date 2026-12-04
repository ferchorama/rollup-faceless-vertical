/** The voice is the clock: per-take word timings (from the dark Lock build, same takes), grouped into five printed acts. */
import * as A from './timing.andy';
import * as R from './timing.robbie';
import {WHO} from './variant';

const X = WHO === 'robbie' ? R : A;
export const VO_FILE = WHO === 'robbie' ? 'audio/vo-robbie.wav' : 'audio/vo.wav';
export const VO_END = X.VO_END;
export const W: Record<keyof typeof A.W, number> = X.W;
export const CAPS = X.CAPS;
export const S = X.S;
export const FPS = 30;
export const fr = (t: number): number => Math.round(t * FPS);
export const AS_OF = 'THU, DECEMBER 3, 2026';

export type ActId = 'warning' | 'lock' | 'theory' | 'camps' | 'clock' | 'end';
const bounds: [ActId, string, string, number, number][] = [
	['warning', 'I', 'THE WARNING', 0, S.s03.start],
	['lock', 'II', 'THE LOCK', S.s03.start, S.s07.start],
	['theory', 'III', 'THE THEORY', S.s07.start, S.s14.start],
	['camps', 'IV', 'THE CAMPS', S.s14.start, S.s19.start],
	['clock', 'V', 'THE CLOCK', S.s19.start, VO_END + 0.35],
];
export type Act = {id: ActId; numeral: string; title: string; t0: number; from: number; duration: number};
export const ACT = {} as Record<ActId, Act>;
for (const [id, numeral, title, a, b] of bounds) ACT[id] = {id, numeral, title, t0: a, from: fr(a), duration: fr(b) - fr(a)};
export const END_FRAMES = 75;
ACT.end = {id: 'end', numeral: '', title: 'END', t0: (ACT.clock.from + ACT.clock.duration) / FPS, from: ACT.clock.from + ACT.clock.duration, duration: END_FRAMES};
export const ACT_IDS: ActId[] = ['warning', 'lock', 'theory', 'camps', 'clock'];
export const TOTAL_FRAMES = ACT.end.from + END_FRAMES;
/** a spoken time -> a frame local to the act that contains it */
export const at = (act: ActId, t: number): number => fr(t) - ACT[act].from;

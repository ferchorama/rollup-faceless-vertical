/* White v3: the paper look (2026-11-27 parameters, orange #F7931A, host byline) with diagrams,
 * Lucide icons and continuous motion on every page. v1/v2 sources: out/src-white-v1, out/src-white-v2. */
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {
	Archive, Atom, BrainCircuit, CircleHelp, Cpu, EyeOff, FileCheck2, FileLock2, Flag, Hash, Hourglass, KeyRound, Landmark, Laugh,
	LockKeyhole, LockKeyholeOpen, Megaphone, MessageCircle, Pickaxe, Scale as ScaleIcon, ShieldAlert, ShieldCheck, Signature, Siren, TrendingDown, Zap,
} from 'lucide-react';
import {ActHead, BottomDateline} from '../components/Chrome';
import {Bar, Num, PullQuote, Rule, Scale, Stamp, VRule} from '../components/Bits';
import {Sheet} from '../components/Sheet';
import {Body, Head, In, Mark, Mv, Pfp, Small, StopPress, ink} from '../components/Page';
import {DrawPath, Ico, Ring, Travel, along} from '../components/Motion';
import {ACT, S, W, at} from '../data/timing';
import {count, easeOut, lin, pop} from '../lib/anim';
import {P} from '../lib/theme';
import D from '../data/data.json';

const O = P.accentInk;
const Foot: React.FC<{id: keyof typeof ACT}> = ({id}) => <BottomDateline from={6} extra={`ACT ${ACT[id].numeral} · ${ACT[id].title}`} />;
const Lbl: React.FC<{x?: number; y: number; children: React.ReactNode; right?: boolean}> = ({x = 60, y, children, right}) => (
	<Small y={y} style={{color: O, position: 'absolute', ...(right ? {right: 60, textAlign: 'right'} : {left: x})}}>{children}</Small>
);

/* ================================================================ I · THE WARNING */
const SIGN: [string, string][] = [
	['AMAZON', 'logos/amazon-sq.png'], ['ANTHROPIC', 'logos/anthropic-ink.svg'], ['APPLE', 'logos/apple-ink.svg'], ['CLOUDFLARE', 'logos/cloudflare-sq.svg'],
	['GOOGLE', 'logos/google-sq.png'], ['MICROSOFT', 'logos/microsoft-sq-clear.png'], ['OPENAI', 'logos/openai-sq.png'], ['ORACLE', 'logos/oracle-sq.png'],
];

export const ActWarning: React.FC = () => {
	const f = useCurrentFrame();
	const A = 'warning' as const;
	const slid = at(A, W.slid);
	const pct = Math.round(count(f, slid, slid + 18, 0, 11, 11));
	const warned = at(A, W.warned);
	return (
		<>
			<Sheet photo="bg/datacenter-racks.jpg" dur={ACT.warning.duration} plateCaption="SERVER RACKS IN A DATA CENTRE" />
			<ActHead numeral="I" act="THE WARNING" dateline="JOINT STATEMENT · DEC 2, 2026" lines={[{text: 'EIGHT TECH GIANTS,'}, {text: 'ONE WARNING', color: O}]} />
			<VRule x={552} y0={560} y1={1240} from={8} />
			<Lbl y={572}>THE SIGNATORIES</Lbl>
			{SIGN.map(([name, src], i) => {
				const t = 4 + i * 4;
				const k = easeOut(f, t, t + 12);
				return (
					<div key={name} style={{position: 'absolute', left: 60, top: 612 + i * 70, width: 456, height: 70, display: 'flex', alignItems: 'center', gap: 22,
						opacity: ink(f, t), transform: `translateX(${(1 - k) * -40}px)`, borderBottom: '1px solid rgba(20,16,14,0.18)'}}>
						<div style={{transform: `scale(${0.6 + 0.4 * Math.min(1, pop(f, t))})`}}><Mark src={src} size={46} /></div>
						<Head size={44}>{name}</Head>
						<Small size={20} alpha={0.45} style={{marginLeft: 'auto', color: O}}>{String(i + 1).padStart(2, '0')}</Small>
					</div>
				);
			})}
			{/* the ask: a megaphone that keeps calling */}
			<Ico I={Megaphone} at={warned} x={60} y={1196} size={40} color={O} wobble={6} />
			<In at={warned} x={112} y={1206}><Small style={{color: O}}>UPGRADE YOUR ENCRYPTION</Small></In>
			{/* bitcoin: the slide is drawn, then counted */}
			<Lbl x={592} y={572}>BITCOIN · DEC 3, 2026</Lbl>
			<Ico I={TrendingDown} at={slid - 2} x={592} y={612} size={86} color={P.red} sw={2.4} bob={4} />
			{f >= slid ? <Num x={700} y={622} size={150} color={P.red}>−{pct}%</Num> : null}
			<DrawPath at={slid + 4} dur={22} x={596} y={790} w={420} h={150} color={P.red} sw={5} arrow
				d="M0,20 L80,14 L130,30 L180,22 L230,60 L270,52 L320,104 L360,96 L405,138" />
			<div style={{position: 'absolute', left: 592, top: 962, width: 428}}>
				{[['CNBC', D.price.headline], ['5:35 AM ET', '~$53.0K']].map(([k, v], i) => (
					<div key={k} style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', borderTop: `2px solid ${P.accent}`, padding: '12px 0',
						opacity: lin(f, slid + 14 + i * 6, slid + 22 + i * 6), transform: `translateX(${(1 - easeOut(f, slid + 14 + i * 6, slid + 26 + i * 6)) * 30}px)`}}>
						<Small size={22} alpha={0.55}>{k}</Small>
						<Head size={34}>{v}</Head>
					</div>
				))}
			</div>
			<Stamp text="IS IT BROKEN?" from={at(A, W.broken1) - 6} x={600} y={1118} color={O} size={38} width={410} />
			<Ico I={CircleHelp} at={at(A, W.broken1)} x={958} y={1060} size={52} color={O} wobble={10} bob={3} />
			<Foot id={A} />
		</>
	);
};

/* ================================================================ II · THE LOCK */
const NODES = [
	{x: 200, n: '1', label: 'KEY', desc: 'WHAT YOU HOLD'},
	{x: 540, n: '2', label: 'SIGNATURE', desc: 'PROVES YOU HOLD IT'},
	{x: 880, n: '3', label: 'LOCK OPENS', desc: 'SECP256K1 MATH'},
];
export const ActLock: React.FC = () => {
	const f = useCurrentFrame();
	const A = 'lock' as const;
	const m2 = at(A, S.s05.start);
	const tLock = at(A, W.lock1), tSig = at(A, W.signature), tKey = at(A, W.key);
	// the key node lands just before its word; the spark leaves on "signature" and reaches the lock just after "key"
	const appear = [Math.min(tKey, tSig + 8), tSig, tLock];
	const run0 = tSig + 12, run1 = Math.max(run0 + 14, tKey + 4);
	const opened = f >= run1;
	const CY = 790, R = 98;
	const nob = at(A, W.nobody);
	return (
		<>
			<Sheet photo="bg/datacenter-racks.jpg" dur={ACT.lock.duration} plate={false} />
			<Mv a={0} b={m2}>
				<ActHead numeral="II" act="THE LOCK" dateline="IN PLAIN ENGLISH" lines={[{text: 'A MATH LOCK,'}, {text: 'AND A SIGNATURE', color: O}]} />
				<Lbl y={572}>HOW BITCOIN IS SECURED</Lbl>
				{NODES.map((nd, i) => {
					const a = appear[i];
					const I = i === 0 ? KeyRound : i === 1 ? Signature : opened ? LockKeyholeOpen : LockKeyhole;
					const lit = i === 2 ? opened : f >= a;
					return (
						<React.Fragment key={nd.n}>
							<div style={{position: 'absolute', left: nd.x - 40, top: 612, width: 80, textAlign: 'center', opacity: ink(f, a)}}>
								<Num x={0} y={0} size={84} color={P.accent} style={{position: 'relative'}}>{nd.n}</Num>
							</div>
							<div style={{position: 'absolute', left: nd.x - R, top: CY - R, width: 2 * R, height: 2 * R, borderRadius: R, boxSizing: 'border-box', border: '2px solid rgba(20,16,14,0.14)', opacity: lin(f, 0, 10)}} />
							<Ring at={a} cx={nd.x} cy={CY} r={R} color={lit ? P.accent : P.ink} sw={4} />
							<Ico I={I} at={a + 2} x={nd.x - 46} y={CY - 46} size={92} color={lit && i === 2 ? P.accent : P.ink} sw={2}
								wobble={i === 0 ? 4 : 0} bob={i === 2 && opened ? 0 : 2} phase={i * 11} />
							<div style={{position: 'absolute', left: nd.x - 160, top: CY + R + 22, width: 320, textAlign: 'center', opacity: ink(f, a)}}>
								<Head size={44} color={i === 2 && opened ? O : P.ink}>{nd.label}</Head>
								<Small size={21} alpha={0.6} style={{marginTop: 10}}>{nd.desc}</Small>
							</div>
						</React.Fragment>
					);
				})}
				{/* arrows draw, then a spark carries the key through the signature to the lock */}
				<DrawPath at={tSig + 4} dur={8} x={200 + R + 8} y={CY - 10} w={540 - 200 - 2 * R - 16} h={20} d={`M0,10 L${540 - 200 - 2 * R - 16},10`} color={P.ink} sw={3} arrow />
				<DrawPath at={tSig + 8} dur={8} x={540 + R + 8} y={CY - 10} w={880 - 540 - 2 * R - 16} h={20} d={`M0,10 L${880 - 540 - 2 * R - 16},10`} color={P.ink} sw={3} arrow />
				<Travel a={run0} b={run1} pts={[[200, CY], [540, CY], [880, CY]]} size={30} hold={false}>
					<div style={{width: 30, height: 30, borderRadius: 15, background: P.accent, boxShadow: '0 0 0 6px rgba(247,147,26,0.25)'}} />
				</Travel>
				{opened ? <Stamp text="UNLOCKED" from={run1} x={740} y={1030} color={O} size={30} width={280} /> : null}
				<In at={tLock} y={1190}><Small alpha={0.5}>{D.lockBadge.label} · {D.lockBadge.pill} · {D.lockBadge.date}</Small></In>
			</Mv>
			<Mv a={m2}>
				<ActHead numeral="II" act="THE LOCK" dateline="NSA · CISA · ONCD · DEC 2" lines={[{text: 'SOMETHING FOUND.'}, {text: 'NOBODY SAYS WHAT.', color: O}]} from={m2} />
				{['NSA', 'CISA', 'ONCD'].map((k, i) => (
					<React.Fragment key={k}>
						<Ico I={Landmark} at={m2 + 4 + i * 5} x={60 + i * 170} y={566} size={40} color={P.ink} />
						<In at={m2 + 6 + i * 5} x={110 + i * 170} y={578}><Small size={24} alpha={0.85}>{k}</Small></In>
					</React.Fragment>
				))}
				<VRule x={552} y0={640} y1={960} from={m2 + 6} />
				<Ico I={ShieldAlert} at={at(A, W.affecting) - 6} x={60} y={640} size={72} color={O} wobble={4} />
				<In at={at(A, W.affecting) - 4} y={728} w={460}><Head size={66}>SOME CRYPTO&shy;GRAPHY AFFECTED</Head></In>
				<Ico I={ShieldCheck} at={at(A, W.but1) - 4} x={592} y={640} size={72} color={P.ink} bob={3} />
				<In at={at(A, W.but1) - 2} x={592} y={728} w={428}><Head size={66}>NO IMMEDIATE, WIDE&shy;SPREAD THREAT</Head></In>
				<Stamp text={D.agencies.tag} from={at(A, W.immediate1) + 14} x={360} y={920} color={O} size={34} width={360} />
				<Rule y={1010} from={nob} dur={12} weight={1} alpha={0.34} />
				<Ico I={EyeOff} at={nob} x={60} y={1026} size={34} color={O} />
				<In at={nob} x={106} y={1032}><Small style={{color: O}}>THE FIRMS DID NOT SAY</Small></In>
				{['WHO FOUND IT', 'WHAT IT BREAKS'].map((k, i) => {
					const a = nob + 6 + i * 8;
					const w = 500 - i * 90;
					const scan = f >= a + 14 ? 440 + ((f - a) * 9) % w : -100;
					return (
						<React.Fragment key={k}>
							<In at={a - 2} y={1086 + i * 66}><Head size={42}>{k}</Head></In>
							<Bar x={440} y={1088 + i * 66} w={w} h={40} from={a} color={P.ink} cap={false} />
							{scan > 0 ? <div style={{position: 'absolute', left: scan, top: 1088 + i * 66, width: 6, height: 40, background: P.accent}} /> : null}
							<Ico I={CircleHelp} at={a + 14} x={440 + w + 14} y={1084 + i * 66} size={44} color={O} wobble={9} phase={i * 13} />
						</React.Fragment>
					);
				})}
			</Mv>
			<Foot id={A} />
		</>
	);
};

/* ================================================================ III · THE THEORY */
export const ActTheory: React.FC = () => {
	const f = useCurrentFrame();
	const A = 'theory' as const;
	const m2 = at(A, S.s09.start);
	const m3 = at(A, S.s12.start);
	const tq = at(A, W.quantum1), ts = at(A, W.shortcut) - 6, tn = at(A, W.normal);
	const hit = at(A, W.hit);
	const zapK = easeOut(f, hit - 10, hit);
	const shake = f >= hit && f < hit + 12 ? Math.sin((f - hit) * 2.2) * (12 - (f - hit)) * 0.8 : 0;
	const mo = at(A, W.months);
	return (
		<>
			<Sheet photo="bg/ibm-q-one.jpg" dur={ACT.theory.duration} plateCaption="IBM QUANTUM SYSTEM ONE, CHICAGO O'HARE" />
			<Mv a={0} b={m2}>
				<ActHead numeral="III" act="THE THEORY" dateline="ON X · DEC 3, 2026" lines={[{text: '“NO IMMEDIATE'}, {text: 'THREAT”', color: O}]} />
				<StopPress at={3} y={566} handle={D.yihe.handle} name={D.yihe.name} role={D.yihe.title} date={D.yihe.date} views={D.yihe.views}>
					<Body size={40}>No immediate threat. Far from breaking signatures.</Body>
				</StopPress>
				<StopPress at={at(A, W.joked) - 8} y={826} handle={D.musk.handle} name={D.musk.name} date={D.musk.date} views={D.musk.views}>
					<Body size={40}>Ur BTC is safe (for now).</Body>
				</StopPress>
				<Ico I={Laugh} at={at(A, W.joked) + 6} x={904} y={906} size={56} color={O} wobble={12} />
				<StopPress at={at(A, W.cz) - 4} y={1034} handle={D.cz.handle} name={D.cz.name} date={D.cz.date} views={D.cz.views}>
					<Small size={25} alpha={0.75}>REPLIED WITH A LAUGH</Small>
				</StopPress>
				<Ico I={Laugh} at={at(A, W.laughed)} x={904} y={1120} size={56} color={O} wobble={14} bob={3} phase={5} />
			</Mv>
			<Mv a={m2} b={m3}>
				<ActHead numeral="III" act="THE THEORY" dateline="THE RECORD · BANKLESS · DEC 2" lines={[{text: 'THE SCARIEST THEORY'}, {text: 'ISN’T QUANTUM', color: O}]} from={m2} />
				<Lbl y={572}>THE THREAT</Lbl>
				<Lbl x={480} y={572}>RUNS ON</Lbl>
				<Lbl right y={572}>STATUS</Lbl>
				<Rule y={610} from={m2 + 4} weight={1} alpha={0.34} />
				{/* quantum: the atom turns but stays a ghost — it isn't built */}
				<Ico I={Atom} at={tq} x={60} y={630} size={64} color={P.ink} alpha={0.45} spin={2.4} />
				<div style={{position: 'absolute', left: 140, top: 636, opacity: ink(f, tq)}}><Head size={58}>QUANTUM</Head></div>
				<div style={{position: 'absolute', left: 480, top: 646, opacity: ink(f, at(A, W.giant))}}><Body size={32}>A giant machine</Body></div>
				<Stamp text={D.quantum.label} from={at(A, W.exist)} x={760} y={640} color={O} size={26} width={260} />
				<Rule y={720} from={m2 + 8} weight={1} alpha={0.18} />
				{/* the AI shortcut: a brain and an ordinary chip, both live */}
				<Ico I={BrainCircuit} at={ts} x={60} y={738} size={64} color={O} bob={3} />
				<div style={{position: 'absolute', left: 140, top: 744, opacity: ink(f, ts)}}><Head size={58}>AI SHORTCUT</Head></div>
				<Ico I={Cpu} at={tn} x={480} y={744} size={48} color={P.ink} wobble={3} />
				<div style={{position: 'absolute', left: 538, top: 754, opacity: ink(f, tn)}}><Body size={32}>A normal computer</Body></div>
				<Stamp text={D.theoryStamp} from={at(A, W.theory2)} x={760} y={748} color={P.red} size={26} width={260} />
				<Rule y={828} from={m2 + 12} weight={1} alpha={0.18} />
				{/* the long way round vs the shortcut */}
				<In at={ts} y={846}><Small size={20} alpha={0.55}>THE LONG WAY</Small></In>
				<In at={ts + 10} x={600} y={846} w={420} style={{textAlign: 'right'}}><Small size={20} style={{color: O}}>THE SHORTCUT</Small></In>
				<div style={{position: 'absolute', left: 60, top: 916, width: 18, height: 18, borderRadius: 9, background: P.ink, opacity: lin(f, ts, ts + 6)}} />
				<div style={{position: 'absolute', left: 1002, top: 916, width: 18, height: 18, borderRadius: 9, background: P.ink, opacity: lin(f, ts, ts + 6)}} />
				<DrawPath at={ts} dur={26} x={69} y={880} w={942} h={90} color="rgba(20,16,14,0.45)" sw={3} dashed
					d="M0,45 C60,0 120,0 160,45 S260,90 300,45 S400,0 440,45 S540,90 580,45 S680,0 720,45 S820,90 860,45 S920,20 942,45" />
				<DrawPath at={ts + 12} dur={10} x={69} y={924} w={942} h={2} color={P.accent} sw={6} d="M0,1 L942,1" />
				<Travel a={ts + 12} b={ts + 22} pts={[[69, 925], [1011, 925]]} size={44}><Zap size={44} color={P.accent} strokeWidth={2.4} /></Travel>
				{f >= at(A, W.drake) ? (
					<PullQuote text="AI is the number one risk." who={D.drake.name} role={`ETHEREUM FOUNDATION · ${D.drake.pill}, DEC 2`} y={1012} size={50} from={at(A, W.drake)} />
				) : null}
				{f >= mo ? (
					<div style={{position: 'absolute', left: 60, top: 1188, width: 36, height: 36, opacity: lin(f, mo, mo + 6),
						transform: `rotate(${Math.floor((f - mo) / 20) * 180 + easeOut((f - mo) % 20, 12, 20) * 180}deg)`}}>
						<Hourglass size={36} color={O} strokeWidth={2} />
					</div>
				) : null}
				<In at={mo} x={108} y={1196}><Small alpha={0.8} style={{color: O}}>COULD HAPPEN WITHIN MONTHS</Small></In>
				<In at={at(A, W.admits)} x={600} y={1196} w={420} style={{textAlign: 'right'}}><Small alpha={0.8} style={{color: P.red}}>HE ADMITS IT MIGHT NOT</Small></In>
			</Mv>
			<Mv a={m3}>
				<ActHead numeral="III" act="THE THEORY" dateline="CRYPTO.NEWS · DEC 3, 2026" lines={[{text: 'IT WOULD HIT THE LOCK,'}, {text: 'NOT THE MINING', color: O}]} from={m3} />
				<VRule x={552} y0={570} y1={1230} from={m3 + 4} />
				{/* the lock is struck */}
				<Lbl y={572}>THE LOCK</Lbl>
				<div style={{position: 'absolute', left: 170, top: 640, width: 200, height: 200, transform: `translateX(${shake}px)`}}>
					<Ico I={LockKeyhole} at={m3 + 2} x={0} y={0} size={200} color={P.ink} sw={1.6} />
					<DrawPath at={hit} dur={8} x={40} y={96} w={120} h={100} color={P.accent} sw={5} d="M62,0 L44,34 L74,52 L40,100" />
				</div>
				{f >= hit - 10 && f < hit + 2 ? (
					<div style={{position: 'absolute', left: 420 - 220 * zapK, top: 560 + 120 * zapK, transform: 'rotate(-20deg)'}}><Zap size={80} color={P.accent} strokeWidth={2.2} fill={P.accent} /></div>
				) : null}
				<Ico I={Zap} at={hit + 2} x={380} y={620} size={64} color={P.accent} wobble={8} />
				<div style={{position: 'absolute', left: 60, top: 880, opacity: ink(f, m3 + 4)}}>
					<Head size={86}>SIGNATURES</Head>
					<Small alpha={0.55} style={{marginTop: 12}}>SECP256K1</Small>
				</div>
				<Stamp text="WOULD BE HIT" from={hit + 4} x={80} y={1060} color={P.red} size={32} width={380} />
				{/* mining keeps swinging */}
				<Lbl x={592} y={572}>THE MINING</Lbl>
				<div style={{position: 'absolute', left: 700, top: 640, width: 200, height: 200, transformOrigin: '20% 80%',
					transform: `rotate(${f >= m3 ? Math.sin((f - m3) / 4) * 18 : 0}deg)`, opacity: lin(f, m3 + 2, m3 + 10)}}>
					<Pickaxe size={200} color={P.ink} strokeWidth={1.6} />
				</div>
				<Ico I={Hash} at={m3 + 8} x={930} y={640} size={60} color={O} spin={1.2} />
				<div style={{position: 'absolute', left: 592, top: 880, opacity: ink(f, at(A, W.different) - 6)}}>
					<Head size={86}>SHA-256</Head>
					<Small alpha={0.55} style={{marginTop: 12}}>MINING USES SHA-256</Small>
				</div>
				<Stamp text="DIFFERENT MATH" from={at(A, W.different)} x={612} y={1060} color={P.green} size={32} width={380} />
			</Mv>
			<Foot id={A} />
		</>
	);
};

/* ================================================================ IV · THE CAMPS */
type V = {name: string; title: string; handle: string; chip: string};
const VO = D.voices as unknown as Record<string, V>;
export const ActCamps: React.FC = () => {
	const f = useCurrentFrame();
	const A = 'camps' as const;
	const rows = [
		{v: VO.prince, at: at(A, S.s15.start), q: at(A, W.drill) - 18, camp: D.camps.left, c: P.red, alarm: true},
		{v: VO.back, at: at(A, S.s16.start), q: at(A, W.nsa), camp: D.camps.right, c: P.ink, alarm: false},
		{v: VO.kobeissi, at: at(A, S.s17.start), q: at(A, W.faster) - 8, camp: D.camps.right, c: P.ink, alarm: false},
		{v: VO.vitalik, at: at(A, S.s18.start), q: at(A, W.published) - 14, camp: D.camps.right, c: P.ink, alarm: false},
	];
	const sentence = (s: string) => s.charAt(0) + s.slice(1).toLowerCase().replace(/\bec\b/, 'EC') + '.';
	// the voices in this story so far: Justin Drake (act III) is already on the alarm side
	const alarmTicks = [4, ...rows.filter((r) => r.alarm).map((r) => r.q + 10)];
	const otherTicks = rows.filter((r) => !r.alarm).map((r) => r.q + 10);
	const tally = (ticks: number[], x: number, color: string) =>
		ticks.map((t, i) => {
			const k = pop(f, t);
			return k > 0 ? <div key={i} style={{position: 'absolute', left: x + i * 26, top: 1188, width: 12, height: 46, background: color, transformOrigin: '50% 100%', transform: `scaleY(${Math.min(1.1, k)})`}} /> : null;
		});
	return (
		<>
			<Sheet photo="bg/datacenter-racks.jpg" dur={ACT.camps.duration} plate={false} />
			<ActHead numeral="IV" act="THE CAMPS" dateline="ON X · DEC 2–3, 2026" lines={[{text: 'SO WHO’S'}, {text: 'RIGHT?', color: O}]} />
			<Lbl y={572}>WHO</Lbl>
			<Lbl x={460} y={572}>SAID</Lbl>
			<Lbl right y={572}>CAMP</Lbl>
			<Rule y={610} from={4} weight={1} alpha={0.34} />
			{rows.map((r, i) => {
				const y = 624 + i * 128;
				const k = easeOut(f, r.at, r.at + 14);
				return (
					<React.Fragment key={r.v.handle}>
						<div style={{position: 'absolute', left: 60, top: y, width: 390, display: 'flex', gap: 18, alignItems: 'center', opacity: ink(f, r.at), transform: `translateX(${(1 - k) * -30}px)`}}>
							<div style={{width: 84, height: 84, flex: 'none'}}>{f >= r.at ? <Pfp handle={r.v.handle} size={84} /> : null}</div>
							<div>
								<Head size={38}>{r.v.name}</Head>
								<Small size={19} alpha={0.55} style={{marginTop: 6, whiteSpace: 'normal', lineHeight: 1.25}}>{r.v.title}</Small>
							</div>
						</div>
						<Ring at={r.at} cx={102} cy={y + 42} r={50} color={r.alarm ? P.red : P.accent} sw={3} />
						<In at={r.q} x={460} y={y + 10} w={320}><Body size={34}>{sentence(r.v.chip)}</Body></In>
						<Ico I={r.alarm ? Siren : ScaleIcon} at={r.q + 6} x={790} y={y + 22} size={40} color={r.alarm ? P.red : O} wobble={r.alarm ? 10 : 4} phase={i * 9} />
						<Stamp text={r.camp} from={r.q + 10} x={838} y={y + 26} color={r.c} size={22} width={182} />
						{i < 3 ? <Rule y={y + 118} from={6 + i * 3} weight={1} alpha={0.18} /> : null}
					</React.Fragment>
				);
			})}
			{/* the tally: one bar per voice in this story, as each one is named */}
			<Rule y={1140} from={8} weight={1} alpha={0.34} />
			<Lbl y={1152}>VOICES IN THIS STORY</Lbl>
			<Ico I={Siren} at={4} x={60} y={1192} size={40} color={P.red} wobble={6} />
			{tally(alarmTicks, 112, P.red)}
			<Head size={40} color={P.red} style={{position: 'absolute', left: 190, top: 1194}}>{alarmTicks.filter((t) => f >= t).length} ALARM</Head>
			<Ico I={ScaleIcon} at={4} x={560} y={1192} size={40} color={O} wobble={4} />
			{tally(otherTicks, 612, P.accent)}
			<Head size={40} color={O} style={{position: 'absolute', left: 700, top: 1194}}>{otherTicks.filter((t) => f >= t).length} OTHER SIDE</Head>
			<Foot id={A} />
		</>
	);
};

/* ================================================================ V · THE CLOCK */
const MARK_ICONS = [Flag, KeyRound, Signature, ShieldCheck];
export const ActClock: React.FC = () => {
	const f = useCurrentFrame();
	const A = 'clock' as const;
	const m2 = at(A, S.s21.start);
	const m3 = at(A, S.s22.start);
	const store = at(A, W.store), today = at(A, W.today), unlock = at(A, W.unlock), later = at(A, W.later), y30 = at(A, W.y2030);
	const yr = Math.round(count(f, y30 - 4, y30 + 10, 2026, 2030, 4));
	const X0 = 90, XW = 900, px = (y: number) => X0 + ((y - 2026) / 9) * XW;
	const marks = D.timeline.markers as {year: string; label: string; big?: boolean}[];
	const dl = at(A, W.deadline);
	const race = at(A, W.race);
	const open = f >= later + 6;
	return (
		<>
			<Sheet photo="bg/nsa-hq.jpg" dur={ACT.clock.duration} plateCaption="NSA HEADQUARTERS, FORT MEADE" />
			<Mv a={0} b={m2}>
				<ActHead numeral="V" act="THE CLOCK" dateline="THE RECORD · DEC 2, 2026" lines={[{text: 'STORE IT TODAY,'}, {text: 'UNLOCK IT LATER', color: O}]} />
				<In at={at(A, S.s20.start)} y={572}><Small style={{color: O}}>{D.harvest.label}</Small></In>
				{/* today: scrambled files stream into the archive */}
				<In at={store - 4} y={620}><Head size={76}>TODAY</Head></In>
				{Array.from({length: 6}).map((_, i) => {
					const t0 = store + i * 7;
					if (f < t0 || f > t0 + 24) return null;
					const [x, y] = along([[60, 800], [250, 760], [370, 790]], easeOut(f, t0, t0 + 24));
					return <div key={i} style={{position: 'absolute', left: x, top: y - 26, opacity: lin(f, t0, t0 + 4) * (1 - lin(f, t0 + 20, t0 + 24))}}><FileLock2 size={52} color={P.ink} strokeWidth={2} /></div>;
				})}
				<Ico I={Archive} at={store} x={380} y={730} size={120} color={P.ink} sw={1.8} bob={2} />
				<In at={store + 6} x={350} y={870} w={180} style={{textAlign: 'center'}}><Small size={21}>STORED</Small></In>
				{/* the wait: an hourglass rides the clock line */}
				<DrawPath at={today + 4} dur={Math.max(8, later - today - 4)} x={520} y={790} w={340} h={2} d="M0,1 L340,1" color={P.accent} sw={5} />
				{f >= today + 4 ? (
					<Travel a={today + 4} b={Math.max(today + 12, later)} pts={[[520, 750], [860, 750]]} size={48}>
						<div style={{transform: `rotate(${(f - today) * 6}deg)`}}><Hourglass size={48} color={O} strokeWidth={2} /></div>
					</Travel>
				) : null}
				{/* later: the lock opens */}
				<In at={later - 2} x={700} y={620} w={320} style={{textAlign: 'right'}}><Head size={76} color={O}>LATER</Head></In>
				<Ico I={open ? LockKeyholeOpen : LockKeyhole} at={unlock} x={880} y={730} size={120} color={open ? P.accent : P.ink} sw={1.8} wobble={open ? 5 : 0} />
				<In at={later + 6} x={830} y={870} w={190} style={{textAlign: 'center'}}><Small size={21} style={{color: O}}>UNLOCKED</Small></In>
				{[0, 1, 2].map((i) => {
					const t0 = later + 8 + i * 6;
					if (f < t0) return null;
					const k = easeOut(f, t0, t0 + 16);
					return <div key={i} style={{position: 'absolute', left: 900 - 150 * k - i * 40, top: 960 + 30 * i * k, opacity: lin(f, t0, t0 + 4)}}><FileCheck2 size={46} color={O} strokeWidth={2} /></div>;
				})}
				<Rule y={1070} from={today} weight={1} alpha={0.28} />
				<In at={today + 6} y={1090} w={460}><Body size={32}>Adversaries collect scrambled data today.</Body></In>
				<In at={later + 4} x={592} y={1090} w={428}><Body size={32}>And unlock it later.</Body></In>
			</Mv>
			<Mv a={m2} b={m3}>
				<ActHead numeral="V" act="THE CLOCK" dateline="NIST · THE RECORD · OCT 2026" lines={[{text: 'UPGRADES'}, {text: 'TAKE YEARS', color: O}]} from={m2} />
				<Ico I={Hourglass} at={m2 + 2} x={60} y={566} size={36} color={O} spin={3} />
				<In at={m2 + 2} x={108} y={574}><Small style={{color: O}}>THE DEADLINE</Small></In>
				{f >= y30 - 4 ? <Num x={56} y={626} size={200} color={P.accent}>{yr}</Num> : null}
				<In at={dl} x={600} y={650} w={420}><Body size={34}>The government’s deadline for its most sensitive systems.</Body></In>
				<Scale x={X0} y={950} w={XW} min={2026} max={2035} ticks={[2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035]} labels={['26', '27', '28', '29', '30', '31', '32', '33', '34', '35']} from={m2 + 4} size={21} />
				<Bar x={X0} y={920} w={px(2030) - X0} h={16} from={dl} color={P.accent} />
				{/* a cursor runs from today to the deadline */}
				{f >= dl ? (
					<div style={{position: 'absolute', left: X0 + (px(2030) - X0) * easeOut(f, dl, dl + 14) - 13, top: 884, width: 0, height: 0,
						borderLeft: '13px solid transparent', borderRight: '13px solid transparent', borderTop: `20px solid ${P.ink}`}} />
				) : null}
				{marks.map((m, i) => {
					const x = px(Number(m.year));
					const a = m2 + 10 + i * 6;
					const y = 1000 + (i % 2) * 112;
					return (
						<React.Fragment key={m.year}>
							<Ico I={MARK_ICONS[i]} at={a} x={x - 18} y={y} size={36} color={m.big ? P.accent : P.ink} bob={2} phase={i * 7} />
							<div style={{position: 'absolute', left: x, top: y + 40, transform: 'translateX(-50%)', textAlign: 'center', opacity: lin(f, a, a + 8)}}>
								<Head size={36} color={m.big ? O : P.ink}>{m.year}</Head>
								<Small size={19} alpha={0.6} style={{marginTop: 2}}>{m.label}</Small>
							</div>
						</React.Fragment>
					);
				})}
			</Mv>
			<Mv a={m3}>
				<ActHead numeral="V" act="THE CLOCK" dateline="DEC 3, 2026" lines={[{text: 'THE LOCK ISN’T BROKEN.'}, {text: 'THE RACE JUST STARTED.', color: O}]} from={m3} />
				{/* the race: a flag drops and the line runs */}
				<Ico I={Flag} at={race - 4} x={60} y={566} size={44} color={O} wobble={8} />
				<In at={race - 4} x={116} y={578}><Small style={{color: O}}>THE UPGRADE RACE</Small></In>
				<div style={{position: 'absolute', left: 60, top: 636, width: 960, height: 2, background: 'rgba(20,16,14,0.18)', opacity: lin(f, race - 4, race + 4)}} />
				{f >= race ? <div style={{position: 'absolute', left: 60, top: 633, width: 960 * Math.min(1, (f - race) / 70), height: 8, background: P.accent}} /> : null}
				{f >= race ? <div style={{position: 'absolute', left: 48 + 960 * Math.min(1, (f - race) / 70), top: 625, width: 24, height: 24, borderRadius: 12, background: P.ink}} /> : null}
				<In at={at(A, W.which) - 4} y={680}><Head size={84}>WHICH SIDE ARE YOU ON?</Head></In>
				<VRule x={552} y0={800} y1={1120} from={at(A, W.which)} />
				{[
					{x: 60, k: D.camps.left, c: P.red, I: Siren, names: ['MATTHEW PRINCE', 'JUSTIN DRAKE']},
					{x: 592, k: D.camps.right, c: O, I: ScaleIcon, names: ['ADAM BACK', 'NADIM KOBEISSI', 'VITALIK BUTERIN']},
				].map((col, j) => (
					<React.Fragment key={col.k}>
						<Ico I={col.I} at={at(A, W.which) + j * 6} x={col.x} y={806} size={56} color={col.c} wobble={j === 0 ? 10 : 5} />
						<In at={at(A, W.which) + j * 6} x={col.x + 72} y={810} w={360}><Head size={60} color={col.c}>{col.k}</Head></In>
						{col.names.map((n, i) => (
							<In key={n} at={at(A, W.which) + 8 + j * 6 + i * 4} x={col.x} y={900 + i * 44} w={440}><Small size={25} alpha={0.75}>{n}</Small></In>
						))}
					</React.Fragment>
				))}
				<Ico I={MessageCircle} at={at(A, W.which) + 14} x={300} y={1160} size={44} color={O} bob={4} />
				<In at={at(A, W.which) + 14} x={356} y={1172} w={500}><Small size={25} alpha={0.85} style={{fontWeight: 600, color: O}}>TELL US IN THE COMMENTS</Small></In>
			</Mv>
			<Foot id={A} />
		</>
	);
};

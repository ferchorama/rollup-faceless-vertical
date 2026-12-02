import React from 'react';
import {evolvePath, getLength, getPointAtLength} from '@remotion/paths';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, MINT, RED, YELLOW} from '../lib/palette';
import {backOut, clamp01, inOut, lerp, power2Out, power4Out, tween} from '../lib/anim';
import {fitOneLine, KineticWords} from '../components/BeatText';
import {HostLogos} from '../components/Logos';
import {LOOKS} from '../themes/looks';
import {useFilm} from '../lib/ctx';

/** Hook chart geometry: 600 px plot at x 150-750 (centred in the lower safe band), 448 px tall, 1 SVG unit = 1 px. */
const W = 600;
const H = 448;
const INSET = 40;
const LEFT = 150;
const TOP = 572;
type Pt = {y: number; label?: string};

export const Hook: React.FC = () => {
  const film = useFilm();
  const {scene, t, fps} = useScene();
  const look = LOOKS[film.theme];
  const lines = (scene.lines as string[]) ?? ['', ''];
  const pts = (scene.points as Pt[]) ?? [];
  const isLog = Boolean(scene.log);
  const accent = scene.accent;
  const draw = Number(scene.draw ?? 1.55);
  const tf = (v: number) => (isLog ? Math.log10(Math.max(v, 1e-9)) : v);
  const ys = pts.map((p) => tf(Number(p.y)));
  const lo = Math.min(...ys);
  const hi = Math.max(...ys);
  const span = hi - lo || 1;
  const k = H / 352;
  const py = (y: number) => Math.round((352 - 70 - ((y - lo) / span) * (352 - 150)) * k * 10) / 10;
  const step = (W - 2 * INSET) / Math.max(pts.length - 1, 1);
  const coords = ys.map((y, i) => ({x: Math.round((INSET + i * step) * 10) / 10, y: py(y)}));
  const path = coords.map((c, i) => `${i ? 'L' : 'M'} ${c.x} ${c.y}`).join(' ');
  const baseY = coords[0]?.y ?? 0;
  const peakI = ys.indexOf(hi);
  const peak = coords[peakI] ?? {x: 0, y: 0};
  const dotR = pts.length <= 8 ? 10 : 7;
  const axisNote = String(scene.axis_note ?? (isLog ? 'LOG SCALE' : ''));
  const grid = ((scene.grid as number[]) ?? []).filter((g) => tf(g) >= lo && tf(g) <= hi);

  // @remotion/paths: the line draws with evolvePath and the head rides getPointAtLength
  const len = React.useMemo(() => getLength(path), [path]);
  const dp = draw <= 0.001 ? 1 : inOut(clamp01(t / draw));
  const evo = evolvePath(dp, path);
  const head = getPointAtLength(path, len * dp);
  const headOp = 1 - clamp01((t - (draw - 0.05)) / 0.22);
  const gl = clamp01((t - 0.02) / 0.3);
  const areaOp = power2Out(clamp01((t - 1.1) / 0.5));
  const ping = clamp01((t - 1.15) / 0.6);
  const stagger = Math.min(0.33, draw / Math.max(pts.length - 1, 1));
  const dotStart = pts.length <= 4 ? 0.45 : 0.05;

  const longest = lines.reduce((a, b) => (String(a).length >= String(b).length ? a : b), '');
  const size = fitOneLine(String(longest), 560, 56, 96);
  const at0 = Math.min(Number(scene.first_word_at ?? 0.1), 0);
  const pulseAt = Number(scene.pulse_at ?? 3.0);
  const pulse = pulseAt < 90 ? 1 + 0.04 * Math.abs(Math.sin(clamp01((t - pulseAt) / 0.8) * Math.PI * 3)) * (t >= pulseAt && t < pulseAt + 0.8 ? 1 : 0) : 1;
  const chipAt = Number(scene.chip_at ?? 0.7);
  const stampAt = Number(scene.stamp_at ?? 1.95);
  const chipP = tween(t, chipAt, 0.28, backOut(2.4));
  const stampP = tween(t, stampAt, 0.24, power4Out);
  const chipLeft = Math.min(peak.x + 6, W - 210);
  const chipTop = Math.max(peak.y - 78, 0);
  const lab = {position: 'absolute', bottom: 0, fontFamily: FONT_UI, fontWeight: 800, fontSize: 28, letterSpacing: '0.04em', color: 'rgba(255,255,255,0.72)'} as React.CSSProperties;

  return (
    <>
      <div style={{position: 'absolute', zIndex: 3, left: 126, top: 312, width: 660, paddingLeft: look.hookGutter}} data-box="hook-band" data-kind="text">
        <div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: size, lineHeight: 0.94, letterSpacing: '-3px', textTransform: 'uppercase', color: YELLOW, transform: `scale(${pulse})`, transformOrigin: '0% 50%', ...(look.hookGutter ? {fontFamily: FONT_UI, letterSpacing: '0.02em', textTransform: 'none'} : {})}}>
          {at0 <= 0 ? String(lines[0] ?? '') : <KineticWords text={String(lines[0] ?? '')} at={at0} />}
        </div>
        <div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: size, whiteSpace: 'nowrap', lineHeight: 0.94, letterSpacing: '-3px', textTransform: 'uppercase', color: RED, ...(look.hookGutter ? {fontFamily: FONT_UI, letterSpacing: '0.02em', textTransform: 'none'} : {})}}>
          {at0 <= 0 ? String(lines[1] ?? '') : <KineticWords text={String(lines[1] ?? '')} at={at0 + 0.18} />}
        </div>
      </div>
      <div style={{position: 'absolute', zIndex: 3, left: LEFT, top: TOP, width: W, height: H}} data-box="hook-plot" data-kind="chart">
        <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="xMidYMid meet" style={{overflow: 'visible'}}>
          <defs>
            <linearGradient id="fillgrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={accent} stopOpacity={0.55} />
              <stop offset="100%" stopColor={accent} stopOpacity={0.02} />
            </linearGradient>
          </defs>
          {[py(hi), baseY].map((y, i) => (
            <line key={i} x1={0} y1={y} x2={W} y2={y} stroke="#FFF" strokeOpacity={0.12 * gl} strokeWidth={1} />
          ))}
          {grid.map((g, i) => (
            <line key={`g${i}`} x1={0} y1={py(tf(g))} x2={W} y2={py(tf(g))} stroke="#FFF" strokeOpacity={0.18 * gl} strokeWidth={1} strokeDasharray="4 8" />
          ))}
          <line x1={0} y1={baseY} x2={W} y2={baseY} stroke={MINT} strokeWidth={2.5} strokeDasharray="9 10" opacity={0.9 * clamp01((t - 0.18) / 0.3)} />
          {coords.length > 1 ? (
            <path d={`M ${coords[0].x} ${baseY} L ${path.slice(2)} L ${coords[coords.length - 1].x} ${baseY} Z`} fill="url(#fillgrad)" opacity={areaOp} />
          ) : null}
          <path d={path} fill="none" stroke="#FFFFFF" strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" strokeDasharray={evo.strokeDasharray} strokeDashoffset={evo.strokeDashoffset} />
          {coords.map((c, i) => {
            const p = tween(t, dotStart + i * stagger, 0.2, backOut(2.2));
            return <circle key={i} data-marker cx={c.x} cy={c.y} r={dotR} fill="#0F0A08" stroke="#FFFFFF" strokeWidth={5} transform={`translate(${c.x} ${c.y}) scale(${p}) translate(${-c.x} ${-c.y})`} />;
          })}
          <circle cx={head?.x ?? 0} cy={head?.y ?? 0} r={13} fill={YELLOW} opacity={headOp} style={{filter: 'drop-shadow(0 0 14px rgba(255,237,0,0.95))'}} />
          <circle cx={peak.x} cy={peak.y} r={lerp(10, 46, power2Out(ping))} fill="none" stroke={accent} strokeWidth={3} opacity={ping > 0 && ping < 1 ? 0.8 * (1 - ping) : 0} />
        </svg>
        <div style={{...lab, left: Math.max(Math.round((coords[0]?.x ?? 0) - 24), 0)}}>{pts[0]?.label}</div>
        <div style={{...lab, right: Math.max(Math.round(W - (coords[coords.length - 1]?.x ?? W)) - 24, 0)}}>{pts[pts.length - 1]?.label}</div>
        {axisNote ? <div style={{...lab, left: '50%', transform: 'translateX(-50%)', color: 'rgba(255,255,255,0.62)', letterSpacing: '0.12em'}}>{axisNote}</div> : null}
        <div
          id="hook-chip"
          data-box="hook-chip"
          data-kind="chip"
          style={{position: 'absolute', left: chipLeft, top: chipTop, background: MINT, color: '#04160F', fontFamily: FONT_UI, fontWeight: 900, fontSize: 32, padding: '8px 16px', borderRadius: 4, whiteSpace: 'nowrap', opacity: clamp01((t - chipAt) / 0.1), transform: `scale(${lerp(0.6, 1, chipP)})`}}
        >
          {String(scene.chip ?? '')}
          <HostLogos host="hook-chip" />
        </div>
        <div style={{position: 'absolute', left: 330, top: 210, border: '6px solid #FF6B6B', color: '#FF6B6B', fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 46, letterSpacing: '0.05em', padding: '2px 16px', opacity: clamp01((t - stampAt) / 0.1), transform: `rotate(${lerp(-16, -8, stampP)}deg) scale(${lerp(1.6, 1, stampP)})`}} data-box="hook-stamp" data-kind="chip">
          {String(scene.stamp ?? '')}
        </div>
      </div>
    </>
  );
};



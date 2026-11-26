import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK} from '../lib/palette';
import {clamp01, lerp, power3Out, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';

const W = 740;
const H = 112;
const MIN_GAP = 28;
type Tick = {value: number; label: string; color?: string; say?: string};

/** A value against a scale, drawn as a horizontal measure: labelled ticks, a fill that stops exactly at the value, the number under the marker. */
export const Gauge: React.FC = () => {
  const {scene, t} = useScene();
  const lo = Number(scene.min ?? 0);
  const hi = Number(scene.max ?? 5);
  const value = Number(scene.value);
  const span = hi - lo || 1;
  const xOf = (v: number) => Math.round(W * Math.max(0, Math.min(1, (Number(v) - lo) / span)) * 10) / 10;
  const ticks = (scene.ticks as Tick[]) ?? [];
  const placed: [number, number, number][] = [];
  const rows = ticks.map((tk) => {
    const tx = xOf(tk.value);
    const half = (String(tk.label).length * 0.66 * 40) / 2 + MIN_GAP / 2;
    let row = 0;
    while (placed.some(([r, L, R]) => r === row && tx - half < R && tx + half > L)) row += 1;
    placed.push([row, tx - half, tx + half]);
    return {tx, row};
  });
  const gp = xOf(value);
  const track = tween(t, 0.1, 0.3, power3Out);
  const val = tween(t, 0.3, 0.24, power4Out);
  const fill = power3Out(clamp01((t - 0.42) / 0.85));
  const extra = String(scene.extra_chip ?? '');
  return (
    <div id="gwrap" data-box="gwrap" data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, top: 640, width: W}}>
      <div id="gtrack" data-box="gtrack" data-kind="chart" style={{position: 'relative', width: W, height: H, background: 'rgba(255,255,255,0.10)', borderRadius: 6, opacity: track, transform: `scaleX(${lerp(0.6, 1, track)})`, transformOrigin: '0% 50%'}}>
        <div style={{position: 'absolute', left: 0, top: 0, height: H, width: gp * fill, background: scene.accent, borderRadius: '6px 0 0 6px'}} />
        <div style={{position: 'absolute', left: -6, top: -18, width: 12, height: H + 36, borderRadius: 3, background: '#FFFFFF', boxShadow: '0 0 22px 6px rgba(255,255,255,0.45)', opacity: clamp01((t - 0.42) / 0.1), transform: `translateX(${gp * fill}px)`}} />
      </div>
      {ticks.map((tk, k) => {
        const {tx, row} = rows[k];
        const p = tween(t, 0.24 + k * 0.09, 0.2);
        const col = tk.color ?? INK;
        const spoken = Math.abs(Number(tk.value) - value) < 1e-9;
        const label = (
          <div id={`gticklab${k}`} data-box={`gticklab${k}`} data-kind="text" data-baseline-group={`gticks-row${row}`} style={{position: 'absolute', left: 0, transform: 'translateX(-50%)', bottom: `calc(100% + 22px + ${row * 52}px)`, whiteSpace: 'nowrap', textAlign: 'center', fontFamily: FONT_UI, fontWeight: 800, fontSize: 40, lineHeight: 1, letterSpacing: '0.02em', fontVariantNumeric: 'tabular-nums', color: col}}>
            {tk.label}
          </div>
        );
        return (
          <div key={k} id={`gtick${k}`} style={{position: 'absolute', top: 0, left: tx, width: 0, opacity: p, transform: `translateY(${lerp(8, 0, p)}px)`}}>
            <div id={`gtipline${k}`} style={{position: 'absolute', left: -2, top: -14, width: 4, height: H + 28, background: col}} />
            <Emph id={`gtick${k}`} accent={scene.accent} bar={false} style={{position: 'static'}}>
              {label}
            </Emph>
            {spoken ? null : null}
          </div>
        );
      })}
      <Emph id="gvalue" accent={scene.accent} style={{position: 'absolute', left: 0, top: H + 52}}>
        <div id="gvalue" data-box="gvalue" data-kind="text" style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: 168, lineHeight: 1, letterSpacing: '-3px', fontVariantNumeric: 'tabular-nums', color: scene.accent, opacity: val, transform: `translateY(${lerp(22, 0, val)}px)`}}>
          {String(scene.display ?? value)}
        </div>
      </Emph>
      {extra ? (
        <div id="gchip" data-box="gchip" data-kind="chip" style={{position: 'absolute', left: 0, top: H + 240, display: 'inline-block', background: 'rgba(255,255,255,0.10)', color: '#FFFFFF', fontFamily: FONT_UI, fontWeight: 700, fontSize: 28, padding: '8px 16px', borderRadius: 4}}>
          {extra}
        </div>
      ) : null}
    </div>
  );
};

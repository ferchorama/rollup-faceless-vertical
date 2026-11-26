import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, MUTED} from '../lib/palette';
import {clamp01, lerp, power3Out, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {HostLogos} from '../components/Logos';

type Item = {label: string; prefix?: string; suffix?: string; to: number; decimals?: number; display_to?: string; value?: string; say?: string};

const fmt = (r: Item) => (r.prefix ?? '') + Number(r.to).toLocaleString('en-US', {minimumFractionDigits: r.decimals ?? 0, maximumFractionDigits: r.decimals ?? 0}) + (r.suffix ?? '');

/** Number beats as a slot machine: every digit is a reel that spins two turns and lands, left to right. */
export const Counter: React.FC = () => {
  const {scene, t} = useScene();
  const rows = (scene.items as Item[]) ?? [];
  const size = Number(scene.size ?? 150);
  const hdr = scene.logo_hdr ?? {};
  return (
    <>
      {rows.map((r, i) => {
        const want = r.display_to ?? r.value;
        const text = fmt(r);
        if (want && text !== want) throw new Error(`counter '${r.label}' renders ${JSON.stringify(text)} but displays ${JSON.stringify(want)}`);
        const y = 430 + i * 210 + Object.entries(hdr).reduce((a, [k, v]) => (Number(k) <= i ? a + Number(v) : a), 0);
        const at = 0.16 + i * 0.34;
        const ent = tween(t, at, 0.3, power4Out);
        let digitIdx = 0;
        const digits = text.split('').filter((c) => /\d/.test(c)).length;
        const last = at + 0.06 + Math.max(digits - 1, 0) * 0.045 + 0.95;
        const recoil = t >= last && t < last + 0.16 ? -6 * Math.sin(clamp01((t - last) / 0.16) * Math.PI) : 0;
        return (
          <div key={i} id={`crow${i}`} data-box={`crow${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: 126, width: 654, top: y, borderBottom: '1px solid rgba(255,255,255,0.12)', paddingBottom: 16, opacity: clamp01((t - at) / 0.1), transform: `translateY(${lerp(34, 0, ent) + recoil}px)`}}>
            <HostLogos host={`crow${i}`} />
            <div style={{fontFamily: FONT_UI, fontWeight: 800, fontSize: 30, letterSpacing: '0.04em', textTransform: 'uppercase', color: MUTED, lineHeight: '36px'}}>
              <Emph id={`crow${i}`} accent={scene.accent} style={{display: 'inline-block'}}>
                {r.label}
              </Emph>
            </div>
            <div style={{fontFamily: FONT_HEAD, fontWeight: 900, height: size, lineHeight: 1, fontSize: size, color: scene.accent, fontVariantNumeric: 'tabular-nums', letterSpacing: '-2px', display: 'flex', alignItems: 'center', overflow: 'hidden'}}>
              {text.split('').map((ch, k) => {
                if (!/\d/.test(ch)) return <span key={k} style={{display: 'inline-block'}}>{ch}</span>;
                const j = digitIdx++;
                const d = Number(ch);
                const p = power3Out(clamp01((t - (at + 0.06 + j * 0.045)) / 0.95));
                const offset = -(2 * 10 + d) * size * p;
                return (
                  <span key={k} style={{position: 'relative', display: 'inline-block', overflow: 'hidden', width: '0.6em', height: size, lineHeight: `${size}px`, verticalAlign: 'top'}}>
                    <span style={{position: 'absolute', left: 0, top: 0, display: 'block', textAlign: 'center', width: '100%', transform: `translateY(${offset}px)`}}>
                      {new Array(30).fill(0).map((_, c) => (
                        <div key={c} style={{height: size, lineHeight: `${size}px`, textAlign: 'center'}}>{c % 10}</div>
                      ))}
                    </span>
                  </span>
                );
              })}
            </div>
          </div>
        );
      })}
    </>
  );
};

import React from 'react';
import {useScene} from '../lib/ctx';
import {FONT_HEAD, FONT_UI, INK, MUTED, YELLOW} from '../lib/palette';
import {backOut, clamp01, lerp, power4Out, tween} from '../lib/anim';
import {Emph} from '../components/Emph';
import {HostLogos} from '../components/Logos';

const STEP_LEFT = 186;
const STEP_CX = 147;
const STEP_DOT = 22;
const STEP_DOT_TOP = 8;
const STEP_RAIL_W = 4;
const STEP_W = 594;
const VAL_EM = 0.64;
const STEP_LAB_LH = 34;
type Frame = {label: string; value: string; note?: string; color?: string; say?: string};

/** A vertical rail with 2-4 staged values. A lead logo column indents every frame and the value type is fitted to the narrower column. */
export const Step: React.FC = () => {
  const {scene, t} = useScene();
  const rows = (scene.frames as Frame[]) ?? [];
  const big = scene.size === 'big' && rows.length <= 3;
  const [y0, pitch] = big ? [404, 226] : [420, 216];
  const lead = Number(scene.lead_col ?? 0);
  const padx = lead ? lead + 24 : 0;
  const longest = Math.max(...rows.map((r) => String(r.value).length), 1);
  const valSize = lead ? Math.floor(Math.min(big ? 108 : 88, (STEP_W - padx) / (VAL_EM * longest))) : big ? 108 : 88;
  const labSize = big ? 32 : 28;
  const noteSize = big ? 32 : 28;
  const railTop = y0 + STEP_DOT_TOP + STEP_DOT / 2;
  const railH = Math.max(0, (rows.length - 1) * pitch);
  const rp = tween(t, 0.2, 0.5);
  return (
    <>
      <div id="steprail" data-box="steprail" data-kind="rail" style={{position: 'absolute', zIndex: 2, left: STEP_CX - STEP_RAIL_W / 2, width: STEP_RAIL_W, top: railTop, height: railH, background: `linear-gradient(to bottom, ${scene.accent}, rgba(255,255,255,0.06))`, transform: `scaleY(${rp})`, transformOrigin: '50% 0%'}} />
      {rows.map((r, i) => {
        const at = 0.26 + i * 0.32;
        const p = tween(t, at, 0.3, power4Out);
        const dp = tween(t, at, 0.22, backOut(3));
        return (
          <div key={i} id={`step${i}`} data-box={`step${i}`} data-kind="row" style={{position: 'absolute', zIndex: 3, left: STEP_LEFT, width: STEP_W, top: y0 + i * pitch, paddingLeft: padx, boxSizing: 'border-box', opacity: clamp01((t - at) / 0.1), transform: `translateX(${lerp(44, 0, p)}px)`}}>
            <HostLogos host={`step${i}`} />
            <div id={`stepdot${i}`} data-box={`stepdot${i}`} data-kind="dot" data-align-to="steprail" style={{position: 'absolute', top: STEP_DOT_TOP, left: STEP_CX - STEP_LEFT - STEP_DOT / 2, width: STEP_DOT, height: STEP_DOT, borderRadius: '50%', border: `4px solid ${r.color ?? YELLOW}`, background: '#0F0A08', boxSizing: 'border-box', transform: `scale(${dp})`}} />
            <div style={{lineHeight: `${STEP_LAB_LH}px`, fontFamily: FONT_UI, fontWeight: 800, fontSize: labSize, letterSpacing: '0.06em', textTransform: 'uppercase', color: MUTED}}>{r.label}</div>
            <Emph id={`step${i}`} accent={scene.accent}>
              <div style={{fontFamily: FONT_HEAD, fontWeight: 900, fontSize: valSize, lineHeight: 1.02, fontVariantNumeric: 'tabular-nums', color: r.color ?? INK}}>{r.value}</div>
            </Emph>
            <div style={{fontFamily: FONT_UI, fontWeight: 600, fontSize: noteSize, color: 'rgba(255,255,255,0.62)'}}>{r.note ?? ''}</div>
          </div>
        );
      })}
    </>
  );
};

import React from 'react';
import {Img, staticFile} from 'remotion';
import {useScene} from '../lib/ctx';
import {backOut, clamp01, lerp, tween} from '../lib/anim';
import {FONT_UI} from '../lib/palette';
import type {LogoPlan} from '../lib/types';

/**
 * Large, anchored logos. A logo is part of the data it names: its position comes from the element
 * it names (`host`), never from free coordinates, and its optical size is fixed per role
 * (sqrt(w x h) = 160 px hero, 112 secondary). Real transparent marks only; a dark mark with no reversed
 * file gets a light chip; no file at all renders the brand's name in type.
 * The slot geometry is the one in references/look.md ("Logo anchoring").
 */
const slotStyle = (l: LogoPlan, bw: number, bh: number): React.CSSProperties => {
  switch (l.slot) {
    case 'lead':
      return {left: Math.round((l.col || bw) / 2 - bw / 2), top: `calc(50% - ${bh / 2}px)`};
    case 'header':
      return l.flow
        ? {position: 'relative', left: 'auto', top: 'auto', marginBottom: l.gap}
        : {left: 0, top: -(bh + l.gap)};
    case 'row-end': {
      const top = l.lab_h ? Math.round(l.lab_h / 2 - bh / 2) : `calc(50% - ${bh / 2}px)`;
      return {left: 'auto', right: l.inset, top};
    }
    case 'left-of':
      return {left: 'auto', right: `calc(100% + ${l.gap}px)`, top: `calc(50% - ${bh / 2}px)`};
    case 'below':
      return {left: 0, top: `calc(100% + ${l.gap}px)`};
    default:
      return {left: l.free?.left ?? 126, top: l.free?.top ?? 942};
  }
};

export const Logo: React.FC<{plan: LogoPlan; group: string}> = ({plan, group}) => {
  const {t} = useScene();
  const bw = plan.chip ? plan.w + 40 : plan.w;
  const bh = plan.chip ? plan.h + 28 : plan.h;
  const dx = plan.slot === 'row-end' ? 40 : -40;
  const p = tween(t, plan.at, 0.38, backOut(2.2));
  const vis = clamp01((t - plan.at) / 0.12);
  // one gentle lift on the spoken name, growing away from the safe edge the slot is pinned to
  const pulse = plan.tagged ? Math.sin(clamp01((t - (plan.at + 0.4)) / 0.32) * Math.PI) * 0.03 : 0;
  const origin = plan.slot === 'row-end' || plan.slot === 'left-of' ? '100% 50%' : '0% 50%';
  const st = slotStyle(plan, bw, bh);
  const common: React.CSSProperties = {
    position: 'absolute',
    width: bw,
    height: bh,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    opacity: vis,
    transform: `translateX(${lerp(dx, 0, p)}px) scale(${lerp(0.6, 1, p) + pulse}) rotate(${lerp(dx > 0 ? 6 : -6, 0, p)}deg)`,
    transformOrigin: origin,
    zIndex: 4,
    ...(plan.chip
      ? {background: 'rgba(255,255,255,0.94)', borderRadius: 6, boxShadow: '0 6px 24px rgba(0,0,0,0.45)'}
      : {}),
    ...st,
  };
  const attrs = {
    'data-box': `logo:${plan.id}`,
    'data-kind': 'logo',
    'data-logo-role': plan.role,
    'data-slot': plan.slot,
    'data-host': plan.host,
    'data-gap': plan.gap,
    'data-inset': plan.inset,
    'data-col': plan.col,
    'data-logo-group': group,
    'data-logo-id': plan.id,
  } as Record<string, string | number>;
  if (!plan.src) {
    return (
      <div {...attrs} style={{...common, width: 'auto', height: 'auto'}}>
        <span style={{fontFamily: FONT_UI, fontWeight: 800, fontSize: 36, letterSpacing: '0.14em', color: 'rgba(255,255,255,0.95)'}}>
          {plan.label}
        </span>
      </div>
    );
  }
  return (
    <div {...attrs} style={common}>
      <Img src={staticFile(plan.src)} alt={plan.label} style={{width: plan.w, height: plan.h, maxWidth: 'none', maxHeight: 'none', objectFit: 'contain'}} />
    </div>
  );
};

/** Every logo anchored to `host` renders inside it (the host is `position: relative/absolute`). */
export const HostLogos: React.FC<{host: string}> = ({host}) => {
  const {scene} = useScene();
  return (
    <>
      {scene.logos
        .filter((l) => l.host === host)
        .map((l) => (
          <Logo key={l.id} plan={l} group={scene.beat} />
        ))}
    </>
  );
};

/** Logos with no data element to anchor to (unanchored free position). */
export const FreeLogos: React.FC = () => {
  const {scene} = useScene();
  return (
    <>
      {scene.logos
        .filter((l) => l.slot === 'free')
        .map((l) => (
          <Logo key={l.id} plan={l} group={scene.beat} />
        ))}
    </>
  );
};

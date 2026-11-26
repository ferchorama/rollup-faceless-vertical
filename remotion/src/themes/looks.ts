import type React from 'react';
import {FONT_HEAD, FONT_UI} from '../lib/palette';
import type {ThemeName} from '../lib/types';

/** How each theme restyles the shared scene parts. The beat plan, timings, safe rect and captions are identical across themes. */
export type Look = {
  label: string;
  beatText: React.CSSProperties;
  hookGutter: number; // terminal reserves a prompt column
  barTrack: React.CSSProperties;
  barFill: (accent: string) => React.CSSProperties;
  barCap: 'white' | 'accent' | 'none';
  barCapW: number;
  barCapH: number;
  barVal: React.CSSProperties;
  barH: number;
  src: React.CSSProperties;
  srcPrefix: string;
  sblock: React.CSSProperties;
  uline: boolean;
};

const base: Look = {
  label: 'Editorial news desk',
  beatText: {},
  hookGutter: 0,
  barTrack: {background: '#2A2420'},
  barFill: (a) => ({background: a}),
  barCap: 'white',
  barCapW: 10,
  barCapH: 64,
  barVal: {},
  barH: 46,
  src: {},
  srcPrefix: '',
  sblock: {},
  uline: false,
};

export const LOOKS: Record<ThemeName, Look> = {
  broadcast: base,
  terminal: {
    ...base,
    label: 'Live data terminal',
    beatText: {fontFamily: FONT_UI, fontWeight: 800, letterSpacing: '0.02em', textTransform: 'none', paddingLeft: 76},
    hookGutter: 76,
    barTrack: {background: 'transparent'},
    barFill: (a) => ({backgroundImage: `repeating-linear-gradient(to right, ${a} 0 16px, transparent 16px 22px)`}),
    barCap: 'accent',
    barCapW: 4,
    src: {letterSpacing: '0.04em'},
    srcPrefix: '// ',
  },
  poster: {
    ...base,
    label: 'Kinetic poster',
    beatText: {fontSize: 58, lineHeight: 1.0, letterSpacing: '-2px', textShadow: '0 4px 0 rgba(0,0,0,0.45)'},
    barTrack: {background: 'rgba(255,255,255,0.10)'},
    barH: 46,
    barCapW: 10,
    barCapH: 60,
    barVal: {fontSize: 82},
    src: {letterSpacing: '0.02em'},
  },
  harvest: {
    ...base,
    label: 'Warm autumn editorial',
    beatText: {color: '#FFF3DF', textShadow: '0 4px 0 rgba(60,20,0,0.55)', letterSpacing: '-1.2px'},
    barTrack: {background: 'rgba(255,240,220,0.12)', borderRadius: 22, overflow: 'hidden'},
    barFill: (a) => ({background: `linear-gradient(90deg, #FFC23D, ${a}, #E8442E)`, borderRadius: 22}),
    barCap: 'none',
    barH: 44,
    barVal: {fontSize: 76, color: '#FFE2A8'},
    src: {color: 'rgba(255,236,210,0.70)'},
    sblock: {borderRadius: '0 18px 18px 0', background: 'rgba(255,180,90,0.10)'},
    uline: true,
  },
};

export const HEAD = FONT_HEAD;

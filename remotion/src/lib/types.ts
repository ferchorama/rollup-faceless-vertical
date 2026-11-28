/** The contract between scripts/build_film.py and the Remotion template (film.json). */
export type ThemeName = 'broadcast' | 'terminal' | 'poster' | 'harvest';
export type EmphasisMode = 'highlight' | 'dialogue' | 'none';
/** The shot grammar: what the beat is visually, independent of what its data is. */
export type TreatmentName = 'chart-led' | 'type-led' | 'photo-led';

export type CapWord = {text: string; at: number; off: number};
export type CapGroup = {start: number; end: number; words: CapWord[]};
export type SkillCaptionData = {total: number; groups: CapGroup[]};

export type LogoSlot = 'lead' | 'header' | 'row-end' | 'left-of' | 'below' | 'free';
export type LogoRole = 'hero' | 'secondary' | 'row' | 'attribution' | 'chip';

/** One brand mark, already sized (optical area per role) and anchored by build_film.py. */
export type LogoPlan = {
  id: string;
  src: string | null; // public-dir relative path; null = text label only
  label: string;
  w: number; // ink box
  h: number;
  chip: boolean; // light chip behind a dark mark (only when no reversed file exists)
  slot: LogoSlot;
  role: LogoRole;
  host: string; // id of the element the logo is anchored to
  gap: number;
  inset: number;
  col: number; // lead column width
  flow: boolean; // in flow, above the host's first line
  at: number; // beat-relative seconds (spoken word)
  tagged: boolean; // true when `at` came from a spoken word
  free?: {left: number; top: number}; // unanchored fallback position
  lab_h?: number | null;
};

export type EmphEvent = {sel: string; at: number};

export type SceneSpec = {
  beat: string;
  type: 'hook' | 'bars' | 'counter' | 'quote' | 'step' | 'gauge' | 'prob' | 'stack' | 'closer';
  start: number; // seconds, from beats.resolved.json
  duration: number;
  end: number;
  text?: string;
  source?: string;
  ground?: string;
  accent: string;
  bg?: string; // public-dir relative photo
  bg_pos?: string;
  bg_tint?: number;
  treatment?: TreatmentName; // chart-led | type-led | photo-led (defaults to the film's)
  variant?: string; // arrangement inside a scene type: bars rows|columns|lollipop, counter rows|hero|split
  first_word_at?: number | null;
  emph: EmphEvent[]; // spoken-order emphasis, resolved to beat-relative seconds
  unspoken: string[];
  logos: LogoPlan[];
  lead_col?: number;
  logo_hdr?: Record<string, number>;
  // scene-type specific fields come straight from spec.json
  [k: string]: unknown;
};

export type SfxHit = {at: number; src: string; duration: number; volume: number};

export type Film = {
  id: string;
  fps: number;
  width: number;
  height: number;
  total: number; // seconds, VO + tail (no outro: it is appended after the render)
  vo_total: number;
  vo: string;
  vo_duration: number;
  vo_limit: [number, number]; // min, max seconds for this ending mode
  ending: 'designed' | 'none';
  theme: ThemeName;
  default_treatment?: TreatmentName;
  brand: {logo: string; top: number; right: number; width: number};
  disclaimer?: string;
  disclaimer_top: number;
  disclaimer_center?: boolean;  // centre the line on the frame instead of the content column
  disclaimer_left: number;
  caption_top: number;
  caption_height: number;
  emphasis: EmphasisMode;
  highlight_strength: 'subtle' | 'strong';
  bg_tint: number;
  text_scale: number;
  transition: {frames: number; kind: string; per: Record<string, string>};
  ticker?: string[];
  /** per-frame loudness and onsets from scripts/audio_analysis.py; absent = no reactivity */
  energy?: {fps: number; duration: number; frames: number; rms: number[]; smooth: number[]; onsets: {t: number; strength: number}[]};
  /** the music bed, public-dir relative; absent = no bed */
  music?: string;
  music_gain?: number; // base gain, before ducking
  music_duck?: number; // the gain multiplier while the voice is speaking
  scenes: SceneSpec[];
  sfx: SfxHit[];
  captions: SkillCaptionData;
  audit?: boolean; // BoxProbe logs element boxes (qc.py overlap / logos)
};

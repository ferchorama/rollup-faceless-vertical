import type {Film} from './types';

/** Placeholder props so `remotion studio` opens; real films pass --props=film.json (scripts/build_film.py). */
export const stubFilm: Film = {
  id: 'stub',
  fps: 30,
  width: 1080,
  height: 1920,
  total: 3,
  vo_total: 3,
  vo: 'vo.mp3',
  vo_duration: 70,
  vo_limit: [61, 81],
  ending: 'designed',
  theme: 'broadcast',
  brand: {logo: 'brand/the_rollup_logo_white_dropshadow.png', top: 214, right: 96, width: 280},
  disclaimer_top: 1216,
  disclaimer_left: 120,
  caption_top: 1116,
  caption_height: 124,
  emphasis: 'highlight',
  highlight_strength: 'subtle',
  bg_tint: 0.7,
  text_scale: 1,
  transition: {frames: 0, kind: 'slide', per: {}},
  scenes: [],
  sfx: [],
  captions: {total: 3, groups: []},
};

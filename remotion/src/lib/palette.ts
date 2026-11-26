export const INK = '#FFFFFF';
export const MUTED = '#B9C0CC';
export const YELLOW = '#FFED00';
export const RED = '#FF4A4A';
export const MINT = '#00E08F';
export const AMBER = '#FFB020';
export const BLUE = '#5B8CFF';
export const VIOLET = '#B57BFF';
export const ACCENT_SECOND = '#FF4A4A';
export const ORANGE = '#F7931A'; // bitcoin orange (v5 accent)
export const GOLD = '#E8A33D'; // harvest gold (v5 accent)

/** Warm ink: every ground is a tinted near-black with a warm cast (v5), so a cut reads as a colour change, not a blink. */
export const GROUNDS: Record<string, string> = {
  black: '#0F0A08',
  red: '#1C0910',
  mint: '#06150F',
  amber: '#1A1007',
  blue: '#0A1020',
  violet: '#140A1F',
};

export const ACCENT: Record<string, string> = {
  black: YELLOW,
  red: RED,
  mint: MINT,
  amber: AMBER,
  blue: BLUE,
  violet: VIOLET,
};

/** Safe rect: the intersection of the Shorts, TikTok and Reels chrome on 1080x1920. */
export const SAFE = {left: 120, top: 288, right: 780, bottom: 1248, upperW: 768, lowerW: 660};
export const SOURCE_Y = 1064;
export const RAIL_Y = 1384;

export const FONT_HEAD = 'RollupBarlow, Barlow, sans-serif';
export const FONT_UI = 'RollupInter, Inter, sans-serif';
export const FONT_COND = 'RollupBarlowCondensed, "Barlow Condensed", sans-serif';

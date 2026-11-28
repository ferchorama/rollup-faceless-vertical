import type React from 'react';

/**
 * Treatments — the shot grammar.
 *
 * A scene's `type` says what the DATA is (bars, counter, gauge). A treatment says what the
 * BEAT is visually, which is a different question and historically the same answer every
 * time. Three treatments, each a real composition change, not a restyle:
 *
 *   chart-led   the graphic is the subject. Type sits above it. (the old behaviour, default)
 *   type-led    the words are the subject. Type grows, the graphic compacts to the lower band.
 *   photo-led   the photograph is the subject. Type drops to the lower third, the data
 *               graphic is withheld — for beats where the picture carries the meaning.
 *
 * Every value here is inside the measured safe rect (y 288..1248). Nothing moves content
 * into the platform chrome: `type-led` shrinks the graphic toward the bottom of the band and
 * `photo-led` moves the words down, never up.
 */
export type TreatmentName = 'chart-led' | 'type-led' | 'photo-led';

export type Treatment = {
  label: string;
  text: {
    top: number;
    /** multiplier on the fitted headline size */
    scale: number;
    align: 'left' | 'center';
    maxLines: number;
  };
  body: {
    /** when true the data graphic is withheld and the photograph carries the beat */
    hidden: boolean;
    scale: number;
    /** the y the graphic shrinks toward, so it can never grow up into the type */
    anchorBottom: number;
  };
  photo: {
    /** black tint over the photo; a lower tint means the photograph is the subject */
    tint: number;
    blur: number;
    scrim: 'none' | 'bottom';
  };
  /** a giant ghost numeral behind the type, taken from `scene.ghost` */
  ghost: boolean;
};

const BASE: Omit<Treatment, 'label'> = {
  text: {top: 300, scale: 1, align: 'left', maxLines: 2},
  body: {hidden: false, scale: 1, anchorBottom: 1040},
  photo: {tint: 0.7, blur: 3, scrim: 'none'},
  ghost: false,
};

export const TREATMENTS: Record<TreatmentName, Treatment> = {
  'chart-led': {...BASE, label: 'The chart is the subject'},
  'type-led': {
    label: 'The words are the subject',
    text: {top: 300, scale: 1.22, align: 'left', maxLines: 3},
    body: {hidden: false, scale: 0.58, anchorBottom: 1120},
    photo: {tint: 0.8, blur: 5, scrim: 'none'},
    ghost: true,
  },
  'photo-led': {
    label: 'The photograph is the subject',
    // 810 + two lines of ~74px clears the source line at 1064 and the caption band at 1116
    text: {top: 810, scale: 0.95, align: 'left', maxLines: 2},
    body: {hidden: true, scale: 1, anchorBottom: 1248},
    photo: {tint: 0.3, blur: 1, scrim: 'bottom'},
    ghost: false,
  },
};

export const TREATMENT_NAMES = Object.keys(TREATMENTS) as TreatmentName[];

export const isTreatment = (v: unknown): v is TreatmentName =>
  typeof v === 'string' && (TREATMENT_NAMES as string[]).includes(v);

/** The treatment for a scene, falling back to the film's default, then to chart-led. */
export const treatmentOf = (sceneValue: unknown, filmDefault: unknown): Treatment => {
  const name = isTreatment(sceneValue) ? sceneValue : isTreatment(filmDefault) ? filmDefault : 'chart-led';
  return TREATMENTS[name];
};

/** The graphic's wrapper: shrink toward `anchorBottom` so it never rises into the headline. */
export const bodyStyle = (tr: Treatment): React.CSSProperties => ({
  position: 'absolute',
  inset: 0,
  zIndex: 2,
  display: tr.body.hidden ? 'none' : 'block',
  // Scale about the CONTENT COLUMN's left edge (126), not the frame's (0). Content is placed
  // at left 126, so an origin of 0 drags it to 126*scale — with scale 0.58 that is x=73, which
  // is outside the 120 px safe edge. Measured by the frame-0 hook audit.
  transform: tr.body.scale === 1 ? undefined : `scale(${tr.body.scale})`,
  transformOrigin: `126px ${tr.body.anchorBottom}px`,
});

/** A gradient that keeps the type legible over a bright photograph. */
export const scrimStyle = (tr: Treatment): React.CSSProperties | null =>
  tr.photo.scrim === 'bottom'
    ? {
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 0,
        height: 760,
        background: 'linear-gradient(to top, rgba(0,0,0,0.88) 0%, rgba(0,0,0,0.62) 42%, rgba(0,0,0,0) 100%)',
      }
    : null;

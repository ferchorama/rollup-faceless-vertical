import React from 'react';
import {cancelRender, continueRender, delayRender, useCurrentFrame} from 'remotion';
import {useFilm} from '../lib/ctx';

/**
 * qc.py overlap / logos: when film.audit is true, after every painted frame this logs the boxes of every
 * [data-box] element as one `__RBOX__{...}` console line (collected through renderStill's onBrowserLog).
 * Never mounted in a normal render.
 */
export const BoxProbe: React.FC = () => {
  const film = useFilm();
  const frame = useCurrentFrame();
  const [handle] = React.useState(() => (film.audit ? delayRender('box probe') : -1));
  React.useEffect(() => {
    if (!film.audit) return;
    try {
      const boxes = Array.from(document.querySelectorAll('[data-box]')).map((el) => {
        const r = el.getBoundingClientRect();
        let o = 1;
        for (let e: Element | null = el; e && e.nodeType === 1; e = e.parentElement) {
          const cs = getComputedStyle(e);
          if (cs.display === 'none' || cs.visibility === 'hidden') {
            o = 0;
            break;
          }
          o *= parseFloat(cs.opacity || '1');
        }
        const d = (el as HTMLElement).dataset;
        return {id: d.box, kind: d.kind, x: r.x, y: r.y, w: r.width, h: r.height, o: +o.toFixed(3), ...d};
      });
      const circles = Array.from(document.querySelectorAll('svg circle[data-marker]')).map((el) => {
        const r = el.getBoundingClientRect();
        return {w: r.width, h: r.height};
      });
      // eslint-disable-next-line no-console
      console.log('__RBOX__' + JSON.stringify({frame, boxes, circles}));
      continueRender(handle);
    } catch (e) {
      cancelRender(e);
    }
  }, [film.audit, frame, handle]);
  return null;
};

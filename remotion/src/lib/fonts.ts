import React from 'react';
import {cancelRender, continueRender, delayRender, staticFile} from 'remotion';

type Face = {family: string; file: string; weight: string};
const FACES: Face[] = [
  {family: 'RollupBarlow', file: 'fonts/Barlow-ExtraBold.ttf', weight: '800'},
  {family: 'RollupBarlow', file: 'fonts/Barlow-Black.ttf', weight: '900'},
  {family: 'RollupBarlow', file: 'fonts/Barlow-Bold.ttf', weight: '700'},
  {family: 'RollupInter', file: 'fonts/Inter-var.ttf', weight: '100 900'},
  {family: 'RollupBarlowCondensed', file: 'fonts/BarlowCondensed-Bold.ttf', weight: '700'},
];

let promise: Promise<void> | null = null;
const load = (): Promise<void> => {
  if (!promise) {
    promise = Promise.all(
      FACES.map((f) => {
        const face = new FontFace(f.family, `url(${staticFile(f.file)})`, {weight: f.weight, style: 'normal'});
        return face.load().then((loaded) => {
          (document.fonts as unknown as {add: (x: FontFace) => void}).add(loaded);
        });
      }),
    ).then(() => undefined);
  }
  return promise;
};

/** Loads the skill's self-hosted fonts (the project's public/fonts) and holds the first frame until they are ready. */
export const useFontsReady = (): boolean => {
  const [ready, setReady] = React.useState(false);
  const [handle] = React.useState(() => delayRender('rollup fonts'));
  React.useEffect(() => {
    load()
      .then(() => {
        setReady(true);
        continueRender(handle);
      })
      .catch((e) => cancelRender(e));
  }, [handle]);
  return ready;
};

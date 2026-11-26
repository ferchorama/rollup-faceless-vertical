import React from 'react';
import type {Film, SceneSpec} from './types';

export const FilmContext = React.createContext<Film | null>(null);
export const useFilm = (): Film => {
  const f = React.useContext(FilmContext);
  if (!f) throw new Error('FilmContext missing');
  return f;
};

export type SceneCtx = {scene: SceneSpec; t: number; frame: number; fps: number; startFrame: number};
export const SceneContext = React.createContext<SceneCtx | null>(null);
/** `t` is seconds since the beat's own start (the voice is the clock), `frame` the absolute frame. */
export const useScene = (): SceneCtx => {
  const c = React.useContext(SceneContext);
  if (!c) throw new Error('SceneContext missing');
  return c;
};

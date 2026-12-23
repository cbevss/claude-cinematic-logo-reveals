// schedule.json is written by scripts/strokegen.py; regenerate it, do not edit it by hand.
import data from './schedule.json';

export type Contour = {
  key: string;
  element: string;
  d: string;
  colour: string;
  width: number;
  keepStroke: boolean;
  start: number;
  end: number;
};

export type Fill = {id: string; d: string; colour: string; rule: string; opacity: number};

export const schedule = data as unknown as {
  viewBox: [number, number, number, number];
  bezier: [number, number, number, number];
  drawEnd: number;
  fillStart: number;
  fillEnd: number;
  contours: Contour[];
  fills: Fill[];
};

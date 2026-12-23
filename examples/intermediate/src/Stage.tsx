import React from 'react';
import {AbsoluteFill, useVideoConfig} from 'remotion';
import {brand} from './brand';
import {schedule} from './schedule';

export const logoBox = (width: number, height: number) => {
  const [, , viewWidth, viewHeight] = schedule.viewBox;
  const w = width * brand.logoWidth;
  const h = (w * viewHeight) / viewWidth;
  return {width: w, height: h, left: (width - w) / 2, top: (height - h) / 2};
};

// Every archetype draws into the same box, so their final frames are identical.
export const Stage: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => {
  const {width, height} = useVideoConfig();
  const box = logoBox(width, height);
  return (
    <AbsoluteFill style={{backgroundColor: brand.background}}>
      <svg
        viewBox={schedule.viewBox.join(' ')}
        style={{position: 'absolute', ...box, overflow: 'visible', ...style}}
      >
        {children}
      </svg>
    </AbsoluteFill>
  );
};

export const LogoFills: React.FC<{opacity?: number}> = ({opacity = 1}) => (
  <g opacity={opacity}>
    {schedule.fills.map((f) => (
      <path key={f.id} d={f.d} fill={f.colour} fillRule={f.rule as 'nonzero' | 'evenodd'} opacity={f.opacity} />
    ))}
  </g>
);

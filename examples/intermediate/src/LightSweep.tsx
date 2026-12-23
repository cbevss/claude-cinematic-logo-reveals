import React from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {schedule} from './schedule';
import {LogoFills, Stage} from './Stage';

// A highlight clipped to the artwork. It enters and leaves completely, so the held frame is flat brand colour.
export const Sweep: React.FC<{start: number; seconds?: number; strength?: number}> = ({
  start,
  seconds = 0.8,
  strength = 0.75,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [x, y, w, h] = schedule.viewBox;
  const band = w * 0.16;
  const lean = h * 0.45;
  const t = frame / fps;
  if (t <= start || t >= start + seconds) {
    return null;
  }
  const left = interpolate(t, [start, start + seconds], [x - band - lean, x + w + lean], {
    easing: Easing.bezier(0.45, 0, 0.55, 1),
  });
  return (
    <>
      <defs>
        <clipPath id="sweep-clip">
          {schedule.fills.map((f) => (
            <path key={f.id} d={f.d} clipRule={f.rule as 'nonzero' | 'evenodd'} />
          ))}
        </clipPath>
        <linearGradient id="sweep-light" x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="#fff" stopOpacity="0" />
          <stop offset="0.5" stopColor="#fff" stopOpacity={strength} />
          <stop offset="1" stopColor="#fff" stopOpacity="0" />
        </linearGradient>
      </defs>
      <g clipPath="url(#sweep-clip)">
        <polygon
          points={`${left + lean},${y} ${left + lean + band},${y} ${left + band},${y + h} ${left},${y + h}`}
          fill="url(#sweep-light)"
        />
      </g>
    </>
  );
};

export const LightSweep: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const opacity = interpolate(frame / fps, [0, 0.6], [0, 1], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  return (
    <Stage>
      <LogoFills opacity={opacity} />
      <Sweep start={0.7} seconds={1.0} />
    </Stage>
  );
};

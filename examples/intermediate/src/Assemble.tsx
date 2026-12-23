import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {schedule} from './schedule';
import {Stage} from './Stage';

// Parts travel in along the line from the lock-up centre through their own centre and stop on one frame.
const centreX = (d: string) => {
  const xs = [...d.matchAll(/(-?[\d.]+) (-?[\d.]+)/g)].map((m) => Number(m[1]));
  return (Math.min(...xs) + Math.max(...xs)) / 2;
};

export const Assemble: React.FC<{hit?: number}> = ({hit = 1.5}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [x, , w] = schedule.viewBox;
  const hitFrame = Math.round(hit * fps);
  const stagger = Math.round(0.07 * fps);
  const travel = Math.round(0.8 * fps);
  const order = [...schedule.fills].sort((a, b) => centreX(a.d) - centreX(b.d));
  return (
    <Stage>
      {order.map((f, i) => {
        const land = hitFrame - (order.length - 1 - i) * stagger;
        const p =
          frame >= land
            ? 1
            : spring({frame: frame - (land - travel), fps, config: {damping: 200}, durationInFrames: travel});
        const from = (centreX(f.d) - (x + w / 2)) * 0.6;
        return (
          <path
            key={f.id}
            d={f.d}
            fill={f.colour}
            fillRule={f.rule as 'nonzero' | 'evenodd'}
            transform={`translate(${from * (1 - p)} ${30 * (1 - p)})`}
            opacity={interpolate(p, [0, 0.5], [0, 1], {extrapolateRight: 'clamp'})}
          />
        );
      })}
    </Stage>
  );
};

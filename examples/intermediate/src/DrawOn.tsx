import React from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {schedule} from './schedule';
import {LogoFills, Stage} from './Stage';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const DrawOnContent: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const ease = Easing.bezier(...schedule.bezier);
  const fill = interpolate(t, [schedule.fillStart, schedule.fillEnd], [0, 1], clamp);
  return (
    <>
      <LogoFills opacity={fill} />
      {schedule.contours.map((c) => {
        const p = interpolate(t, [c.start, c.end], [0, 1], {...clamp, easing: ease});
        const opacity = c.keepStroke ? 1 : 1 - fill;
        // Leave the path out until it has started, so no renderer can leave a cap dot on the start point.
        if (p <= 0 || opacity <= 0) {
          return null;
        }
        return (
          <path
            key={c.key}
            d={c.d}
            fill="none"
            stroke={c.colour}
            strokeWidth={c.width}
            strokeOpacity={opacity}
            strokeLinejoin="round"
            pathLength={1000}
            strokeDasharray={p < 1 ? '1000 1000' : undefined}
            strokeDashoffset={p < 1 ? 1000 * (1 - p) : undefined}
          />
        );
      })}
    </>
  );
};

export const DrawOn: React.FC = () => (
  <Stage>
    <DrawOnContent />
  </Stage>
);

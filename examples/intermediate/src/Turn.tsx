import React from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {LogoFills, Stage} from './Stage';

// A flat plane turning in perspective. For visible thickness and real reflections use the Blender script.
export const Turn: React.FC<{seconds?: number}> = ({seconds = 1.4}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const angle = interpolate(frame / fps, [0, seconds], [-80, 0], {
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const light = Math.cos((angle * Math.PI) / 180);
  return (
    <Stage
      style={
        angle === 0
          ? undefined
          : {transform: `perspective(1800px) rotateY(${angle}deg)`, filter: `brightness(${0.35 + 0.65 * light})`}
      }
    >
      <LogoFills />
    </Stage>
  );
};

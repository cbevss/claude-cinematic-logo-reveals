import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {brand} from './brand';
import {DrawOnContent} from './DrawOn';
import {Sweep} from './LightSweep';
import {schedule} from './schedule';
import {logoBox, Stage} from './Stage';

// Build (draw-on), hit (fill completes), settle (0.5 s: one light pass and the line), hold (nothing moves).
export const Sting: React.FC<{line: string}> = ({line}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const hit = schedule.fillEnd;
  const box = logoBox(width, height);
  const lineOpacity = interpolate(frame / fps, [hit + 0.1, hit + 0.45], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill>
      <Stage>
        <DrawOnContent />
        <Sweep start={hit} seconds={0.5} />
      </Stage>
      <div
        style={{
          position: 'absolute',
          top: box.top + box.height + box.width * 0.045,
          width: '100%',
          textAlign: 'center',
          color: brand.ink,
          opacity: lineOpacity,
          fontFamily: 'Helvetica, Arial, sans-serif',
          fontSize: box.width * 0.045,
          letterSpacing: '0.12em',
        }}
      >
        {line}
      </div>
    </AbsoluteFill>
  );
};

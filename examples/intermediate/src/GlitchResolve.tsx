import React from 'react';
import {random, useCurrentFrame, useVideoConfig} from 'remotion';
import {schedule} from './schedule';
import {LogoFills, Stage} from './Stage';

// Horizontal slices that settle. Only the artwork moves, the background never flashes,
// and the offsets reach exactly zero on the resolve frame.
export const GlitchResolve: React.FC<{resolve?: number; slices?: number}> = ({resolve = 1.0, slices = 14}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const [x, y, w, h] = schedule.viewBox;
  const end = Math.round(resolve * fps);
  if (frame >= end) {
    return (
      <Stage>
        <LogoFills />
      </Stage>
    );
  }
  const energy = (1 - frame / end) ** 2;
  // New offsets every second frame: every frame reads as noise, every third as stutter.
  const step = Math.floor(frame / 2);
  return (
    <Stage>
      {Array.from({length: slices}, (_, i) => {
        const shift = (random(`shift-${step}-${i}`) - 0.5) * w * 0.14 * energy;
        const split = w * 0.012 * energy;
        const shown = random(`show-${step}-${i}`) > energy * 0.45;
        const id = `slice-${i}`;
        return (
          <React.Fragment key={id}>
            <clipPath id={id}>
              <rect x={x - w} y={y + (h * i) / slices} width={w * 3} height={h / slices + 0.3} />
            </clipPath>
            {shown ? (
              <g clipPath={`url(#${id})`} transform={`translate(${shift} 0)`}>
                <g transform={`translate(${-split} 0)`} opacity={0.6} style={{filter: 'sepia(1) saturate(6) hue-rotate(140deg)'}}>
                  <LogoFills />
                </g>
                <g transform={`translate(${split} 0)`} opacity={0.6} style={{filter: 'sepia(1) saturate(6) hue-rotate(-50deg)'}}>
                  <LogoFills />
                </g>
                <LogoFills opacity={1 - energy * 0.3} />
              </g>
            ) : null}
          </React.Fragment>
        );
      })}
    </Stage>
  );
};

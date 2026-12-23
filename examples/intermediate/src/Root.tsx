import React from 'react';
import {Composition} from 'remotion';
import {Assemble} from './Assemble';
import {DrawOn} from './DrawOn';
import {GlitchResolve} from './GlitchResolve';
import {LightSweep} from './LightSweep';
import {Sting} from './Sting';
import {Turn} from './Turn';

const size = {width: 960, height: 540, fps: 30};

export const Root: React.FC = () => (
  <>
    <Composition id="DrawOn" component={DrawOn} durationInFrames={90} {...size} />
    <Composition id="LightSweep" component={LightSweep} durationInFrames={75} {...size} />
    <Composition id="Assemble" component={Assemble} durationInFrames={75} {...size} />
    <Composition id="Turn" component={Turn} durationInFrames={72} {...size} />
    <Composition id="GlitchResolve" component={GlitchResolve} durationInFrames={60} {...size} />
    <Composition id="Sting" component={Sting} durationInFrames={150} {...size} defaultProps={{line: 'QUIET ROUTES'}} />
  </>
);

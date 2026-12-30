import React from 'react';
import {Composition} from 'remotion';
import {Motion, MotionProps} from './Motion';

export const MotionRoot: React.FC = () => (
  <Composition
    id="Motion"
    component={Motion as unknown as React.FC<Record<string, unknown>>}
    durationInFrames={60}
    fps={30}
    width={1920}
    height={1080}
    defaultProps={{} as Record<string, unknown>}
    calculateMetadata={({props}) => {
      const p = props as unknown as MotionProps;
      return {durationInFrames: p.frames || 60, fps: p.fps || 30, width: p.w || 1920, height: p.h || 1080};
    }}
  />
);

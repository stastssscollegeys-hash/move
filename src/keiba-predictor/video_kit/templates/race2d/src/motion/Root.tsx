import React from 'react';
import {Composition} from 'remotion';
import {Motion, MotionShort, MotionProps} from './Motion';
import {ShortFocus} from './ShortFocus';

const meta = ({props}: {props: Record<string, unknown>}) => {
  const p = props as unknown as MotionProps;
  return {durationInFrames: p.frames || 60, fps: p.fps || 30, width: p.w || 1920, height: p.h || 1080};
};
export const MotionRoot: React.FC = () => (
  <>
  <Composition id="ShortFocus" component={ShortFocus as unknown as React.FC<Record<string, unknown>>} durationInFrames={60} fps={30} width={1080} height={1920} defaultProps={{} as Record<string, unknown>} calculateMetadata={meta} />
  <Composition id="MotionShort" component={MotionShort as unknown as React.FC<Record<string, unknown>>} durationInFrames={60} fps={30} width={1080} height={1920} defaultProps={{} as Record<string, unknown>} calculateMetadata={meta} />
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
  </>
);

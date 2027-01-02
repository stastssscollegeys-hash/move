// 1本目のサムネ（1280x720）。本編と同じ部品で組む
//   npx remotion still src/thumb.tsx Thumb out/thumb_A.png --props='{"v":"A"}' --public-dir=ep01/public
import React from 'react';
import {AbsoluteFill, Composition, registerRoot} from 'remotion';
import {C, FONT, Okami, PaperDefs, PaperOverlay, You} from './parts';
import {Shokudo} from './shokudo';

const Tx = (p: React.SVGProps<SVGTextElement> & {children: React.ReactNode}) => <text fontFamily={FONT} fontWeight={900} textAnchor="middle" paintOrder="stroke" strokeLinejoin="round" {...p} />;

const Thumb: React.FC<{v: string}> = ({v}) => (
  <AbsoluteFill style={{backgroundColor: C.paper}}>
    <svg viewBox="0 0 1920 1080" width={1280} height={720}>
      <PaperDefs />
      {v === 'B' ? (
        <g>
          <rect width="1920" height="1080" fill={C.enji} />
          {Array.from({length: 18}).map((_, i) => <path key={i} d={`M960,620 L${960 + Math.cos((i * 20) * Math.PI / 180) * 2200},${620 + Math.sin((i * 20) * Math.PI / 180) * 2200} L${960 + Math.cos((i * 20 + 10) * Math.PI / 180) * 2200},${620 + Math.sin((i * 20 + 10) * Math.PI / 180) * 2200} Z`} fill={C.karashi} opacity={0.35} />)}
        </g>
      ) : (
        <g><g transform="translate(-200,-60) scale(1.2)"><Shokudo tv={0} t={0} /></g><rect width="1920" height="1080" fill="#1a1208" opacity={0.28} /></g>
      )}
      {/* 人物 */}
      <You x={470} y={1290} s={2.3} arm={-50} mouth="wavy" sweat={1} look={1} />
      <Okami x={1500} y={1130} s={2.2} cross={false} hold={1} mouth="open" brow={1} look={-1} />
      {/* お札（大きく） */}
      {/* 吹き出し */}
      <g transform="translate(1180,250)">
        <path d="M-330,0 Q-330,-120 0,-120 Q330,-120 330,0 Q330,120 90,120 L150,210 L20,120 Q-330,120 -330,0 Z" fill={C.white} stroke={C.line} strokeWidth={12} strokeLinejoin="round" />
        <Tx x={0} y={42} fontSize={120} fill={C.line}>これ、誰？</Tx>
      </g>
      {/* 見出し */}
      <g transform="rotate(-3 480 170)">
        <Tx x={490} y={150} fontSize={112} fill={C.white} stroke={C.line} strokeWidth={30}>記憶を持ったまま</Tx>
        <Tx x={490} y={330} fontSize={190} fill={C.karashi} stroke={C.line} strokeWidth={36}>1985年</Tx>
      </g>
      {/* 帯 */}
      <rect x={0} y={900} width={1920} height={180} fill={C.line} />
      <rect x={0} y={892} width={1920} height={12} fill={C.karashi} />
      <Tx x={960} y={1028} fontSize={112} fill={C.white}>1億円、<tspan fill={C.karashi}>つくれるか？</tspan></Tx>
      <PaperOverlay />
    </svg>
  </AbsoluteFill>
);

registerRoot(() => <Composition id="Thumb" component={Thumb as React.FC<any>} width={1280} height={720} fps={30} durationInFrames={1} defaultProps={{v: 'A'}} />);

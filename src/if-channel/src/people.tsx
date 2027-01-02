// 通行人・コンテナのカラオケ店・空き地（章4以降で共通に使う部品）
import React from 'react';
import {C} from './parts';
import {T} from './kit';

// 通行人・客（白く丸い顔の単純な人）
export const Person: React.FC<{x: number; y: number; s?: number; c?: string; hair?: number; bob?: number; mouth?: 'smile' | 'o' | 'flat'; flip?: boolean}> = ({x, y, s = 1, c = C.blue, hair = 0, bob = 0, mouth = 'smile', flip}) => (
  <g transform={`translate(${x},${y - Math.abs(Math.sin(bob)) * 10}) scale(${flip ? -s : s},${s})`}>
    <path d="M-52,0 Q-60,-120 -34,-150 L34,-150 Q60,-120 52,0 Z" fill={c} stroke={C.line} strokeWidth={6} strokeLinejoin="round" />
    <circle cx={0} cy={-200} r={62} fill={C.skin} stroke={C.line} strokeWidth={6} />
    {hair === 0 && <path d="M-62,-206 Q-64,-270 0,-266 Q64,-270 62,-206 Q30,-236 0,-232 Q-30,-236 -62,-206 Z" fill={C.line} />}
    {hair === 1 && <path d="M-64,-196 Q-76,-280 0,-272 Q76,-280 64,-196 L64,-150 Q50,-200 40,-226 Q0,-240 -40,-226 Q-50,-200 -64,-150 Z" fill="#3a2a22" />}
    {hair === 2 && <path d="M-60,-214 Q-40,-262 0,-262 Q40,-262 60,-214" fill="none" stroke={C.line} strokeWidth={10} strokeLinecap="round" />}
    {hair === 3 && <g><path d="M-62,-206 Q-64,-270 0,-266 Q64,-270 62,-206 Q30,-240 0,-236 Q-30,-240 -62,-206 Z" fill="#3a2a22" /><rect x={-66} y={-232} width={132} height={16} fill={C.enji} /></g>}
    <circle cx={-20} cy={-198} r={6} fill={C.line} /><circle cx={22} cy={-198} r={6} fill={C.line} />
    {mouth === 'smile' && <path d="M-14,-176 q14,12 30,0" fill="none" stroke={C.line} strokeWidth={5} strokeLinecap="round" />}
    {mouth === 'o' && <ellipse cx={2} cy={-172} rx={9} ry={11} fill={C.enji} stroke={C.line} strokeWidth={4} />}
    {mouth === 'flat' && <path d="M-12,-174 h26" stroke={C.line} strokeWidth={5} strokeLinecap="round" />}
    <circle cx={-38} cy={-180} r={9} fill="#f0a08c" opacity={0.5} /><circle cx={40} cy={-180} r={9} fill="#f0a08c" opacity={0.5} />
  </g>
);
// 貨物コンテナのカラオケ店
export const Container: React.FC<{x: number; y: number; s?: number; c?: string; sign?: string; lit?: number; note?: number}> = ({x, y, s = 1, c = '#3f7a78', sign = 'カラオケ', lit = 0, note = -1}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <rect x={-300} y={-260} width={600} height={260} fill={c} stroke={C.line} strokeWidth={8} />
    {Array.from({length: 13}).map((_, i) => <line key={i} x1={-270 + i * 45} y1={-250} x2={-270 + i * 45} y2={-10} stroke={C.line} strokeWidth={4} opacity={0.3} />)}
    <rect x={-70} y={-200} width={130} height={200} fill={lit > 0 ? '#f6d67a' : '#2a3a3a'} stroke={C.line} strokeWidth={7} />
    <circle cx={40} cy={-100} r={8} fill={C.line} />
    <rect x={120} y={-190} width={130} height={90} fill={lit > 0 ? '#f6d67a' : '#2a3a3a'} stroke={C.line} strokeWidth={7} />
    <rect x={-250} y={-350} width={500} height={84} rx={10} fill={C.enji} stroke={C.line} strokeWidth={8} />
    <T x={0} y={-288} fontSize={62} fill={C.cream}>{sign}</T>
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <circle key={i} cx={-228 + i * 76} cy={-356} r={11} fill={lit > 0 && Math.floor(lit / 6 + i) % 2 ? C.karashi : C.cream} stroke={C.line} strokeWidth={4} />)}
    {note >= 0 && [0, 1, 2].map((i) => { const p = ((note + i * 20) % 60) / 60; return <T key={i} x={150 + i * 60 + p * 40} y={-220 - p * 200} fontSize={70} fill={C.karashi} stroke={C.line} strokeWidth={8} paintOrder="stroke" opacity={1 - p}>♪</T>; })}
  </g>
);
// 街はずれの空き地
export const Lot: React.FC<{f: number; night?: boolean; children?: React.ReactNode}> = ({f, night, children}) => (
  <g>
    <rect width="1920" height="1080" fill={night ? '#2a3550' : '#bfe0ea'} />
    {!night && <circle cx={1600} cy={200} r={80} fill="#f6d67a" />}
    {[0, 1, 2].map((i) => <g key={i} transform={`translate(${(300 + i * 640 + f * 0.3) % 2300 - 200},${170 + i * 60})`} opacity={night ? 0.25 : 0.9}><ellipse rx={140} ry={40} fill={C.white} /><ellipse cx={-70} cy={14} rx={90} ry={30} fill={C.white} /></g>)}
    {/* 遠くの町並み */}
    {Array.from({length: 14}).map((_, i) => <rect key={i} x={i * 140 - 10} y={560 - [120, 80, 170, 60, 140, 100, 190][i % 7]} width={132} height={300} fill={night ? '#1d2538' : '#9fb7c4'} stroke={C.line} strokeWidth={4} />)}
    {/* 電柱 */}
    <g><rect x={160} y={250} width={22} height={560} fill={C.woodD} stroke={C.line} strokeWidth={5} /><rect x={90} y={300} width={160} height={14} fill={C.woodD} stroke={C.line} strokeWidth={4} /><path d="M170,310 Q900,420 1920,330" fill="none" stroke={C.line} strokeWidth={4} /></g>
    <rect y={760} width="1920" height="320" fill={night ? '#3f4a3a' : '#a9c98a'} />
    <rect y={752} width="1920" height={14} fill={C.line} opacity={0.5} />
    {Array.from({length: 20}).map((_, i) => <path key={i} d={`M${60 + i * 97},${820 + (i % 3) * 70} l8,-26 l8,26 l8,-20`} fill="none" stroke={C.green} strokeWidth={6} strokeLinecap="round" />)}
    {children}
  </g>
);

// 土地・銀行員・夜の街（章7〜9で共通に使う部品）
import React from 'react';
import {C} from './parts';
import {T} from './kit';

// 銀行員（背広・七三分け・めがね）。box=菓子折りを持つ
export const Banker: React.FC<{x: number; y: number; s?: number; box?: boolean; bow?: number; cold?: boolean; flip?: boolean}> = ({x, y, s = 1, box, bow = 0, cold, flip}) => (
  <g transform={`translate(${x},${y}) scale(${flip ? -s : s},${s}) rotate(${bow * 14} 0 -60)`}>
    <path d="M-150,0 Q-160,-190 -80,-215 L80,-215 Q160,-190 150,0 Z" fill="#3a4a66" stroke={C.line} strokeWidth={7} strokeLinejoin="round" />
    <path d="M-30,-215 L0,-150 L30,-215 Z" fill={C.white} stroke={C.line} strokeWidth={6} strokeLinejoin="round" />
    <path d="M-10,-190 L10,-190 L16,-110 L0,-90 L-16,-110 Z" fill={cold ? '#5b6470' : C.enji} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    <circle cx={0} cy={-300} r={100} fill={C.skin} stroke={C.line} strokeWidth={7} />
    <path d="M-100,-310 Q-104,-410 0,-404 Q104,-410 100,-310 Q60,-372 -20,-366 Q-70,-360 -100,-310 Z" fill={C.line} />
    <rect x={-66} y={-318} width={52} height={36} rx={8} fill="none" stroke={C.line} strokeWidth={6} /><rect x={14} y={-318} width={52} height={36} rx={8} fill="none" stroke={C.line} strokeWidth={6} /><line x1={-14} y1={-300} x2={14} y2={-300} stroke={C.line} strokeWidth={6} />
    <circle cx={-40} cy={-300} r={7} fill={C.line} /><circle cx={40} cy={-300} r={7} fill={C.line} />
    {cold ? <path d="M-24,-250 h48" stroke={C.line} strokeWidth={6} strokeLinecap="round" /> : <path d="M-30,-256 q30,26 60,0" fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />}
    {!cold && <g><circle cx={-66} cy={-268} r={13} fill="#f0a08c" opacity={0.5} /><circle cx={66} cy={-268} r={13} fill="#f0a08c" opacity={0.5} /></g>}
    {box && <g transform="translate(150,-120)"><rect x={-90} y={-50} width={180} height={100} fill="#c9a3c9" stroke={C.line} strokeWidth={7} /><line x1={0} y1={-50} x2={0} y2={50} stroke={C.karashi} strokeWidth={12} /><line x1={-90} y1={0} x2={90} y2={0} stroke={C.karashi} strokeWidth={12} /><g transform={`translate(0,-66) scale(${flip ? -1 : 1},1)`}><T x={0} y={0} fontSize={34} fill={C.line}>菓子折り</T></g><circle cx={-100} cy={40} r={24} fill={C.skin} stroke={C.line} strokeWidth={6} /></g>}
  </g>
);
// 空き地1区画。flag=旗の文字、up=値札の高さ（0〜1）
export const Plot: React.FC<{x: number; y: number; w?: number; flag?: string; flagC?: string; price?: string; up?: number; fade?: number}> = ({x, y, w = 300, flag, flagC = C.enji, price, up = 0, fade = 1}) => (
  <g transform={`translate(${x},${y})`} opacity={fade}>
    <path d={`M${-w / 2},0 L${-w / 2 + 50},-90 L${w / 2 + 50},-90 L${w / 2},0 Z`} fill="#c9b07a" stroke={C.line} strokeWidth={7} strokeLinejoin="round" />
    {[0, 1, 2].map((i) => <path key={i} d={`M${-w / 2 + 60 + i * 80},-30 l8,-22 l8,22`} fill="none" stroke={C.green} strokeWidth={6} strokeLinecap="round" />)}
    {flag && <g transform="translate(20,-60)"><rect x={-5} y={-170} width={10} height={170} fill={C.woodD} stroke={C.line} strokeWidth={4} /><path d="M5,-170 h150 l-26,36 l26,36 h-150 Z" fill={flagC} stroke={C.line} strokeWidth={6} strokeLinejoin="round" /><T x={72} y={-120} fontSize={38} fill={C.cream}>{flag}</T></g>}
    {price && <g transform={`translate(${-w / 2 + 70},${-150 - up * 240})`}><line x1={0} y1={30} x2={0} y2={60 + up * 240} stroke={C.line} strokeWidth={5} strokeDasharray="10 8" /><rect x={-110} y={-36} width={220} height={72} rx={12} fill={C.karashi} stroke={C.line} strokeWidth={6} /><T x={0} y={16} fontSize={44} fill={C.line}>{price}</T></g>}
  </g>
);
// 夜の繁華街（ネオンは文字なしの色の板＝実在の看板にしない）
export const NightCity: React.FC<{f: number; dark?: number; children?: React.ReactNode}> = ({f, dark = 0, children}) => (
  <g>
    <rect width="1920" height="1080" fill="#1a1f3a" />
    {Array.from({length: 40}).map((_, i) => <circle key={i} cx={(i * 197) % 1920} cy={(i * 83) % 380} r={2 + (i % 3)} fill={C.cream} opacity={0.4 + 0.4 * Math.sin(f / 9 + i)} />)}
    {Array.from({length: 12}).map((_, i) => {
      const h = [420, 560, 380, 640, 470, 600, 350, 520][i % 8], x = i * 164 - 20;
      return (
        <g key={i}>
          <rect x={x} y={900 - h} width={156} height={h} fill="#2a3358" stroke={C.line} strokeWidth={6} />
          {Array.from({length: Math.floor(h / 70)}).map((__, r) => [0, 1, 2].map((c) => <rect key={`${r}-${c}`} x={x + 18 + c * 44} y={920 - h + r * 70} width={30} height={40} fill={(r * 3 + c + i) % 4 === 0 || dark > 0.5 && (r + c + i) % 2 === 0 ? '#1a1f3a' : '#f6d67a'} opacity={1 - dark * 0.5} />))}
          <rect x={x + 18} y={850 - h} width={120} height={44} rx={8} fill={[C.enji, '#e58f7a', '#3fa7a0', C.karashi, '#c96a8f'][i % 5]} stroke={C.line} strokeWidth={5} opacity={(0.6 + 0.4 * Math.sin(f / 5 + i * 2)) * (1 - dark * 0.8)} />
        </g>
      );
    })}
    <rect y={900} width="1920" height={180} fill="#14182c" />
    {[0, 1, 2, 3, 4, 5].map((i) => <rect key={i} x={((i * 360 + f * 6) % 2300) - 200} y={980} width={150} height={12} fill={C.karashi} opacity={0.7} />)}
    {children}
  </g>
);

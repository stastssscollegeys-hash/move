// 折れ線・株価ボードなど、数字を見せる部品
import React from 'react';
import {C} from './parts';
import {T} from './kit';

// pts: [x(0〜1), 値]。k: 0〜1 でどこまで描くか
export const Graph: React.FC<{x: number; y: number; w: number; h: number; pts: number[][]; k: number; min: number; max: number; color?: string; bg?: string; labels?: [number, string][]}> = ({x, y, w, h, pts, k, min, max, color = C.enji, bg = C.cream, labels = []}) => {
  const X = (t: number) => x + 60 + t * (w - 120), Y = (v: number) => y + h - 60 - ((v - min) / (max - min)) * (h - 120);
  const val = (t: number) => { for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) { const [a, va] = pts[i - 1], [b, vb] = pts[i]; return va + ((t - a) / (b - a)) * (vb - va); } return pts[pts.length - 1][1]; };
  const shown = pts.filter(([t]) => t <= k);
  const v = val(k);
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} rx={20} fill={bg} stroke={C.line} strokeWidth={8} />
      <path d={`M${x + 60},${y + 40} V${y + h - 60} H${x + w - 40}`} fill="none" stroke={C.line} strokeWidth={6} />
      <polyline points={[...shown.map(([t, vv]) => `${X(t)},${Y(vv)}`), `${X(k)},${Y(v)}`].join(' ')} fill="none" stroke={color} strokeWidth={14} strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={X(k)} cy={Y(v)} r={18} fill={C.karashi} stroke={C.line} strokeWidth={6} />
      {labels.map(([t, s], i) => <T key={i} x={X(t)} y={y + h - 14} fontSize={34} fill={C.line}>{s}</T>)}
    </g>
  );
};
export const graphVal = (pts: number[][], t: number) => { for (let i = 1; i < pts.length; i++) if (t <= pts[i][0]) { const [a, va] = pts[i - 1], [b, vb] = pts[i]; return va + ((t - a) / (b - a)) * (vb - va); } return pts[pts.length - 1][1]; };

// 株価ボード（銘柄名は出さない。上げ下げの印だけ）
export const Board: React.FC<{f: number; down?: boolean; title?: string}> = ({f, down = true, title = '株価'}) => (
  <g>
    <rect width="1920" height="1080" fill="#1d2538" />
    <rect x={80} y={60} width={1760} height={120} fill="#0f1524" stroke={C.line} strokeWidth={8} />
    <T x={960} y={146} fontSize={80} fill={C.karashi}>{title}</T>
    {Array.from({length: 40}).map((_, i) => {
      const cx = 170 + (i % 8) * 226, cy = 280 + Math.floor(i / 8) * 130;
      const on = Math.floor(f / 5 + i * 1.7) % 6 !== 0;
      return (
        <g key={i} transform={`translate(${cx},${cy})`}>
          <rect x={-100} y={-50} width={200} height={100} fill="#0f1524" stroke={C.line} strokeWidth={5} />
          <path d={down ? 'M-70,-22 h50 l-25,44 Z' : 'M-70,22 h50 l-25,-44 Z'} fill={down ? '#3f8fe0' : '#e0503f'} opacity={on ? 1 : 0.3} />
          <rect x={-6} y={-10} width={90} height={20} fill={down ? '#3f8fe0' : '#e0503f'} opacity={on ? 0.9 : 0.3} />
        </g>
      );
    })}
  </g>
);
// 札束の袋
export const Bag: React.FC<{x: number; y: number; s?: number; label?: string}> = ({x, y, s = 1, label}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <path d="M-40,-150 q40,-30 80,0 l-14,40 h-52 Z" fill="#c9a06a" stroke={C.line} strokeWidth={7} strokeLinejoin="round" />
    <path d="M-30,-110 h60 q120,90 90,190 q-20,40 -120,40 q-100,0 -120,-40 q-30,-100 90,-190 Z" fill="#c9a06a" stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
    <rect x={-34} y={-118} width={68} height={16} rx={6} fill={C.enji} stroke={C.line} strokeWidth={5} />
    <T x={0} y={40} fontSize={90} fill={C.line}>円</T>
    {label && <T x={0} y={190} fontSize={56} fill={C.white} stroke={C.line} strokeWidth={10} paintOrder="stroke">{label}</T>}
  </g>
);

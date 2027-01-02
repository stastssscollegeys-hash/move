// 人物と小物の部品（すべてSVG。絵の生成に頼らないので、同じ人物を何カットでも同じ顔で出せる）
import React from 'react';
import {staticFile} from 'remotion';

export const C = {
  line: '#2b2118', cream: '#f3e6c8', paper: '#efe0bd', enji: '#8c2f39', karashi: '#d9a441',
  green: '#2f5d50', wood: '#b07a4a', woodD: '#8a5a32', skin: '#fdf6e6', skinO: '#fdf6e6',
  grey: '#8f959b', greyD: '#6d7379', white: '#fbf7ec', blue: '#3c5a78',
};
const ST = {stroke: C.line, strokeWidth: 7, strokeLinejoin: 'round' as const, strokeLinecap: 'round' as const};
export const FONT = '"Noto Sans JP","BIZ UDGothic","Yu Gothic",sans-serif';

// 紙のざらつき（画面全体に1回重ねる）
export const PaperDefs: React.FC = () => (
  <defs>
    <filter id="paper" x="0" y="0" width="100%" height="100%">
      <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves={2} seed={7} result="n" />
      <feColorMatrix in="n" type="matrix" values="0 0 0 0 0.2  0 0 0 0 0.13  0 0 0 0 0.08  0 0 0 0.22 0" />
    </filter>
    <pattern id="woodgrain" width="240" height="40" patternUnits="userSpaceOnUse">
      <rect width="240" height="40" fill={C.wood} />
      <path d="M0 12 Q60 4 120 12 T240 12 M0 30 Q60 24 120 30 T240 30" stroke={C.woodD} strokeWidth="3" fill="none" opacity="0.55" />
    </pattern>
    <pattern id="hatch" width="14" height="14" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
      <line x1="0" y1="0" x2="0" y2="14" stroke={C.line} strokeWidth="2.2" opacity="0.28" />
    </pattern>
  </defs>
);
export const PaperOverlay: React.FC = () => <image href={staticFile('paper.png')} width="1920" height="1080" preserveAspectRatio="none" />;

// 1万円札（漫画的に簡略。実物の写しではない）
export const Note: React.FC<{w?: number}> = ({w = 260}) => {
  const h = w * 0.46;
  return (
    <g>
      <rect x={-w / 2} y={-h / 2} width={w} height={h} rx={6} fill="#e7e0c3" {...ST} strokeWidth={5} />
      <rect x={-w / 2 + 10} y={-h / 2 + 10} width={w - 20} height={h - 20} rx={3} fill="none" stroke="#7c8a5a" strokeWidth={2.5} />
      <ellipse cx={w * 0.22} cy={0} rx={h * 0.3} ry={h * 0.36} fill="#d3cba6" stroke="#6c7750" strokeWidth={2.5} />
      <circle cx={w * 0.22} cy={-h * 0.08} r={h * 0.13} fill="#6c7750" />
      <path d={`M${w * 0.22 - h * 0.22} ${h * 0.3} Q${w * 0.22} ${h * 0.02} ${w * 0.22 + h * 0.22} ${h * 0.3} Z`} fill="#6c7750" />
      <text x={-w * 0.2} y={h * 0.14} fontFamily={FONT} fontWeight={900} fontSize={h * 0.34} fill="#56613f" textAnchor="middle">壱万円</text>
      <circle cx={-w * 0.02} cy={-h * 0.18} r={h * 0.09} fill="none" stroke="#a9744a" strokeWidth={2.5} />
    </g>
  );
};

// 主人公「あなた」: 平均的で少し頼りない。眠そうな目・ぼさっとした髪・グレーのパーカー
export const You: React.FC<{x: number; y: number; s?: number; arm?: number; note?: boolean; sweat?: number; slump?: number; mouth?: 'smile' | 'wavy' | 'o'; look?: number; flip?: boolean}> = ({x, y, s = 1, arm = 10, note = false, sweat = 0, slump = 0, mouth = 'wavy', look = 0, flip = false}) => (
  <g transform={`translate(${x},${y}) scale(${flip ? -s : s},${s}) rotate(${slump * 6})`}>
    {/* 左うで */}
    <path d="M-78,-150 Q-120,-90 -104,-10" fill="none" stroke={C.line} strokeWidth={54} strokeLinecap="round" />
    <path d="M-78,-150 Q-120,-90 -104,-10" fill="none" stroke={C.grey} strokeWidth={42} strokeLinecap="round" />
    {/* 胴 */}
    <path d="M-96,10 Q-112,-150 -62,-196 L62,-196 Q112,-150 96,10 Z" fill={C.grey} {...ST} />
    <path d="M-96,10 Q-112,-150 -62,-196 L62,-196 Q112,-150 96,10 Z" fill="url(#hatch)" opacity={0.5} />
    <path d="M-30,-196 Q0,-150 30,-196" fill={C.greyD} {...ST} strokeWidth={5} />
    <path d="M-10,-165 L-14,-100 M10,-165 L14,-100" stroke={C.white} strokeWidth={5} strokeLinecap="round" />
    <rect x={-44} y={-70} width={88} height={44} rx={10} fill={C.greyD} {...ST} strokeWidth={5} />
    {/* 頭 */}
    <g transform={`translate(0,${slump * 14}) rotate(${slump * 8 + look * 4})`}>
      <rect x={-20} y={-226} width={40} height={40} fill={C.skin} {...ST} strokeWidth={5} />
      <circle cx={0} cy={-296} r={100} fill={C.skin} {...ST} />
      <path d="M-100,-304 Q-112,-408 -34,-402 Q-16,-428 16,-404 Q50,-426 66,-396 Q122,-380 100,-300 Q84,-350 44,-356 Q22,-340 -2,-358 Q-34,-338 -60,-354 Q-88,-342 -100,-304 Z" fill={C.line} />
      <path d="M60,-398 L82,-428 M22,-408 L28,-440" stroke={C.line} strokeWidth={7} strokeLinecap="round" />
      {/* 眠そうな目 */}
      <g transform={`translate(${look * 6},0)`}>
        <ellipse cx={-32 + look * 4} cy={-282} rx={8} ry={10} fill={C.line} />
        <ellipse cx={34 + look * 4} cy={-282} rx={8} ry={10} fill={C.line} />
        <path d="M-48,-294 L-16,-292 M18,-292 L50,-294" stroke={C.line} strokeWidth={6} strokeLinecap="round" />
        <path d={`M-52,${-312 + sweat * 4} L-16,${-322 - sweat * 6} M16,${-322 - sweat * 6} L54,${-312 + sweat * 4}`} stroke={C.line} strokeWidth={6} strokeLinecap="round" />
      </g>
      <circle cx={-62} cy={-250} r={15} fill="#f0a08c" opacity={0.55} />
      <circle cx={64} cy={-250} r={15} fill="#f0a08c" opacity={0.55} />
      {mouth === 'wavy' && <path d="M-24,-236 Q-12,-246 0,-236 T24,-238" fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />}
      {mouth === 'smile' && <path d="M-24,-242 Q0,-220 26,-244" fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />}
      {mouth === 'o' && <ellipse cx={2} cy={-236} rx={11} ry={14} fill={C.enji} stroke={C.line} strokeWidth={5} />}
      {/* 汗 */}
      {sweat > 0 && (
        <g opacity={Math.min(1, sweat * 2)}>
          <path d={`M78,${-350 + sweat * 50} q-12,22 0,30 q12,-8 0,-30 Z`} fill="#9fd0e6" stroke={C.line} strokeWidth={4} />
          <path d={`M-92,${-330 + sweat * 36} q-10,18 0,25 q10,-7 0,-25 Z`} fill="#9fd0e6" stroke={C.line} strokeWidth={4} />
        </g>
      )}
    </g>
    {/* 右うで（肩を軸に回る） */}
    <g transform={`translate(74,-156) rotate(${-arm})`}>
      <path d="M0,0 L150,0" stroke={C.line} strokeWidth={54} strokeLinecap="round" />
      <path d="M0,0 L150,0" stroke={C.grey} strokeWidth={42} strokeLinecap="round" />
      <circle cx={166} cy={0} r={26} fill={C.skin} {...ST} strokeWidth={5} />
      {note && <g transform="translate(236,-8) rotate(8)"><Note w={170} /></g>}
    </g>
  </g>
);

// おかみ: 50代・かっぽう着・パーマ。あきれつつ面白がっている
export const Okami: React.FC<{x: number; y: number; s?: number; cross?: boolean; brow?: number; hold?: number; mouth?: 'flat' | 'smirk' | 'open'; look?: number}> = ({x, y, s = 1, cross = true, brow = 0, hold = -1, mouth = 'smirk', look = 0}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <path d="M-120,10 Q-130,-160 -70,-200 L70,-200 Q130,-160 120,10 Z" fill={C.white} {...ST} />
    <path d="M-34,-200 L0,-150 L34,-200" fill={C.enji} {...ST} strokeWidth={5} />
    <path d="M-120,-40 L120,-40" stroke={C.line} strokeWidth={4} opacity={0.35} />
    <g transform={`rotate(${look * 3})`}>
      <rect x={-22} y={-232} width={44} height={42} fill={C.skinO} {...ST} strokeWidth={5} />
      {[[-84, -362], [-36, -402], [26, -406], [80, -370], [104, -316], [-108, -316]].map(([cx, cy], i) => <circle key={i} cx={cx} cy={cy} r={40} fill="#3a2a22" {...ST} strokeWidth={6} />)}
      <circle cx={0} cy={-300} r={98} fill={C.skinO} {...ST} />
      <path d="M-96,-316 Q-70,-388 0,-382 Q70,-388 96,-316 Q46,-356 0,-350 Q-46,-356 -96,-316 Z" fill="#3a2a22" />
      <g transform={`translate(${look * 7},0)`}>
        <ellipse cx={-32} cy={-288} rx={8} ry={10} fill={C.line} />
        <ellipse cx={34} cy={-288} rx={8} ry={10} fill={C.line} />
        <path d={`M-48,${-316} L-14,${-312}`} stroke={C.line} strokeWidth={6} strokeLinecap="round" />
        <path d={`M14,${-314 - brow * 16} Q32,${-328 - brow * 20} 52,${-316 - brow * 12}`} fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />
        <path d="M-52,-280 q6,6 14,4 M40,-280 q8,4 14,-2" stroke={C.line} strokeWidth={3} opacity={0.5} fill="none" />
      </g>
      {mouth === 'smirk' && <path d="M-20,-244 Q6,-236 28,-254" fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />}
      {mouth === 'flat' && <path d="M-20,-244 L24,-246" fill="none" stroke={C.line} strokeWidth={6} strokeLinecap="round" />}
      {mouth === 'open' && <path d="M-18,-250 Q4,-224 26,-250 Z" fill={C.enji} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />}
      <circle cx={-56} cy={-262} r={12} fill="#e79a8a" opacity={0.5} />
      <circle cx={58} cy={-262} r={12} fill="#e79a8a" opacity={0.5} />
    </g>
    {cross && hold < 0 && (
      <g>
        <path d="M-104,-130 Q-40,-60 70,-84" fill="none" stroke={C.line} strokeWidth={58} strokeLinecap="round" />
        <path d="M-104,-130 Q-40,-60 70,-84" fill="none" stroke={C.white} strokeWidth={46} strokeLinecap="round" />
        <path d="M104,-130 Q40,-50 -70,-76" fill="none" stroke={C.line} strokeWidth={58} strokeLinecap="round" />
        <path d="M104,-130 Q40,-50 -70,-76" fill="none" stroke={C.white} strokeWidth={46} strokeLinecap="round" />
        <circle cx={-76} cy={-76} r={24} fill={C.skinO} {...ST} strokeWidth={5} />
      </g>
    )}
    {hold >= 0 && (
      <g transform={`translate(-84,-150) rotate(${-150 + hold * 40})`}>
        <path d="M0,0 L150,0" stroke={C.line} strokeWidth={58} strokeLinecap="round" />
        <path d="M0,0 L150,0" stroke={C.white} strokeWidth={46} strokeLinecap="round" />
        <circle cx={166} cy={0} r={26} fill={C.skinO} {...ST} strokeWidth={5} />
        <g transform="translate(200,10) rotate(150)"><Note w={190} /></g>
      </g>
    )}
  </g>
);

// 左上の「純資産」の札
export const NetWorth: React.FC<{value: string; sub?: string; pop?: number}> = ({value, sub, pop = 1}) => (
  <g transform={`translate(70,60) scale(${0.9 + 0.1 * pop})`}>
    <rect x={-8} y={-8} width={436} height={140} rx={18} fill={C.line} />
    <rect x={0} y={0} width={420} height={124} rx={14} fill={C.karashi} stroke={C.line} strokeWidth={5} />
    <rect x={14} y={42} width={392} height={70} rx={8} fill={C.cream} stroke={C.line} strokeWidth={4} />
    <text x={210} y={32} fontFamily={FONT} fontWeight={900} fontSize={26} fill={C.line} textAnchor="middle" letterSpacing={8}>純資産</text>
    <text x={210} y={value.length > 8 ? 92 : 96} fontFamily={FONT} fontWeight={900} fontSize={value.length > 8 ? 42 : 54} fill={C.enji} textAnchor="middle">{value}</text>
    {sub && (
      <g transform="translate(0,140)">
        <rect x={0} y={0} width={Math.max(420, sub.length * 31 + 40)} height={52} rx={8} fill={C.line} />
        <text x={Math.max(420, sub.length * 31 + 40) / 2} y={37} fontFamily={FONT} fontWeight={900} fontSize={30} fill={C.cream} textAnchor="middle">{sub}</text>
      </g>
    )}
  </g>
);

export const Bubble: React.FC<{x: number; y: number; text: string; s?: number; tail?: 'left' | 'right'}> = ({x, y, text, s = 1, tail = 'left'}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <path d={tail === 'left' ? 'M-60,70 L-110,150 L0,84 Z' : 'M60,70 L110,150 L0,84 Z'} fill={C.white} {...ST} />
    <ellipse cx={0} cy={0} rx={250} ry={96} fill={C.white} {...ST} />
    <path d={tail === 'left' ? 'M-56,72 L-96,136 L-6,84 Z' : 'M56,72 L96,136 L6,84 Z'} fill={C.white} />
    <text x={0} y={26} fontFamily={FONT} fontWeight={900} fontSize={76} fill={C.line} textAnchor="middle">{text}</text>
  </g>
);

export const Counter: React.FC<{y?: number}> = ({y = 760}) => (
  <g>
    <rect x={-20} y={y} width={1960} height={70} fill="url(#woodgrain)" stroke={C.line} strokeWidth={7} />
    <rect x={-20} y={y + 70} width={1960} height={320} fill={C.green} stroke={C.line} strokeWidth={7} />
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <rect key={i} x={40 + i * 280} y={y + 100} width={230} height={200} fill="none" stroke={C.line} strokeWidth={4} opacity={0.35} />)}
  </g>
);

// 食べ終わった定食
export const Teishoku: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x},${y})`}>
    <rect x={-150} y={-10} width={300} height={24} rx={6} fill={C.line} />
    <ellipse cx={-40} cy={-18} rx={96} ry={22} fill={C.white} stroke={C.line} strokeWidth={5} />
    <path d="M-90,-22 q20,-22 40,-4 q14,-18 34,0" fill="#9cc27a" stroke={C.line} strokeWidth={4} />
    <path d="M84,-44 q36,-30 72,0 v22 q-36,16 -72,0 Z" fill={C.enji} stroke={C.line} strokeWidth={5} />
    <path d="M60,-62 L150,-84" stroke={C.woodD} strokeWidth={7} strokeLinecap="round" />
    <path d="M62,-54 L152,-74" stroke={C.woodD} strokeWidth={7} strokeLinecap="round" />
  </g>
);

// 下の字幕（日本の動画はほぼ全部が語りを字幕で出している）
export const Sub: React.FC<{text: string}> = ({text}) => (
  <text x={960} y={1030} fontFamily={FONT} fontWeight={900} fontSize={58} fill={C.white} stroke={C.line} strokeWidth={14} paintOrder="stroke" strokeLinejoin="round" textAnchor="middle">{text}</text>
);

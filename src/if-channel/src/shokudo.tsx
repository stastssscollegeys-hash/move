// 定食屋の店内（奥の壁を小物で埋める。人物の頭は x=400〜730 と 1160〜1500 に来るので、読ませたい物はその間と外に置く）
import React from 'react';
import {C, FONT} from './parts';

const Bottle: React.FC<{x: number; y: number; c: string; label?: string; h?: number}> = ({x, y, c, label, h = 130}) => (
  <g transform={`translate(${x},${y})`}>
    <path d={`M-20,0 v${-h * 0.62} q0,-14 10,-22 v${-h * 0.2} h20 v${h * 0.2} q10,8 10,22 v${h * 0.62} Z`} fill={c} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    <rect x={-10} y={-h - 8} width={20} height={12} fill={C.karashi} stroke={C.line} strokeWidth={4} />
    <rect x={-16} y={-h * 0.56} width={32} height={h * 0.4} fill={C.white} stroke={C.line} strokeWidth={3} />
    {label && <text x={5} y={-h * 0.52} fontFamily={FONT} fontWeight={900} fontSize={17} fill={C.line} style={{writingMode: 'vertical-rl' as any}}>{label}</text>}
  </g>
);
const Jar: React.FC<{x: number; y: number; c: string}> = ({x, y, c}) => (
  <g transform={`translate(${x},${y})`}>
    <rect x={-30} y={-84} width={60} height={84} rx={10} fill="#dfe9e2" stroke={C.line} strokeWidth={5} />
    <rect x={-24} y={-52} width={48} height={46} rx={6} fill={c} />
    <rect x={-34} y={-100} width={68} height={20} rx={5} fill={C.enji} stroke={C.line} strokeWidth={5} />
  </g>
);
export const Neko: React.FC<{x: number; y: number; wave?: number; s?: number}> = ({x, y, wave = 0, s = 1}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <path d="M-44,0 Q-56,-70 -30,-84 L30,-84 Q56,-70 44,0 Z" fill={C.white} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    <path d="M-40,-118 L-46,-158 L-14,-138 Z M40,-118 L46,-158 L14,-138 Z" fill={C.white} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    <circle cx={0} cy={-108} r={44} fill={C.white} stroke={C.line} strokeWidth={5} />
    <path d="M-24,-112 q8,-10 16,0 M8,-112 q8,-10 16,0" fill="none" stroke={C.line} strokeWidth={4} strokeLinecap="round" />
    <path d="M-8,-96 q8,8 16,0" fill="none" stroke={C.line} strokeWidth={4} strokeLinecap="round" />
    <rect x={-30} y={-72} width={60} height={12} rx={6} fill={C.enji} stroke={C.line} strokeWidth={4} />
    <circle cx={0} cy={-56} r={10} fill={C.karashi} stroke={C.line} strokeWidth={4} />
    <ellipse cx={0} cy={-22} rx={20} ry={26} fill={C.karashi} stroke={C.line} strokeWidth={4} />
    <g transform={`translate(40,-92) rotate(${-20 + wave * 26})`}>
      <path d="M0,0 L0,-56" stroke={C.line} strokeWidth={26} strokeLinecap="round" />
      <path d="M0,0 L0,-56" stroke={C.white} strokeWidth={17} strokeLinecap="round" />
    </g>
  </g>
);

export const Shokudo: React.FC<{tv?: number; t?: number}> = ({tv = 0, t = 0}) => {
  const sec = (t / 30) * 6;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.paper} />
      {/* 腰板 */}
      <rect y="600" width="1920" height="480" fill="#d9c49a" />
      {Array.from({length: 25}).map((_, i) => <line key={i} x1={i * 80} y1={600} x2={i * 80} y2={1080} stroke={C.line} strokeWidth={3} opacity={0.18} />)}
      <rect y="592" width="1920" height="14" fill={C.woodD} stroke={C.line} strokeWidth={4} />
      {/* はり */}
      <rect y="0" width="1920" height="120" fill={C.green} />
      <rect y="112" width="1920" height="14" fill={C.line} />
      {/* 品書きの木札（はりの上） */}
      {['冷奴', '枝豆', 'もつ煮', '焼魚', '玉子焼', 'おしんこ', '肉じゃが', '湯どうふ'].map((n, i) => (
        <g key={i} transform={`translate(${560 + i * 112},20)`}>
          <rect width={96} height={72} rx={4} fill="#e8c98a" stroke={C.line} strokeWidth={4} />
          <text x={48} y={47} fontFamily={FONT} fontWeight={900} fontSize={n.length > 3 ? 22 : 28} fill={C.line} textAnchor="middle">{n}</text>
        </g>
      ))}
      {/* のれん */}
      {[0, 1, 2, 3].map((i) => <path key={i} d={`M${1490 + i * 100},126 h94 v150 q-47,26 -94,0 Z`} fill={C.enji} stroke={C.line} strokeWidth={6} />)}
      <text x={1690} y={236} fontFamily={FONT} fontWeight={900} fontSize={64} fill={C.cream} textAnchor="middle" letterSpacing={36}>めし処</text>
      {/* 壁時計 */}
      <g transform="translate(618,182)">
        <circle r={46} fill={C.woodD} stroke={C.line} strokeWidth={6} />
        <circle r={36} fill={C.white} stroke={C.line} strokeWidth={3} />
        {[0, 3, 6, 9].map((h) => <line key={h} x1={0} y1={-31} x2={0} y2={-24} stroke={C.line} strokeWidth={4} transform={`rotate(${h * 30})`} />)}
        <line x1={0} y1={0} x2={0} y2={-19} stroke={C.line} strokeWidth={5} strokeLinecap="round" transform="rotate(-30)" />
        <line x1={0} y1={0} x2={0} y2={-28} stroke={C.line} strokeWidth={4} strokeLinecap="round" transform="rotate(60)" />
        <line x1={0} y1={6} x2={0} y2={-30} stroke={C.enji} strokeWidth={2} transform={`rotate(${sec})`} />
      </g>
      {/* カレンダー */}
      <g transform="translate(742,150)">
        <rect width={132} height={200} fill={C.white} stroke={C.line} strokeWidth={5} />
        <rect width={132} height={50} fill={C.enji} stroke={C.line} strokeWidth={5} />
        <text x={66} y={36} fontFamily={FONT} fontWeight={900} fontSize={26} fill={C.cream} textAnchor="middle">昭和60年</text>
        <text x={66} y={140} fontFamily={FONT} fontWeight={900} fontSize={92} fill={C.enji} textAnchor="middle">1</text>
        <text x={66} y={184} fontFamily={FONT} fontWeight={900} fontSize={24} fill={C.line} textAnchor="middle">1月 元日</text>
        <circle cx={66} cy={-6} r={7} fill={C.line} />
      </g>
      {/* 短冊メニュー（縦書きの値段は漢数字） */}
      {[['とんかつ定食', '六五〇'], ['しょうが焼き', '六〇〇'], ['カレーライス', '四五〇']].map(([n, p], i) => (
        <g key={i} transform={`translate(${890 + i * 92},150) rotate(${[-1, 0.6, -0.4][i]})`}>
          <rect width={80} height={300} fill={C.white} stroke={C.line} strokeWidth={5} />
          <rect width={80} height={10} fill={C.enji} />
          <text x={54} y={30} fontFamily={FONT} fontWeight={900} fontSize={32} fill={C.line} style={{writingMode: 'vertical-rl' as any}}>{n}</text>
          <text x={22} y={150} fontFamily={FONT} fontWeight={900} fontSize={26} fill={C.enji} style={{writingMode: 'vertical-rl' as any}}>{p}円</text>
        </g>
      ))}
      {/* 貼り紙 */}
      <g transform="translate(886,474) rotate(-2)">
        <rect width={270} height={84} fill="#f7efc9" stroke={C.line} strokeWidth={5} />
        <text x={135} y={38} fontFamily={FONT} fontWeight={900} fontSize={28} fill={C.enji} textAnchor="middle">ごはん大盛り 無料</text>
        <text x={135} y={70} fontFamily={FONT} fontWeight={900} fontSize={22} fill={C.line} textAnchor="middle">つけはお断りします</text>
      </g>
      {/* ブラウン管テレビ（棚の上） */}
      <g transform="translate(70,286)">
        <rect x={-20} y={230} width={360} height={22} fill={C.woodD} stroke={C.line} strokeWidth={5} />
        <path d="M0,252 L30,300 M320,252 L290,300" stroke={C.line} strokeWidth={6} />
        <rect width={320} height={230} rx={18} fill={C.woodD} stroke={C.line} strokeWidth={7} />
        <rect x={22} y={22} width={210} height={186} rx={28} fill={tv % 2 ? '#bfe0d8' : '#cfe8df'} stroke={C.line} strokeWidth={6} />
        <circle cx={127} cy={96} r={30} fill={C.skin} stroke={C.line} strokeWidth={4} />
        <path d="M80,208 Q127,120 174,208 Z" fill={C.enji} stroke={C.line} strokeWidth={4} />
        <text x={127} y={196} fontFamily={FONT} fontWeight={900} fontSize={20} fill={C.cream} textAnchor="middle">謹賀新年</text>
        <circle cx={276} cy={60} r={18} fill={C.cream} stroke={C.line} strokeWidth={5} />
        <circle cx={276} cy={116} r={18} fill={C.cream} stroke={C.line} strokeWidth={5} />
        <path d="M254,160 h44 M254,176 h44 M254,192 h44" stroke={C.line} strokeWidth={4} />
        <path d="M120,0 L70,-70 M180,0 L240,-80" stroke={C.line} strokeWidth={6} strokeLinecap="round" />
      </g>
      {/* 冷蔵ケース（びんの飲み物） */}
      <g transform="translate(40,610)">
        <rect width={330} height={330} rx={8} fill="#c9d3d6" stroke={C.line} strokeWidth={7} />
        <rect x={16} y={16} width={298} height={250} fill="#e4f1f0" stroke={C.line} strokeWidth={5} />
        <line x1={165} y1={16} x2={165} y2={266} stroke={C.line} strokeWidth={5} />
        <line x1={16} y1={140} x2={314} y2={140} stroke={C.line} strokeWidth={4} />
        {[0, 1, 2, 3, 4, 5].map((i) => <Bottle key={i} x={48 + i * 47 + (i > 2 ? 6 : 0)} y={136} c={['#7a5a2a', '#7a5a2a', '#3f7a4c', '#3f7a4c', '#c9773a', '#c9773a'][i]} h={96} />)}
        {[0, 1, 2, 3, 4, 5].map((i) => <Bottle key={'b' + i} x={48 + i * 47 + (i > 2 ? 6 : 0)} y={262} c={['#c9773a', '#3f7a4c', '#7a5a2a', '#d8d8c8', '#d8d8c8', '#7a5a2a'][i]} h={96} />)}
        <path d="M40,30 L70,120" stroke={C.white} strokeWidth={10} opacity={0.6} strokeLinecap="round" />
      </g>
      {/* 右の壁: 貼り紙と棚2段 */}
      <g transform="translate(1530,300) rotate(1.5)">
        <rect width={340} height={78} fill="#f7efc9" stroke={C.line} strokeWidth={5} />
        <text x={170} y={52} fontFamily={FONT} fontWeight={900} fontSize={34} fill={C.line} textAnchor="middle">ビール 冷えてます</text>
      </g>
      <rect x={1500} y={560} width={440} height={20} fill={C.woodD} stroke={C.line} strokeWidth={5} />
      {[['#3f5a3a', '辛口'], ['#5a3a2a', '大吟醸'], ['#3f5a3a', '本醸造'], ['#2f4a63', '純米'], ['#5a3a2a', '原酒']].map(([c, l], i) => <Bottle key={i} x={1560 + i * 76} y={558} c={c} label={l} h={150} />)}
      <rect x={1500} y={770} width={440} height={20} fill={C.woodD} stroke={C.line} strokeWidth={5} />
      <Jar x={1560} y={768} c="#b5453c" />
      <Jar x={1640} y={768} c="#d9a441" />
      {/* 炊飯器 */}
      <g transform="translate(1760,768)">
        <rect x={-62} y={-96} width={124} height={96} rx={18} fill={C.white} stroke={C.line} strokeWidth={5} />
        <path d="M-62,-70 Q0,-128 62,-70" fill="#e58f7a" stroke={C.line} strokeWidth={5} />
        <rect x={-14} y={-118} width={28} height={12} rx={4} fill={C.line} />
        <circle cx={0} cy={-30} r={10} fill={C.enji} stroke={C.line} strokeWidth={4} />
      </g>
      {/* 重ねたどんぶり */}
      {[0, 1, 2].map((i) => <path key={i} d={`M1870,${768 - i * 18} q30,0 44,-26 h-88 q14,26 44,26 Z`} fill={C.white} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />)}
    </g>
  );
};

// カウンターの上の小物
export const CounterItems: React.FC<{y: number; t?: number}> = ({y, t = 0}) => (
  <g>
    {/* 週刊誌と灰皿 */}
    <g transform={`translate(200,${y})`}>
      <rect x={-80} y={-16} width={160} height={16} fill={C.enji} stroke={C.line} strokeWidth={5} />
      <rect x={-72} y={-32} width={156} height={16} fill={C.karashi} stroke={C.line} strokeWidth={5} />
    </g>
    <g transform={`translate(390,${y})`}>
      <path d="M-46,-26 h92 l-10,26 h-72 Z" fill="#9fb7c4" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
      <path d="M-6,-30 L34,-44" stroke={C.white} strokeWidth={8} strokeLinecap="round" />
      <path d={`M36,-48 q${8 + Math.sin(t / 14) * 6},-24 0,-44 q-8,-20 4,-40`} fill="none" stroke={C.line} strokeWidth={3} opacity={0.35} strokeLinecap="round" />
    </g>
    {/* 湯のみ */}
    <g transform={`translate(700,${y})`}>
      <path d="M-24,0 l-4,-50 h56 l-4,50 Z" fill="#6f8f7a" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
      <path d={`M0,-58 q${6 + Math.sin(t / 11) * 5},-18 0,-34 q-6,-16 2,-30`} fill="none" stroke={C.line} strokeWidth={3} opacity={0.3} strokeLinecap="round" />
    </g>
    {/* しょうゆ・ソース・はし立て */}
    <g transform={`translate(1050,${y})`}>
      <path d="M-18,0 v-44 q0,-14 18,-14 q18,0 18,14 v44 Z" fill="#3a2420" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
      <path d="M-14,-58 h28 l-4,-18 h-20 Z" fill={C.enji} stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    </g>
    <g transform={`translate(1104,${y})`}>
      <path d="M-16,0 v-52 q0,-12 16,-12 q16,0 16,12 v52 Z" fill="#7a3b1e" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
      <rect x={-10} y={-78} width={20} height={16} fill={C.karashi} stroke={C.line} strokeWidth={4} />
      <rect x={-12} y={-40} width={24} height={22} fill={C.white} stroke={C.line} strokeWidth={3} />
    </g>
    <g transform={`translate(1176,${y})`}>
      {[-16, -6, 4, 14].map((dx, i) => <line key={i} x1={dx} y1={-50} x2={dx + (i - 1.5) * 6} y2={-118} stroke={C.woodD} strokeWidth={6} strokeLinecap="round" />)}
      <path d="M-28,0 l4,-70 h48 l4,70 Z" fill="#c2603f" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    </g>
    {/* 黒電話と招き猫 */}
    <g transform={`translate(1640,${y})`}>
      <path d="M-62,0 l10,-46 h104 l10,46 Z" fill="#2a2522" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
      <circle cx={0} cy={-24} r={19} fill={C.cream} stroke={C.line} strokeWidth={4} />
      <circle cx={0} cy={-24} r={6} fill="#2a2522" />
      <path d="M-70,-62 q70,-40 140,0 v18 h-34 v-12 q-36,-14 -72,0 v12 h-34 Z" fill="#2a2522" stroke={C.line} strokeWidth={5} strokeLinejoin="round" />
    </g>
    <Neko x={1800} y={y} wave={(Math.sin(t / 7) + 1) / 2} s={1.1} />
  </g>
);

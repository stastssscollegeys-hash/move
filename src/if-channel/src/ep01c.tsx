// 1本目・章4（コンテナで歌う）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_c.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL} from './kit';
import {Container, Lot, Person} from './people';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);

// 1. 貯金80万円・125年
const Savings: React.FC<{f: number}> = ({f}) => (
  <Shop f={f} z={ip(f, 0, S(2), 1.06, 1)} you={<You x={560} y={930} s={1.65} arm={-50} mouth={f > S(1) + 130 ? 'o' : 'smile'} slump={ip(f, S(1) + 130, S(1) + 150, 0, 0.6)} sweat={ip(f, S(1) + 130, S(1) + 150, 0, 1)} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} look={-1} />}
    extra={<g>
      <Tag x={1000} y={190} text="1年で 80万円" s={sp(f, S(1) + 20)} size={62} bg={C.karashi} rot={-3} />
      {f >= S(1) + 130 && <Tag x={1000} y={310} text="1億円まで 125年" s={sp(f, S(1) + 130, 9, 180)} size={56} bg={C.enji} fg={C.cream} rot={2} />}
    </g>} />
);
// 2. 考える
const Think: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill="#2a3550" />
    {['この時代に', 'まだ無いもの', '？'].map((t, i) => <Big key={i} x={[520, 1340, 960][i]} y={[250, 250, 480][i]} text={t} size={i === 2 ? 260 : 100} s={sp(f, S(2) + 40 + i * 50)} fill={i === 2 ? C.karashi : C.cream} />)}
    {[0, 1, 2].map((i) => <circle key={i} cx={960 - i * 10} cy={640 - i * 40} r={14 + i * 8} fill={C.cream} stroke={C.line} strokeWidth={5} />)}
    <g transform={`translate(0,${Math.sin(f / 8) * 4})`}><You x={960} y={1120} s={1.35} arm={-60} mouth="wavy" look={Math.sin(f / 20)} /></g>
  </g>
);
// 3. スナックのカラオケ
const Snack: React.FC<{f: number}> = ({f}) => {
  const t = f - S(3);
  return (
    <g>
      <rect width="1920" height="1080" fill="#4a2a4a" />
      <rect y={0} width="1920" height={150} fill="#2f1a33" />
      {[0, 1, 2, 3, 4, 5].map((i) => <circle key={i} cx={200 + i * 300} cy={150} r={30} fill={Math.floor(t / 8 + i) % 2 ? '#f6d67a' : '#e58f7a'} stroke={C.line} strokeWidth={5} />)}
      <g transform="translate(330,300)"><rect x={-230} y={-70} width={460} height={140} rx={16} fill="#c96a8f" stroke={C.line} strokeWidth={8} /><T x={0} y={28} fontSize={84} fill={C.cream}>スナック</T></g>
      {/* 酒の棚 */}
      <rect x={1180} y={240} width={660} height={20} fill={C.woodD} stroke={C.line} strokeWidth={5} />
      {[0, 1, 2, 3, 4, 5, 6].map((i) => <rect key={i} x={1210 + i * 88} y={130 + (i % 2) * 20} width={50} height={110 - (i % 2) * 20} rx={10} fill={[C.karashi, C.green, C.enji, '#d8d8c8'][i % 4]} stroke={C.line} strokeWidth={5} />)}
      {/* 小さな舞台と歌う常連 */}
      <rect x={560} y={760} width={560} height={60} fill="#2f1a33" stroke={C.line} strokeWidth={7} />
      <path d="M840,0 L640,760 L1040,760 Z" fill="#fff6c8" opacity={0.22} />
      <g transform={`rotate(${Math.sin(t / 6) * 3} 840 760)`}>
        <Person x={840} y={760} s={1.7} c="#5b6470" hair={2} mouth={Math.floor(t / 5) % 2 ? 'o' : 'smile'} />
        <rect x={880} y={470} width={22} height={70} rx={8} fill={C.line} /><circle cx={891} cy={460} r={22} fill="#9aa3a8" stroke={C.line} strokeWidth={5} />
      </g>
      {[0, 1, 2].map((i) => { const p = ((t + i * 22) % 66) / 66; return <T key={i} x={980 + i * 50 + p * 60} y={430 - p * 220} fontSize={90} fill={C.karashi} stroke={C.line} strokeWidth={9} paintOrder="stroke" opacity={1 - p}>♪</T>; })}
      {/* 知らない客たち（後ろ姿） */}
      {[0, 1, 2, 3, 4].map((i) => <g key={i} transform={`translate(${200 + i * 380},1120)`}><circle cx={0} cy={-230} r={110} fill="#2a1a2e" stroke={C.line} strokeWidth={7} /><path d="M-170,0 Q-180,-150 -90,-170 L90,-170 Q180,-150 170,0 Z" fill="#2a1a2e" stroke={C.line} strokeWidth={7} /></g>)}
      {f >= S(4) + 60 && <Tag x={1400} y={470} text="知らない人の前で歌う" s={sp(f, S(4) + 60)} size={60} bg={C.white} rot={3} />}
      {f >= S(4) + 10 && <Tag x={1400} y={620} text="1985年のカラオケ" s={sp(f, S(4) + 10)} size={50} bg={C.karashi} />}
    </g>
  );
};
// 4. 個室はまだ無い
const NoBox: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.cream} />
    <g transform={`translate(960,520) scale(${sp(f, S(5) - 2)})`}>
      <rect x={-330} y={-330} width={660} height={540} rx={20} fill={C.white} stroke={C.line} strokeWidth={10} strokeDasharray="30 22" />
      <Person x={-150} y={190} s={1.25} c={C.enji} hair={1} mouth="o" bob={f / 6} />
      <Person x={20} y={190} s={1.25} c={C.blue} hair={0} bob={f / 6 + 1} />
      <Person x={180} y={190} s={1.25} c={C.green} hair={3} bob={f / 6 + 2} />
      <T x={0} y={-240} fontSize={70} fill={C.line}>仲間だけの個室</T>
    </g>
    <Stamp x={960} y={830} text="ほとんど無い" f={f} at={E(5) - 50} size={170} />
  </g>
);
// 5. 史実: 1988年・岡山
const History: React.FC<{f: number}> = ({f}) => {
  const n = f < S(7) ? 1 : Math.floor(ip(f, S(7), E(7), 1, 15));
  return (
    <Lot f={f}>
      {f < S(7) ? <Container x={1300} y={800 + (1 - sp(f, S(6) + 100, 12, 110)) * 500} s={1.3} lit={f} note={f} /> : Array.from({length: n}).map((_, i) => <Container key={i} x={200 + (i % 5) * 380} y={690 + Math.floor(i / 5) * 175} s={0.48 * sp(f, S(7) + i * 6)} c={['#3f7a78', '#c96a3a', '#5b7fa6', '#8c6a9a'][i % 4]} lit={f + i * 7} />)}
      <Tag x={330} y={150} text="現実の歴史" s={sp(f, S(6) + 4)} size={56} bg={C.white} />
      {f >= S(6) + 50 && <Tag x={430} y={290} text="1988年 岡山" s={sp(f, S(6) + 50)} size={80} bg={C.karashi} rot={-3} />}
      {f >= S(7) + 20 && <Big x={1300} y={280} text="日本中へ" size={150} s={sp(f, S(7) + 20, 9, 180)} rot={4} />}
    </Lot>
  );
};
// 6. 2年早くやる
const Idea: React.FC<{f: number}> = ({f}) => (
  <g>
    <Rays f={f} bg={C.karashi} ray={C.cream} cy={620} />
    <g transform={`translate(0,${Math.sin(f / 4) * 6})`}><You x={620} y={1460} s={2.9} arm={64} mouth="smile" look={1} /></g>
    <Big x={1330} y={330} text="2年早く" size={190} s={sp(f, S(8) + 30, 8, 200)} rot={-5} fill={C.white} />
    <Big x={1330} y={560} text="やればいい" size={130} s={sp(f, S(8) + 60, 8, 200)} rot={-5} fill={C.enji} />
  </g>
);
// 7. お金が足りない
const Cost: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.cream} />
    <g transform={`translate(520,560) scale(${sp(f, S(9) + 30)})`}><Container x={0} y={120} s={0.9} sign="コンテナ" /></g>
    <Big x={960} y={470} text="＋" size={150} s={sp(f, S(9) + 50)} fill={C.line} />
    <g transform={`translate(1400,560) scale(${sp(f, S(9) + 60)})`}>
      <rect x={-200} y={-200} width={400} height={300} rx={18} fill="#5b6470" stroke={C.line} strokeWidth={9} />
      <rect x={-160} y={-160} width={320} height={150} fill="#cfe8df" stroke={C.line} strokeWidth={7} />
      <T x={0} y={-66} fontSize={60} fill={C.line}>♪ 歌詞</T>
      <circle cx={-100} cy={50} r={30} fill={C.cream} stroke={C.line} strokeWidth={6} /><circle cx={100} cy={50} r={30} fill={C.cream} stroke={C.line} strokeWidth={6} />
      <T x={0} y={170} fontSize={58} fill={C.line}>カラオケの機械</T>
    </g>
    {f >= S(9) + 130 && <Tag x={960} y={200} text="貯金 80万円" s={sp(f, S(9) + 130)} size={84} bg={C.karashi} />}
    <Stamp x={960} y={520} text="足りない" f={f} at={E(9) - 36} size={190} />
  </g>
);
// 8. へそくり100万円
const Hesokuri: React.FC<{f: number}> = ({f}) => {
  const a = S(10), c = S(11), up = ip(f, a + 130, a + 170, 0, 1, eo);
  return <Shop f={f} z={ip(f, a, a + 60, 1, 1.12)} cx={1100}
    you={<You x={560} y={930} s={1.65} arm={-50} mouth={up > 0.5 ? 'o' : 'wavy'} look={1} sweat={up * 0.6} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={f >= c ? 'open' : 'flat'} cross={up < 0.1} brow={up} look={-1} />}
    extra={<g>
      {/* ぬか床のかめと封筒 */}
      <g transform="translate(1210,905)"><path d="M-70,0 q-30,-110 20,-130 h100 q50,20 20,130 Z" fill="#8a5a32" stroke={C.line} strokeWidth={7} strokeLinejoin="round" /><rect x={-56} y={-150} width={112} height={24} rx={8} fill={C.woodD} stroke={C.line} strokeWidth={6} /><T x={0} y={-50} fontSize={34} fill={C.cream}>ぬか床</T></g>
      {up > 0.02 && <g transform={`translate(960,${820 - up * 330}) rotate(${-8 + up * 4})`}><rect x={-150} y={-80} width={300} height={160} fill="#e8d8a8" stroke={C.line} strokeWidth={7} /><path d="M-150,-80 L0,10 L150,-80" fill="none" stroke={C.line} strokeWidth={6} /><T x={0} y={62} fontSize={54} fill={C.enji}>100万円</T></g>}
      {f < c && f > a + 60 && f < a + 130 && <T x={1380} y={330} fontSize={90} fill={C.line}>……</T>}
      {f >= c && f < c + (E(11) - c) * 0.45 && <Bubble x={1000} y={200} s={sp(f, c) * 1.2} text="利子はいらない" tail="right" />}
      {f >= c + (E(11) - c) * 0.45 && <Bubble x={1000} y={200} s={sp(f, c + (E(11) - c) * 0.45) * 1.2} text="毎日食べな" tail="right" />}
    </g>} />;
};
// 9. 開店 → 客ゼロ → のど自慢 → 行列
const Open: React.FC<{f: number}> = ({f}) => {
  const zero = f >= S(13) - 4 && f < S(14) - 4, fes = f >= S(14) - 4 && f < S(15) - 4, line = f >= S(15) - 4;
  const n = line ? Math.floor(ip(f, S(15), E(15), 1, 9)) : 0;
  return (
    <Lot f={f} night={line}>
      <Container x={1250} y={800} s={1.25} lit={zero ? 0 : f} note={fes || line ? f : -1} />
      {!line && !fes && <g transform={`translate(0,${Math.sin(f / 9) * 4})`}><You x={520} y={1060} s={1.4} arm={zero ? -60 : 40} mouth={zero ? 'wavy' : 'smile'} slump={zero ? 0.7 : 0} sweat={zero ? 1 : 0} look={1} /></g>}
      {f < S(13) - 4 && <Tag x={720} y={330} text="1986年 春 開店" s={sp(f, S(12) + 10)} size={80} bg={C.karashi} rot={-3} />}
      {zero && <g><Big x={800} y={330} text="客：0人" size={170} s={sp(f, S(13) + 40, 9, 180)} fill={C.white} /><g transform={`translate(${ip(f, S(13), E(13) + 30, 2000, 700)},930) rotate(${f * 6})`}><circle r={40} fill="none" stroke={C.woodD} strokeWidth={8} strokeDasharray="14 10" /></g></g>}
      {fes && (
        <g>
          <g transform={`translate(760,380) rotate(-2) scale(${sp(f, S(14) + 90)})`}><rect x={-440} y={-70} width={880} height={140} fill={C.white} stroke={C.line} strokeWidth={8} /><T x={0} y={26} fontSize={80} fill={C.enji}>商店街のど自慢</T></g>
          <Okami x={ip(f, S(14), S(14) + 50, -200, 300, eo)} y={1090} s={1.25} cross={false} mouth="open" look={1} />
          {[0, 1, 2, 3].map((i) => <Person key={i} x={ip(f, S(14) + 20 + i * 14, S(14) + 80 + i * 14, -200, 520 + i * 110, eo)} y={1060} s={1.15} c={[C.blue, C.enji, C.green, '#c96a3a'][i]} hair={i} bob={f / 5 + i} />)}
        </g>
      )}
      {line && (
        <g>
          {Array.from({length: n}).map((_, i) => <Person key={i} x={880 - i * 105} y={1060 + (i % 2) * 14} s={1.1} c={[C.blue, C.enji, '#5b6470', C.green, '#c96a3a', '#8c6a9a'][i % 6]} hair={i % 4} bob={f / 7 + i} />)}
          <Big x={760} y={360} text="週末は行列" size={150} s={sp(f, E(15) - 50, 9, 180)} fill={C.karashi} rot={-3} />
        </g>
      )}
    </Lot>
  );
};
// 10. 100万円を返す／ツケは別
const Repay: React.FC<{f: number}> = ({f}) => {
  const c = S(17), g = ip(f, S(16) + 40, S(16) + 70, 0, 1, eo);
  return <Shop f={f}
    you={<You x={560} y={930} s={1.65} arm={f < c ? ip(f, S(16) + 20, S(16) + 44, -50, 6) : -50} mouth={f >= c + 40 ? 'wavy' : 'smile'} sweat={f >= c + 40 ? 1 : 0} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={f >= c + 30 ? 'open' : 'smirk'} look={-1} />}
    extra={<g>
      <g transform={`translate(${900 + g * 260},${700 + g * 60}) rotate(-6)`}><rect x={-120} y={-64} width={240} height={128} fill="#e8d8a8" stroke={C.line} strokeWidth={7} /><T x={0} y={18} fontSize={46} fill={C.enji}>100万円</T></g>
      {f < c && f >= S(16) + 80 && <Tag x={1000} y={230} text="返済して、残り 350万円" s={sp(f, S(16) + 80)} size={64} bg={C.karashi} rot={-3} />}
      {f >= c + 30 && <Bubble x={1000} y={210} s={sp(f, c + 30) * 1.25} text="ツケは別" tail="right" />}
    </g>} />;
};

const cuts: Cut[] = [[0, Savings], [S(2) - 4, Think, {nw: false}], [S(3) - 4, Snack], [S(5) - 4, NoBox, {nw: false}], [S(6) - 4, History, {nw: false}], [S(8) - 4, Idea, {nw: false}], [S(9) - 4, Cost], [S(10) - 4, Hesokuri], [S(12) - 6, Open], [S(16) - 4, Repay]];
const nw = (f: number): NW => f < S(12) - 6 ? {value: '80万円', at: S(1) + 20} : f < S(16) + 80 ? {value: '借金あり', sub: 'おかみさんに 100万円', at: S(12) - 6} : f < S(17) + 30 ? {value: '350万円', at: S(16) + 80} : {value: '350万円', sub: 'と、ツケ 18万円', at: S(17) + 30};
registerRoot(reg('Ep01C', makeMain(tl, 'voice_c.wav', cuts, nw), frames));

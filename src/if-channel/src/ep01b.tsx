// 1本目・章2〜3（知っているのに何も買えない／ビックリマン）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_b.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL, Wood} from './kit';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);

// エプロン姿のあなた（皿洗い）
export const YouApron: React.FC<{x: number; t: number; mouth?: 'smile' | 'wavy' | 'o'; look?: number; arm?: number; sweat?: number; slump?: number}> = ({x, t, mouth = 'wavy', look = 0, arm, sweat = 0.4, slump = 0.15}) => (
  <g>
    <You x={x} y={930} s={1.65} arm={arm ?? -40 + Math.sin(t / 3) * 12} mouth={mouth} slump={slump} sweat={sweat} look={look} />
    <path d={`M${x - 120},700 h240 l16,230 h-272 Z`} fill={C.white} stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
    <path d={`M${x - 70},700 q70,-70 140,0`} fill="none" stroke={C.line} strokeWidth={6} />
  </g>
);
const Plates: React.FC<{x: number; n: number; t: number}> = ({x, n, t}) => <g>{Array.from({length: n}).map((_, i) => <ellipse key={i} cx={x + Math.sin(t / 9 + i) * (i * 0.8)} cy={898 - i * 20} rx={96} ry={16} fill={C.white} stroke={C.line} strokeWidth={5} />)}</g>;

// テレビの画面いっぱい
const TVFull: React.FC<{f: number; children: React.ReactNode; title?: string}> = ({f, children, title}) => (
  <g>
    <rect width="1920" height="1080" fill="#3a2a22" />
    <rect x={90} y={50} width={1740} height={880} rx={60} fill={C.woodD} stroke={C.line} strokeWidth={12} />
    <clipPath id="crt"><rect x={150} y={100} width={1320} height={780} rx={90} /></clipPath>
    <rect x={150} y={100} width={1320} height={780} rx={90} fill="#dcebe4" stroke={C.line} strokeWidth={10} />
    <g clipPath="url(#crt)">
      {children}
      {title && <g><rect x={150} y={100} width={1320} height={96} fill={C.enji} /><T x={810} y={166} fontSize={58} fill={C.cream}>{title}</T></g>}
      {Array.from({length: 40}).map((_, i) => <line key={i} x1={150} x2={1470} y1={100 + i * 20 + (f % 20)} y2={100 + i * 20 + (f % 20)} stroke={C.line} strokeWidth={2} opacity={0.06} />)}
    </g>
    <circle cx={1650} cy={230} r={70} fill={C.cream} stroke={C.line} strokeWidth={9} /><line x1={1650} y1={230} x2={1650} y2={172} stroke={C.line} strokeWidth={9} />
    <circle cx={1650} cy={430} r={70} fill={C.cream} stroke={C.line} strokeWidth={9} /><line x1={1650} y1={430} x2={1696} y2={392} stroke={C.line} strokeWidth={9} />
    {[0, 1, 2, 3, 4].map((i) => <line key={i} x1={1570} x2={1730} y1={600 + i * 44} y2={600 + i * 44} stroke={C.line} strokeWidth={8} />)}
  </g>
);

// 1. 住み込みで皿洗い
const Work: React.FC<{f: number}> = ({f}) => (
  <Shop f={f} z={ip(f, 0, S(3), 1.08, 1)} you={<YouApron x={620} t={f} />} okami={<Okami x={1380} y={930} s={1.65} mouth="smirk" look={-1} />}
    extra={<g>
      <Plates x={1010} n={12} t={f} />
      {f >= S(2) + 60 && <Tag x={1040} y={250} text="時給 477円" s={sp(f, S(2) + 60)} rot={-3} bg={C.karashi} size={84} />}
      {f >= S(2) + 100 && <Tag x={1040} y={410} text="1985年 東京の最低賃金" s={sp(f, S(2) + 100)} size={38} />}
    </g>} />
);

// 2. テレビのニュース: ゲーム発売
const NewsGame: React.FC<{f: number}> = ({f}) => (
  <TVFull f={f} title={f >= S(4) ? '9月13日 発売' : 'ニュース'}>
    {f < S(4) ? (
      <g>
        <circle cx={810} cy={470} r={130} fill={C.skin} stroke={C.line} strokeWidth={9} />
        <path d="M680,450 Q700,310 810,320 Q920,310 940,450 Q870,380 810,390 Q750,380 680,450 Z" fill={C.line} />
        <circle cx={765} cy={480} r={11} fill={C.line} /><circle cx={855} cy={480} r={11} fill={C.line} />
        {Math.floor(f / 4) % 2 ? <ellipse cx={810} cy={540} rx={20} ry={16} fill={C.enji} /> : <path d="M790,536 q20,12 40,0" fill="none" stroke={C.line} strokeWidth={6} />}
        <path d="M560,880 Q810,520 1060,880 Z" fill={C.blue} stroke={C.line} strokeWidth={9} />
      </g>
    ) : (
      <g>
        {/* ゲーム機とカセット（特定の製品の形にはしない） */}
        <g transform={`translate(810,${720 + (1 - sp(f, S(4) + 6)) * 400})`}>
          <rect x={-330} y={-70} width={660} height={190} rx={24} fill={C.cream} stroke={C.line} strokeWidth={9} />
          <rect x={-330} y={30} width={660} height={90} rx={20} fill={C.enji} stroke={C.line} strokeWidth={9} />
          <rect x={-150} y={-70} width={300} height={40} fill={C.line} />
          <g transform={`translate(0,${ip(f, S(4) + 30, S(4) + 50, -330, -150, Easing.out(Easing.bounce))})`}>
            <rect x={-130} y={-120} width={260} height={170} rx={12} fill={C.karashi} stroke={C.line} strokeWidth={9} />
            <rect x={-100} y={-96} width={200} height={90} fill={C.white} stroke={C.line} strokeWidth={6} />
            <T x={0} y={-36} fontSize={44} fill={C.line}>ゲーム</T>
          </g>
        </g>
        {f >= S(4) + 130 && <Big x={810} y={290} text="世界中で大ヒット" size={100} s={sp(f, S(4) + 130)} rot={-3} />}
        <Stamp x={810} y={620} text="株が買えない" f={f} at={S(5) + 40} size={130} />
      </g>
    )}
  </TVFull>
);

// 3. プラザ合意: 円高の線
const NewsYen: React.FC<{f: number}> = ({f}) => {
  const pts = [[0, 240], [1, 238], [2, 215], [3, 200], [5, 180], [8, 160], [10, 152]];
  const k = ip(f, S(6) + 110, E(6) - 20, 0, 10);
  const X = (t: number) => 300 + t * 100, Y = (v: number) => 260 + (250 - v) * 5;
  const shown = pts.filter(([t]) => t <= k);
  const lastV = shown.length ? interp(pts, k) : 240;
  return (
    <TVFull f={f} title="9月22日 プラザ合意">
      <T x={640} y={320} fontSize={70} fill={C.line}>1ドル＝</T>
      <T x={1130} y={330} fontSize={150} fill={C.enji}>{Math.round(lastV)}円</T>
      <path d={`M${X(0)},${Y(250)} V${Y(140)} H${X(10.5)}`} fill="none" stroke={C.line} strokeWidth={6} />
      <polyline points={[...shown.map(([t, v]) => `${X(t)},${Y(v)}`), `${X(k)},${Y(lastV)}`].join(' ')} fill="none" stroke={C.enji} strokeWidth={16} strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={X(k)} cy={Y(lastV)} r={20} fill={C.karashi} stroke={C.line} strokeWidth={7} />
      <T x={X(0.6)} y={Y(140) + 56} fontSize={40} fill={C.line}>1985年9月</T>
      <T x={X(9.6)} y={Y(140) + 56} fontSize={40} fill={C.line}>1986年夏</T>
    </TVFull>
  );
};
function interp(p: number[][], k: number) { for (let i = 1; i < p.length; i++) if (k <= p[i][0]) { const [a, va] = p[i - 1], [b, vb] = p[i]; return va + ((k - a) / (b - a)) * (vb - va); } return p[p.length - 1][1]; }

// 4. ドルを売ればいい → できない
const Forex: React.FC<{f: number}> = ({f}) => (
  <g>
    <Rays f={f} bg={f < S(8) ? C.karashi : '#5b6470'} ray={C.cream} cy={620} />
    <g transform={`translate(0,${Math.sin(f / 5) * 5})`}><You x={520} y={1420} s={2.7} arm={f < S(8) ? 60 : -60} mouth={f < S(8) ? 'smile' : 'o'} look={1} sweat={f < S(8) ? 0 : 1} slump={f < S(8) ? 0 : 0.5} /></g>
    {f < S(8) && <Big x={1300} y={380} text="ドルを売る！" size={150} s={sp(f, S(7) + 50, 9, 180)} rot={-4} fill={C.white} />}
    {f >= S(8) && <Tag x={1290} y={330} text="個人の為替取引" s={sp(f, S(8) + 10)} size={80} />}
    {f >= S(8) && <Tag x={1290} y={520} text="1998年の自由化から" s={sp(f, S(8) + 60)} size={66} bg={C.enji} fg={C.cream} />}
    <Stamp x={1290} y={740} text="10年以上先" f={f} at={E(8) - 50} size={130} />
  </g>
);

// 5. 明日の天気は？
const Weather: React.FC<{f: number}> = ({f}) => {
  const qq = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * 0.45;
  const a = qq(9), b = qq(10), c = S(11);
  return <Shop f={f} z={f >= c ? ip(f, c, c + 10, 1, 1.12, eo) : 1} cx={f >= c ? 760 : 960}
    you={<YouApron x={620} t={0} arm={f < b ? 50 : -50} mouth={f >= a && f < S(10) ? 'o' : f >= c ? 'wavy' : 'smile'} look={1} sweat={f >= b ? 1 : 0} slump={f >= c ? 0.7 : 0} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={f >= b && f < c ? 'open' : 'smirk'} brow={f >= b ? 1 : 0} look={-1} />}
    extra={<g>
      <Plates x={1010} n={6} t={f} />
      {f >= a && f < S(10) && <Bubble x={930} y={230} s={sp(f, a) * 1.15} text="全部知ってた" tail="left" />}
      {f >= b && f < c && <Bubble x={1010} y={230} s={sp(f, b) * 1.2} text="明日の天気は？" tail="right" />}
      {f >= c && <Big x={1000} y={300} text="知りません" size={190} s={sp(f, c + 4, 9, 190)} rot={-5} fill={C.white} />}
    </g>} />;
};

// 6. ただの物知り
const Monoshiri: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.cream} />
    <Tag x={470} y={430} text="未来の知識" s={sp(f, S(12) + 4)} size={96} bg={C.karashi} />
    <Big x={960} y={430} text="−" size={170} s={sp(f, S(12) + 50)} fill={C.line} />
    <Tag x={1400} y={430} text="元手" s={sp(f, S(12) + 60)} size={96} bg={C.white} />
    <Big x={960} y={720} text="＝ ただの物知り" size={150} s={sp(f, E(12) - 46, 9, 180)} fill={C.enji} />
  </g>
);

// 駄菓子屋
const Dagashi: React.FC<{f: number; children?: React.ReactNode}> = ({f, children}) => (
  <g>
    <rect width="1920" height="1080" fill="#e9d8ae" />
    <rect width="1920" height="130" fill={C.woodD} stroke={C.line} strokeWidth={6} />
    <T x={960} y={96} fontSize={84} fill={C.cream} letterSpacing={40}>だがし</T>
    {[0, 1, 2].map((r) => (
      <g key={r}>
        <rect x={40} y={370 + r * 230} width={1840} height={24} fill={C.woodD} stroke={C.line} strokeWidth={5} />
        {Array.from({length: 12}).map((_, i) => {
          const col = [C.enji, C.karashi, C.green, C.blue, '#d9773a', '#c96a8f'][(i + r * 2) % 6];
          return (i + r) % 4 === 0 ? (
            <g key={i} transform={`translate(${120 + i * 150},${370 + r * 230})`}>
              <rect x={-50} y={-150} width={100} height={150} rx={18} fill="#dfe9e2" stroke={C.line} strokeWidth={6} />
              {[0, 1, 2, 3, 4, 5].map((k) => <circle key={k} cx={-24 + (k % 3) * 24} cy={-40 - Math.floor(k / 3) * 30} r={13} fill={col} stroke={C.line} strokeWidth={3} />)}
              <rect x={-56} y={-172} width={112} height={26} rx={6} fill={C.enji} stroke={C.line} strokeWidth={5} />
            </g>
          ) : (
            <g key={i} transform={`translate(${120 + i * 150},${370 + r * 230})`}>
              <rect x={-62} y={-110} width={124} height={110} fill={col} stroke={C.line} strokeWidth={6} />
              <rect x={-44} y={-90} width={88} height={40} fill={C.white} stroke={C.line} strokeWidth={4} />
              <T x={0} y={-62} fontSize={24} fill={C.line}>{['あめ', 'ガム', 'せんべい', 'ラムネ', 'チョコ'][(i * 3 + r) % 5]}</T>
              <T x={0} y={-18} fontSize={26} fill={C.white}>{['10円', '20円', '30円'][(i + r) % 3]}</T>
            </g>
          );
        })}
      </g>
    ))}
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <g key={i} transform={`translate(${200 + i * 260},130) rotate(${Math.sin(f / 20 + i) * 3})`}><line x1={0} y1={0} x2={0} y2={50} stroke={C.line} strokeWidth={4} /><rect x={-40} y={50} width={80} height={56} rx={8} fill={[C.karashi, C.enji, C.green][i % 3]} stroke={C.line} strokeWidth={5} /></g>)}
    {children}
  </g>
);
// ウエハースチョコの袋（特定の商品の絵柄にはしない）
const Pack: React.FC<{x: number; y: number; s?: number; rot?: number}> = ({x, y, s = 1, rot = 0}) => (
  <g transform={`translate(${x},${y}) rotate(${rot}) scale(${s})`}>
    <path d="M-150,-100 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 l14,-14 l14,14 V100 H-150 Z" fill="#c2281c" stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
    <rect x={-120} y={-60} width={240} height={80} rx={10} fill={C.karashi} stroke={C.line} strokeWidth={6} />
    <T x={0} y={-10} fontSize={28} fill={C.line}>ウエハースチョコ</T>
    <T x={0} y={70} fontSize={38} fill={C.white}>シール入り</T>
  </g>
);
const Sticker: React.FC<{x: number; y: number; s?: number; f: number}> = ({x, y, s = 1, f}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <rect x={-110} y={-110} width={220} height={220} rx={16} fill="#cfe6ee" stroke={C.line} strokeWidth={8} />
    <rect x={-110} y={-110} width={220} height={220} rx={16} fill="#f6d67a" opacity={0.35 + 0.3 * Math.sin(f / 6)} />
    <path d="M0,-70 L20,-22 L72,-22 L30,10 L46,62 L0,30 L-46,62 L-30,10 L-72,-22 L-20,-22 Z" fill={C.white} stroke={C.line} strokeWidth={6} strokeLinejoin="round" />
  </g>
);
const BoxPile: React.FC<{x: number; y: number; n: number; f?: number}> = ({x, y, n, f = 999}) => (
  <g>
    {Array.from({length: n}).map((_, i) => {
      const col = i % 5, row = Math.floor(i / 5);
      const drop = ip(f, i * 3, i * 3 + 8, -900, 0, Easing.out(Easing.bounce));
      return <g key={i} transform={`translate(${x + col * 150 + (row % 2) * 30},${y - row * 86 + drop})`}><rect x={-70} y={-80} width={140} height={80} fill="#c2281c" stroke={C.line} strokeWidth={6} /><rect x={-50} y={-62} width={100} height={30} fill={C.karashi} stroke={C.line} strokeWidth={4} /></g>;
    })}
  </g>
);

// 7. 駄菓子屋で見つける
const Find: React.FC<{f: number}> = ({f}) => {
  const x = ip(f, S(13) + 20, S(13) + 90, -300, 560, eo);
  return (
    <Dagashi f={f}>
      <Tag x={1560} y={230} text="1985年8月" s={sp(f, S(13) + 4)} size={58} bg={C.white} />
      <g transform={`translate(1240,${700 + Math.sin(f / 8) * 8})`}><Pack x={0} y={0} s={1.3} rot={-6} /></g>
      {f >= S(13) + 110 && <Big x={1240} y={500} text="！" size={200} s={sp(f, S(13) + 110, 8, 200)} fill={C.karashi} />}
      <You x={x} y={1180} s={1.8} arm={f >= S(13) + 110 ? 30 : -60} mouth={f >= S(13) + 110 ? 'o' : 'wavy'} look={1} />
    </Dagashi>
  );
};
// 8. 1個30円 → 数十万円
const Value: React.FC<{f: number}> = ({f}) => (
  <g>
    <Wood />
    {f < S(15) ? (
      <g>
        <Pack x={960} y={520 + (1 - sp(f, S(14) - 2, 13, 120)) * 600} s={2.6} rot={-5} />
        <Tag x={1480} y={250} text="1個 30円" s={sp(f, S(14) + 50)} size={96} bg={C.white} fg={C.enji} rot={6} />
      </g>
    ) : (
      <g>
        <Sticker x={500} y={470} s={1.8 * sp(f, S(15) - 2)} f={f} />
        <g transform={`translate(960,470) scale(${sp(f, S(15) + 70)})`}><polygon points="-90,-50 30,-50 30,-100 140,0 30,100 30,50 -90,50" fill={C.karashi} stroke={C.line} strokeWidth={9} strokeLinejoin="round" /></g>
        <Big x={1440} y={440} text="数十万円" size={150} s={sp(f, S(15) + 120, 9, 180)} />
        <Tag x={1440} y={640} text="あなたの時代の値段" s={sp(f, S(15) + 140)} size={46} />
        <Tag x={500} y={760} text="おまけのシール" s={sp(f, S(15) + 20)} size={50} />
      </g>
    )}
  </g>
);
// 9. これだ → 1,000個
const Buy: React.FC<{f: number}> = ({f}) => {
  if (f < S(17) - 4) return <g><Rays f={f} bg={C.enji} ray={C.karashi} cy={620} /><g transform={`translate(0,${Math.sin(f / 4) * 6})`}><You x={800} y={1480} s={3} arm={66} mouth="smile" look={1} /></g><Big x={1400} y={360} text="これだ！" size={200} s={sp(f, S(16), 8, 200)} rot={-6} fill={C.white} /></g>;
  const t = f - S(17);
  const n = Math.round(ip(f, S(17) + 40, E(17) - 70, 0, 1000, eo));
  return (
    <Dagashi f={f}>
      <rect width="1920" height="1080" fill={C.line} opacity={0.25} />
      <BoxPile x={620} y={980} n={Math.min(40, Math.floor(t / 2))} f={t} />
      <Big x={520} y={330} text={`${n.toLocaleString()}個`} size={190} fill={C.white} />
      {f >= E(17) - 50 && <Tag x={1480} y={300} text="3万円" s={sp(f, E(17) - 50, 9, 180)} size={120} bg={C.karashi} rot={5} />}
      <You x={280} y={1200} s={1.7} arm={40 + Math.sin(t / 3) * 20} mouth="smile" look={1} />
    </Dagashi>
  );
};
// 10. 気づく: 40年後と4年後
const Realize: React.FC<{f: number}> = ({f}) => {
  const X = (y: number) => 220 + ((y - 1985) / 40) * 1480;
  return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={960} y={1260} s={1.5} arm={-60} mouth="o" sweat={ip(f, S(18), S(18) + 30, 0, 1)} /></g>
      <Big x={960} y={170} text="…あ。" size={130} s={sp(f, S(18) + 10)} fill={C.cream} />
      {f >= S(19) - 4 && (
        <g>
          <line x1={X(1985)} y1={520} x2={X(1985) + (X(2025) - X(1985)) * ip(f, S(19) - 4, S(19) + 50, 0, 1, eo)} y2={520} stroke={C.cream} strokeWidth={14} strokeLinecap="round" />
          <circle cx={X(1985)} cy={520} r={24} fill={C.karashi} stroke={C.line} strokeWidth={6} /><T x={X(1985)} y={600} fontSize={46} fill={C.cream}>1985年</T>
          {f >= S(19) + 50 && <g><circle cx={X(2025)} cy={520} r={30} fill={C.karashi} stroke={C.line} strokeWidth={6} /><T x={X(2025)} y={600} fontSize={46} fill={C.cream}>2025年</T><Tag x={X(2025) - 120} y={400} text="高く売れる：40年後" s={sp(f, S(19) + 50)} size={50} bg={C.karashi} /></g>}
          {f >= S(20) + 10 && <g><circle cx={X(1989)} cy={520} r={30} fill="#c2281c" stroke={C.line} strokeWidth={6} /><T x={X(1989)} y={470} fontSize={46} fill={C.cream}>1989年</T><Tag x={X(1989) + 150} y={690} text="期限：4年後" s={sp(f, S(20) + 10, 9, 180)} size={58} bg="#c2281c" fg={C.white} /></g>}
        </g>
      )}
    </g>
  );
};
// 11. 年間4億個 → 値上がりしない
const Boom: React.FC<{f: number}> = ({f}) => {
  const n = ip(f, S(21) + 150, E(21) - 30, 0, 4, eo);
  const cnt = Math.floor(ip(f, S(21) + 20, E(21), 0, 84));
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      {Array.from({length: cnt}).map((_, i) => <g key={i} transform={`translate(${110 + (i % 14) * 130},${330 + Math.floor(i / 14) * 118})`}><Sticker x={0} y={0} s={0.42} f={f + i * 5} /></g>)}
      {f >= S(21) + 130 && <g><rect x={460} y={70} width={1000} height={210} rx={20} fill={C.enji} stroke={C.line} strokeWidth={9} /><T x={960} y={216} fontSize={150} fill={C.cream}>年間 {n.toFixed(1)}億個</T></g>}
      {f >= S(22) && <rect width="1920" height="1080" fill={C.cream} opacity={0.55} />}
      {f >= S(22) + 30 && <Tag x={960} y={430} text="みんな同じシールを持っている" s={sp(f, S(22) + 30)} size={70} bg={C.white} />}
      <Stamp x={960} y={700} text="値上がりしない" f={f} at={E(22) - 70} size={150} />
    </g>
  );
};
// 12. 全部食べるの？／デザートは毎日
const Eat: React.FC<{f: number}> = ({f}) => {
  const c = S(24), d = S(25) - 6;
  return <Shop f={f} z={f >= d ? ip(f, d, E(25), 1.08, 1) : 1}
    back={<BoxPile x={700} y={610} n={f >= d ? 15 : 25} />}
    you={<You x={560} y={930} s={1.65} arm={f >= d ? 28 + Math.sin(f / 4) * 10 : -50} slump={f >= d ? 0.2 : 0.7} sweat={1} mouth={f >= d ? (Math.floor(f / 6) % 2 ? 'o' : 'wavy') : 'wavy'} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={f >= c && f < d ? 'open' : f >= d ? 'flat' : 'smirk'} brow={f >= c ? 1 : 0} look={-1} />}
    extra={<g>
      {f >= c && f < d && <Bubble x={990} y={220} s={sp(f, c) * 1.25} text="全部食べるの？" tail="right" />}
      {f >= d && [0, 1, 2, 3, 4, 5].map((i) => <rect key={i} x={760 + i * 56} y={860 - (i % 2) * 26} width={96} height={30} rx={4} fill="#d9a05a" stroke={C.line} strokeWidth={5} transform={`rotate(${(i % 3) * 8 - 8} ${800 + i * 56} 870)`} />)}
      {f >= d + 60 && <Tag x={1000} y={250} text="冬のデザート：毎日これ" s={sp(f, d + 60)} size={64} bg={C.karashi} rot={-3} />}
    </g>} />;
};

const cuts: Cut[] = [[0, Work], [S(3) - 4, NewsGame], [S(6) - 4, NewsYen], [S(7) - 4, Forex, {nw: false}], [S(9) - 4, Weather], [S(12) - 4, Monoshiri, {nw: false}], [S(13) - 8, Find], [S(14) - 4, Value], [S(16) - 4, Buy, {nw: false}], [S(18) - 4, Realize], [S(21) - 4, Boom, {nw: false}], [S(23) - 4, Eat]];
const nw = (f: number): NW => f < S(13) - 8 ? {value: '0円', sub: 'と、ツケ 増加中', at: 0} : f < E(17) - 50 ? {value: '5万円', at: S(13) - 8} : f < S(23) - 4 ? {value: '2万円', at: E(17) - 50} : {value: '2万円', sub: 'と、ウエハースチョコ 1,000個', at: S(23) - 4};
registerRoot(reg('Ep01B', makeMain(tl, 'voice_b.wav', cuts, nw), frames));

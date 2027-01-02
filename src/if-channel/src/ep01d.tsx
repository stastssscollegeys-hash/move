// 1本目・章5（日本中が申し込んだ株）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_d.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL} from './kit';
import {Board, Graph, graphVal} from './charts';
import {Container, Lot, Person} from './people';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
// せりふの入る行は、キャラの声が始まるコマ（timeline の q）に吹き出しを合わせる
const half = (id: number, r = 0.45) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * r;

// 株券（絵柄は作りもの）
const Cert: React.FC<{x: number; y: number; s?: number; rot?: number}> = ({x, y, s = 1, rot = 0}) => (
  <g transform={`translate(${x},${y}) rotate(${rot}) scale(${s})`}>
    <rect x={-300} y={-190} width={600} height={380} fill="#f3ead2" stroke={C.line} strokeWidth={9} />
    <rect x={-270} y={-160} width={540} height={320} fill="none" stroke={C.green} strokeWidth={6} />
    <T x={0} y={-60} fontSize={90} fill={C.green}>NTT株</T>
    <T x={0} y={40} fontSize={54} fill={C.line}>壱株</T>
    <circle cx={190} cy={90} r={40} fill="none" stroke="#c2281c" strokeWidth={7} />
  </g>
);

// 1. 待っていたものが来る／売り出し
const Come: React.FC<{f: number}> = ({f}) => (
  <g>
    <Rays f={f} bg={C.green} ray={C.karashi} cy={600} />
    {f < S(2) - 4 ? (
      <g><Big x={960} y={330} text="1986年11月" size={190} s={sp(f, S(1) + 4, 9, 170)} fill={C.cream} /><g transform={`translate(0,${Math.sin(f / 5) * 6})`}><You x={960} y={1400} s={2.2} arm={64} mouth="smile" /></g></g>
    ) : (
      <g>
        <Cert x={620} y={470 + (1 - sp(f, S(2) - 4, 13, 120)) * 700} s={1.25} rot={-5} />
        {f >= S(2) + 40 && <Tag x={1400} y={250} text="国が初めて売り出す" s={sp(f, S(2) + 40)} size={58} bg={C.white} rot={3} />}
        {f >= S(3) + 6 && <Tag x={1400} y={460} text="1株 119万7,000円" s={sp(f, S(3) + 6, 9, 180)} size={72} bg={C.karashi} />}
        {f >= S(3) + 110 && <g transform={`translate(1400,690) scale(${sp(f, S(3) + 110)})`}><polygon points="-60,60 -60,-40 -110,-40 0,-150 110,-40 60,-40 60,60" fill={C.enji} stroke={C.line} strokeWidth={9} strokeLinejoin="round" /></g>}
      </g>
    )}
  </g>
);
// 2. おかみさんにも勧める
const Recommend: React.FC<{f: number}> = ({f}) => {
  const b = half(4, 0.5);
  return <Shop f={f} you={<You x={560} y={930} s={1.65} arm={f >= b ? 56 : -40} mouth={f >= b ? 'o' : 'smile'} look={1} />} okami={<Okami x={1380} y={930} s={1.65} mouth="flat" brow={f >= b ? 1 : 0} look={-1} />}
    extra={f >= b ? <Bubble x={840} y={210} s={sp(f, b) * 1.1} text="絶対申し込んで" tail="left" /> : null} />;
};
// 3. 日本中が申し込む
const Crowd: React.FC<{f: number}> = ({f}) => {
  const n = Math.floor(ip(f, S(5), S(6) + 60, 0, 96));
  const six = f >= E(6) - 80;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      {Array.from({length: n}).map((_, i) => {
        const win = six && i % 6 === 2;
        return <g key={i} opacity={six && !win ? 0.3 : 1}><Person x={90 + (i % 16) * 116} y={430 + Math.floor(i / 16) * 118} s={0.42} c={win ? C.karashi : [C.blue, C.enji, '#5b6470', C.green, '#c96a3a', '#8c6a9a'][i % 6]} hair={i % 4} bob={f / 9 + i} /></g>;
      })}
      {f >= S(6) && <Tag x={520} y={150} text="165万株" s={sp(f, S(6))} size={90} bg={C.white} />}
      {f >= S(6) + 50 && <Tag x={1360} y={150} text="申し込み 約1,059万人" s={sp(f, S(6) + 50)} size={70} bg={C.enji} fg={C.cream} />}
      {six && <Big x={960} y={600} text="当たるのは6人に1人" size={150} s={sp(f, E(6) - 80, 9, 180)} rot={-3} />}
    </g>
  );
};
// 4. 抽選
const Lottery: React.FC<{f: number}> = ({f}) => {
  const res = f >= S(8) - 4, a = S(8) + 10, b = half(8, 0.5);
  return (
    <g>
      <Rays f={f} bg={C.enji} ray={C.karashi} />
      {!res ? (
        <g>
          <Big x={960} y={170} text="12月23日 抽選" size={120} s={sp(f, S(7))} fill={C.cream} />
          <g transform={`translate(960,620) rotate(${f * 9})`}>
            <polygon points="0,-250 216,-125 216,125 0,250 -216,125 -216,-125" fill={C.wood} stroke={C.line} strokeWidth={12} strokeLinejoin="round" />
            {[0, 60, 120].map((r) => <line key={r} x1={0} y1={-240} x2={0} y2={240} stroke={C.line} strokeWidth={6} transform={`rotate(${r})`} opacity={0.4} />)}
            <circle r={36} fill={C.karashi} stroke={C.line} strokeWidth={8} />
          </g>
          <rect x={940} y={860} width={40} height={140} fill={C.woodD} stroke={C.line} strokeWidth={8} />
        </g>
      ) : (
        <g>
          <g transform={`translate(520,${540 + (1 - sp(f, a, 10, 150)) * 800})`}>
            <rect x={-330} y={-330} width={660} height={660} rx={24} fill={C.white} stroke={C.line} strokeWidth={10} />
            <You x={0} y={300} s={1.0} arm={-60} mouth="o" slump={0.6} sweat={1} />
            <T x={0} y={-250} fontSize={70} fill={C.line}>あなた</T>
            <Stamp x={0} y={230} text="落選" f={f} at={a + 24} size={150} />
          </g>
          <g transform={`translate(1400,${540 + (1 - sp(f, b, 10, 150)) * 800})`}>
            <rect x={-330} y={-330} width={660} height={660} rx={24} fill={C.karashi} stroke={C.line} strokeWidth={10} />
            <Okami x={0} y={300} s={1.0} mouth="open" brow={1} />
            <T x={0} y={-250} fontSize={70} fill={C.line}>おかみさん</T>
            {f >= b + 24 && <Big x={0} y={230} text="当選" size={170} s={sp(f, b + 24, 8, 200)} rot={-8} fill="#c2281c" />}
          </g>
        </g>
      )}
    </g>
  );
};
// 5. くじは当てられない
const Kuji: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.cream} />
    <Tag x={520} y={460} text="未来の知識" s={sp(f, S(9) + 4)} size={100} bg={C.karashi} />
    <T x={960} y={530} fontSize={220} fill={C.enji} opacity={ip(f, S(9) + 50, S(9) + 50 + 8, 0, 1)}>≠</T>
    <Tag x={1400} y={460} text="くじ運" s={sp(f, S(9) + 60)} size={100} bg={C.white} />
  </g>
);
// 6. 上場: 値がつかない → 初値160万円 → 1株買う
const Listing: React.FC<{f: number}> = ({f}) => {
  const buy = f >= S(12) - 4;
  return (
    <g>
      <Board f={f} down={false} title="1987年2月 NTT株 上場" />
      <rect x={360} y={330} width={1200} height={440} rx={24} fill={C.cream} stroke={C.line} strokeWidth={10} />
      {f < S(11) ? (
        <g><T x={960} y={470} fontSize={70} fill={C.line}>初日</T>{f >= half(10, 0.55) && <Big x={960} y={620} text="値段がつかない" size={130} s={sp(f, half(10, 0.55), 9, 180)} fill={C.enji} />}</g>
      ) : (
        <g><T x={960} y={470} fontSize={70} fill={C.line}>2日目の初値</T><Big x={960} y={630} text="160万円" size={200} s={sp(f, S(11) + 60, 9, 180)} fill={C.enji} /></g>
      )}
      {buy && <g><g transform={`translate(0,${Math.sin(f / 6) * 4})`}><You x={250} y={1080} s={1.2} arm={40} mouth="wavy" look={1} /></g><Tag x={1380} y={880} text="くやしいので 1株買う" s={sp(f, S(12) + 40)} size={62} bg={C.karashi} rot={-3} /></g>}
    </g>
  );
};
// 7. 318万円まで上がる → 売るわ → 上がりませんでした → 250万円
const PTS = [[0, 160], [0.12, 210], [0.25, 280], [0.36, 318], [0.5, 290], [0.68, 270], [0.85, 255], [1, 250]];
const Peak: React.FC<{f: number}> = ({f}) => {
  const k = f < S(16) ? ip(f, S(13) + 20, E(13) - 50, 0, 0.36, eo) : f < S(18) ? ip(f, S(16), E(16) + 30, 0.36, 0.6) : ip(f, S(18), E(18) - 40, 0.6, 1);
  const v = Math.round(graphVal(PTS, k));
  const talk = f >= S(14) - 4 && f < S(16) - 4;
  if (talk) {
    const a = half(14, 0.55), b = half(15, 0.45);
    return <Shop f={f} you={<You x={560} y={930} s={1.65} arm={f >= b ? 56 : -40} mouth={f >= b ? 'o' : 'smile'} look={1} />} okami={<Okami x={1380} y={930} s={1.65} mouth={f >= a && f < S(15) ? 'open' : 'smirk'} look={-1} />}
      extra={<g>
        <Tag x={980} y={620} text="NTT株 300万円" s={sp(f, S(14) + 10)} size={50} bg={C.karashi} />
        {f >= a && f < S(15) && <Bubble x={900} y={210} s={sp(f, a) * 1.1} text="もう十分、売るわ" tail="right" />}
        {f >= b && <Bubble x={850} y={210} s={sp(f, b) * 1.1} text="まだ上がります" tail="left" />}
      </g>} />;
  }
  const fog = f >= S(17) - 4 && f < S(18) - 4;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.green} />
      <Graph x={140} y={250} w={1200} h={650} pts={PTS} k={k} min={140} max={340} labels={[[0.07, '1987年2月'], [0.36, '4月']]} />
      <T x={1620} y={330} fontSize={60} fill={C.cream}>NTT株</T>
      <T x={1620} y={480} fontSize={130} fill={C.karashi} stroke={C.line} strokeWidth={14} paintOrder="stroke">{v}万円</T>
      {f >= E(13) - 50 && f < S(16) && <Tag x={1620} y={590} text="史上最高値" s={sp(f, E(13) - 50, 9, 180)} size={66} bg={C.enji} fg={C.cream} rot={-4} />}
      {f >= S(16) && f < S(17) - 4 && <Big x={800} y={200} text="上がりませんでした" size={110} s={sp(f, S(16) + 4, 9, 180)} fill={C.white} rot={-3} />}
      {fog && <g><ellipse cx={630} cy={330} rx={300} ry={150} fill={C.white} opacity={0.85} /><T x={630} y={370} fontSize={150} fill={C.line}>天井は？</T><Tag x={1620} y={590} text="日付を覚えていない" s={sp(f, S(17) + 80)} size={46} bg={C.white} /></g>}
      {f >= E(18) - 40 && <Tag x={1620} y={590} text="250万円で売却" s={sp(f, E(18) - 40, 9, 180)} size={58} bg={C.karashi} rot={-3} />}
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={1620} y={1080} s={1.2} arm={-60} mouth={f >= S(16) ? 'o' : 'smile'} sweat={f >= S(16) ? 1 : 0} slump={f >= S(16) ? 0.5 : 0} /></g>
    </g>
  );
};
// 8. 店は3つ
const Three: React.FC<{f: number}> = ({f}) => (
  <Lot f={f}>
    {[0, 1, 2].map((i) => <Container key={i} x={360 + i * 600} y={800} s={0.9 * sp(f, S(19) + 10 + i * 14)} c={['#3f7a78', '#c96a3a', '#5b7fa6'][i]} sign={`${i + 1}号店`} lit={f + i * 5} note={f + i * 9} />)}
    <Big x={960} y={250} text="店は3つに" size={150} s={sp(f, S(19) + 50, 9, 180)} fill={C.karashi} />
  </Lot>
);

const cuts: Cut[] = [[0, Come, {nw: false}], [S(4) - 4, Recommend], [S(5) - 4, Crowd, {nw: false}], [S(7) - 4, Lottery, {nw: false}], [S(9) - 4, Kuji, {nw: false}], [S(10) - 4, Listing, {nw: false}], [S(13) - 4, Peak], [S(19) - 4, Three]];
const nw = (f: number): NW => f < S(19) + 50 ? {value: '350万円', sub: 'と、ツケ 18万円', at: 0} : {value: '1,200万円', sub: 'と、おかみさんの勝ち誇った顔', at: S(19) + 50};
registerRoot(reg('Ep01D', makeMain(tl, 'voice_d.wav', cuts, nw), frames));

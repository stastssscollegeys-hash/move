// 1本目・章7（ライバル登場・銀行が土地を勧める）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_f.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL} from './kit';
import {Bag, Graph} from './charts';
import {Container, Lot} from './people';
import {Banker, Plot} from './land';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
const Q = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * 0.45;

// 1. ライバルが街じゅうに
const Rivals: React.FC<{f: number}> = ({f}) => {
  const n = f < S(2) ? 0 : Math.floor(ip(f, S(2) + 60, E(2), 0, 11));
  const old = f >= S(3) - 4;
  return (
    <Lot f={f}>
      <g opacity={old ? 0.55 : 1}><Container x={330} y={800} s={0.8} lit={f} note={old ? -1 : f} /></g>
      {Array.from({length: n}).map((_, i) => <Container key={i} x={760 + (i % 4) * 330 + (Math.floor(i / 4) % 2) * 60} y={560 + Math.floor(i / 4) * 170} s={0.5 * sp(f, S(2) + 60 + i * 9)} c={['#c96a3a', '#5b7fa6', '#8c6a9a', '#c96a8f'][i % 4]} sign={['ボックス', 'カラオケ', 'うたや', 'BOX'][i % 4]} lit={f + i * 5} />)}
      {f < S(2) && <Big x={1120} y={330} text="1988年 ライバル登場" size={130} s={sp(f, S(1) + 4, 9, 180)} fill={C.enji} />}
      {f >= S(2) && !old && <Tag x={1200} y={200} text="街じゅう カラオケボックス" s={sp(f, S(2) + 110)} size={70} bg={C.karashi} rot={-2} />}
      {old && <g><Stamp x={330} y={560} text="もう珍しくない" f={f} at={S(3) + 40} size={90} /><g transform={`translate(0,${Math.sin(f / 8) * 3})`}><You x={330} y={1070} s={1.0} arm={-60} mouth="wavy" slump={0.5} /></g></g>}
    </Lot>
  );
};
// 2. 銀行の人が来る
const BankVisit: React.FC<{f: number}> = ({f}) => {
  const talk = f >= S(5) - 2;
  const x = ip(f, S(4), S(4) + 50, 2200, 1380, eo);
  return <Shop f={f} you={<You x={560} y={930} s={1.65} arm={-50} mouth={talk ? 'o' : 'smile'} look={1} />}
    okami={<Banker x={x} y={930} s={1.5} box bow={talk ? 0.5 + Math.sin(f / 6) * 0.3 : 0} flip />}
    extra={<g>
      {!talk && f >= S(4) + 60 && <Tag x={1000} y={200} text="銀行の人" s={sp(f, S(4) + 60)} size={56} bg={C.white} />}
      {talk && f < S(5) + (E(5) - S(5)) * 0.5 && <Bubble x={960} y={200} s={sp(f, S(5))} text="社長、土地を買いませんか" tail="right" />}
      {talk && f >= S(5) + (E(5) - S(5)) * 0.5 && <Bubble x={1000} y={200} s={sp(f, S(5) + (E(5) - S(5)) * 0.5)} text="お金はお貸しします" tail="right" />}
    </g>} />;
};
// 3. 東京の土地が上がる
const LAND = [[0, 100], [0.3, 112], [0.55, 140], [0.8, 205], [1, 246]];
const LandUp: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(6) + 10, E(7) - 30, 0, 1);
  const ginza = f >= S(8) - 4;
  if (ginza) return (
    <g>
      <Rays f={f} bg={C.karashi} ray={C.cream} />
      <g transform={`translate(600,600) scale(${sp(f, S(8) + 4)})`}>
        <rect x={-160} y={-160} width={320} height={320} fill="#c9b07a" stroke={C.line} strokeWidth={10} />
        <T x={0} y={30} fontSize={90} fill={C.line}>1坪</T>
        <T x={0} y={240} fontSize={50} fill={C.line}>たたみ2枚ぶん</T>
      </g>
      <Big x={1280} y={420} text="1億2,000万円" size={150} s={sp(f, S(8) + 70, 8, 200)} fill={C.enji} rot={-4} />
      <Tag x={1280} y={640} text="銀座での取引" s={sp(f, S(8) + 20)} size={60} bg={C.white} />
    </g>
  );
  return (
    <g>
      <rect width="1920" height="1080" fill={C.green} />
      <Graph x={140} y={200} w={1150} h={700} pts={LAND} k={k} min={80} max={260} labels={[[0.06, '1985年'], [0.8, '1987年']]} />
      <T x={1600} y={300} fontSize={60} fill={C.cream}>東京圏の商業地</T>
      {f >= S(7) + 40 && <Big x={1600} y={520} text="＋76％" size={170} s={sp(f, S(7) + 90, 8, 200)} fill={C.karashi} rot={-5} />}
      {f >= S(7) + 40 && <Tag x={1590} y={720} text="1987年の1年だけで" s={sp(f, S(7) + 40)} size={44} bg={C.white} />}
    </g>
  );
};
// 4. 銀行は土地を担保にいくらでも貸す
const Lend: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.cream} />
    <Plot x={420} y={700} w={420} flag="担保" />
    <g transform={`translate(960,520) scale(${sp(f, S(9) + 30)})`}><polygon points="-120,-40 40,-40 40,-90 150,0 40,90 40,40 -120,40" fill={C.enji} stroke={C.line} strokeWidth={9} strokeLinejoin="round" /></g>
    {[0, 1, 2, 3, 4].map((i) => <Bag key={i} x={1300 + (i % 3) * 190} y={420 + Math.floor(i / 3) * 280} s={0.75 * sp(f, S(9) + 70 + i * 16)} />)}
    
    <Tag x={960} y={190} text="土地があれば いくらでも貸す" size={84} s={sp(f, S(9) + 100)} bg={C.karashi} />
  </g>
);
// 5. 2億円借りて土地を買う → 担保が上がってもっと借りられる
const Borrow: React.FC<{f: number}> = ({f}) => {
  const loop = f >= S(12) - 4;
  if (f < S(11) - 4) return (
    <g>
      <Rays f={f} bg={C.enji} ray={C.karashi} cy={620} />
      <g transform={`translate(0,${Math.sin(f / 4) * 6})`}><You x={620} y={1460} s={2.9} arm={64} mouth="smile" look={1} /></g>
      <Big x={1330} y={330} text="土地は" size={150} s={sp(f, S(10) + 60, 8, 200)} rot={-5} fill={C.white} />
      <Big x={1330} y={560} text="まだ上がる" size={170} s={sp(f, S(10) + 80, 8, 200)} rot={-5} fill={C.karashi} />
    </g>
  );
  if (!loop) return (
    <Lot f={f}>
      {[0, 1, 2].map((i) => <Plot key={i} x={420 + i * 520} y={930 - (i % 2) * 40} w={380} flag="あなたの" price={`${[9, 8, 10][i]},000万`} up={ip(f, S(11) + 120, E(11), 0, 0.5)} fade={sp(f, S(11) + 70 + i * 14)} />)}
      <Tag x={520} y={230} text="店の土地を担保に" s={sp(f, S(11) + 6)} size={60} bg={C.white} />
      <Big x={1250} y={250} text="2億円を借りる" size={140} s={sp(f, S(11) + 50, 9, 180)} fill={C.enji} rot={-3} />
    </Lot>
  );
  const ang = (f - S(12)) * 3;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <g transform="translate(960,540)">
        <circle r={300} fill="none" stroke={C.line} strokeWidth={10} strokeDasharray="40 24" transform={`rotate(${ang})`} />
        {['土地が上がる', '担保が上がる', 'もっと借りる', 'もっと買う'].map((t, i) => { const a = (i * 90 - 90) * Math.PI / 180; return <g key={i} transform={`translate(${Math.cos(a) * 420},${Math.sin(a) * 320}) scale(${sp(f, S(12) + 6 + i * 22)})`}><rect x={-210} y={-54} width={420} height={108} rx={16} fill={[C.karashi, C.white, C.enji, C.green][i]} stroke={C.line} strokeWidth={8} /><T x={0} y={22} fontSize={56} fill={i >= 2 ? C.cream : C.line}>{t}</T></g>; })}
        <g transform={`rotate(${ang * 1.5})`}><T x={0} y={40} fontSize={120} fill={C.enji}>↻</T></g>
      </g>
    </g>
  );
};
// 6. おかみさんの質問
const Ask: React.FC<{f: number}> = ({f}) => {
  const q1 = Q(13), q2 = Q(14), second = f >= S(14) - 2;
  return <Shop f={f} you={<You x={560} y={930} s={1.65} arm={second && f >= q2 ? 56 : -50} mouth={second && f >= q2 ? 'smile' : 'smile'} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={!second && f >= q1 ? 'open' : 'flat'} brow={1} look={-1} />}
    extra={<g>
      {!second && f >= q1 && <Bubble x={900} y={200} s={sp(f, q1) * 0.95} text="買う人がいなくなったら？" tail="right" />}
      {second && f >= q2 && <Bubble x={880} y={200} s={sp(f, q2) * 0.95} text="いつ終わるか知ってます" tail="left" />}
    </g>} />;
};

const cuts: Cut[] = [[0, Rivals], [S(4) - 4, BankVisit], [S(6) - 4, LandUp, {nw: false}], [S(9) - 4, Lend, {nw: false}], [S(10) - 4, Borrow, {nw: false}], [S(13) - 4, Ask]];
const nw = (f: number): NW => f < S(13) - 4 ? {value: '1,050万円', sub: 'と、胃薬', at: 0} : {value: '借金 2億円', sub: 'と、土地', at: S(13) - 4};
registerRoot(reg('Ep01F', makeMain(tl, 'voice_f.wav', cuts, nw), frames));

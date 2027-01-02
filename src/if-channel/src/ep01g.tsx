// 1本目・章8（1989年12月29日・期限の日）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_g.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, T, Tag, useTL} from './kit';
import {Graph, graphVal} from './charts';
import {Person} from './people';
import {NightCity} from './land';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
const Q = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id);

// 1. 街は浮かれている
const Party: React.FC<{f: number}> = ({f}) => (
  <NightCity f={f}>
    {[0, 1, 2, 3, 4, 5, 6].map((i) => <Person key={i} x={180 + i * 260} y={1090 + (i % 2) * 20} s={1.3} c={[C.enji, '#3a4a66', '#c96a8f', C.green, '#3a4a66', C.karashi, C.blue][i]} hair={i % 4} bob={f / 4 + i * 1.3} mouth={i % 2 ? 'o' : 'smile'} />)}
    {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => { const p = ((f * 2 + i * 40) % 300) / 300; return <rect key={i} x={200 + i * 210 + Math.sin(p * 9 + i) * 40} y={-40 + p * 1100} width={36} height={18} fill="#e8d8a8" stroke={C.line} strokeWidth={3} transform={`rotate(${p * 500} ${218 + i * 210} ${p * 1100})`} />; })}
    <Big x={960} y={260} text="街は浮かれています" size={120} s={sp(f, S(1) + 2, 9, 180)} fill={C.karashi} rot={-3} />
  </NightCity>
);
// 2. 日経平均 3万円 → 38,915円87銭
const NIK = [[0, 21000], [0.25, 26000], [0.5, 30159], [0.75, 34000], [1, 38915]];
const Nikkei: React.FC<{f: number}> = ({f}) => {
  const k = f < S(3) ? ip(f, S(2) + 10, E(2), 0, 0.5, eo) : ip(f, S(3) + 10, E(3) - 70, 0.5, 1, eo);
  const v = Math.round(graphVal(NIK, k));
  const peak = f >= E(3) - 70;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.enji} />
      <Graph x={120} y={200} w={1100} h={700} pts={NIK} k={k} min={18000} max={41000} labels={[[0.07, '1988年'], [0.5, '88年末'], [0.86, '89年12月29日']]} />
      <T x={1560} y={300} fontSize={64} fill={C.cream}>日経平均株価</T>
      <T x={1560} y={470} fontSize={120} fill={C.karashi} stroke={C.line} strokeWidth={14} paintOrder="stroke">{peak ? '38,915円' : `${v.toLocaleString()}円`}</T>
      {peak && <T x={1560} y={560} fontSize={70} fill={C.karashi} stroke={C.line} strokeWidth={10} paintOrder="stroke">87銭</T>}
      {f >= S(2) + 90 && f < S(3) && <Tag x={1560} y={660} text="初めて3万円超え" s={sp(f, S(2) + 90)} size={60} bg={C.white} rot={-3} />}
      {f >= S(4) - 2 && <g><Big x={1560} y={720} text="史上最高値" size={120} s={sp(f, S(4), 8, 200)} fill={C.white} rot={-4} /><Tag x={1560} y={880} text="このあと34年 超えられない" s={sp(f, S(4) + 50)} size={46} bg={C.karashi} /></g>}
    </g>
  );
};
// 3. 期限の日 → 計算
const Calc: React.FC<{f: number}> = ({f}) => {
  if (f < S(6) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#14181f" />
      <g transform={`translate(960,520) scale(${sp(f, S(5) + 2, 9, 170)})`}>
        <rect x={-330} y={-330} width={660} height={640} rx={20} fill={C.white} stroke={C.line} strokeWidth={12} />
        <rect x={-330} y={-330} width={660} height={150} rx={20} fill={C.enji} stroke={C.line} strokeWidth={12} />
        <T x={0} y={-226} fontSize={90} fill={C.cream}>1989年12月</T>
        <T x={0} y={150} fontSize={380} fill={C.line}>29</T>
        <T x={0} y={270} fontSize={70} fill={C.enji}>約束の期限</T>
      </g>
    </g>
  );
  const rows: [number, string, string, string][] = [[S(7), '土地', '3億2,000万円', C.line], [S(8), '借金', '−2億円', C.enji]];
  const done = f >= S(10) - 4;
  return (
    <g>
      <rect width="1920" height="1080" fill={done ? C.karashi : C.cream} />
      {done && <Rays f={f} bg={C.karashi} ray={C.cream} />}
      <g transform="translate(1260,0)">
        <rect x={-560} y={130} width={1120} height={760} rx={24} fill={C.white} stroke={C.line} strokeWidth={10} />
        <T x={0} y={230} fontSize={64} fill={C.line}>あなたの財産</T>
        {rows.map(([at, a, b, col], i) => f >= at && <g key={i} transform={`translate(0,${350 + i * 140}) scale(${sp(f, at + 4)})`}><T x={-360} y={0} fontSize={76} fill={C.line}>{a}</T><T x={170} y={0} fontSize={96} fill={col}>{b}</T></g>)}
        {f >= S(9) && <g><line x1={-480} y1={580} x2={480} y2={580} stroke={C.line} strokeWidth={9} /><g transform={`translate(0,740) scale(${sp(f, S(9) + 40, 8, 200)})`}><T x={0} y={0} fontSize={150} fill={C.enji}>1億2,000万円</T></g></g>}
      </g>
      <g transform={`translate(0,${done ? -Math.abs(Math.sin(f / 4)) * 40 : Math.sin(f / 7) * 4})`}><You x={300} y={1120} s={1.35} arm={done ? 70 : -50} mouth={done ? 'smile' : f >= S(9) ? 'o' : 'wavy'} look={1} /></g>
      {done && f < S(11) && <Big x={330} y={300} text="やった！" size={130} s={sp(f, S(10), 8, 220)} fill={C.white} rot={-6} />}
      {f >= S(11) && <g><Big x={340} y={240} text="億万長者" size={120} s={sp(f, S(11) + 100, 8, 220)} fill={C.white} rot={-6} /><Tag x={330} y={380} text="皿洗いから5年" s={sp(f, S(11) + 30)} size={56} bg={C.white} /></g>}
    </g>
  );
};
// 4. 食堂に報告
const Report: React.FC<{f: number}> = ({f}) => {
  const run = f < S(13) - 4;
  const q = Q(13), b = (E(13) - q) * 0.35 + q;
  const line = f >= S(16) - 2 ? 16 : f >= S(15) - 2 ? 15 : f >= S(14) - 2 ? 14 : 13;
  const youX = run ? ip(f, S(12), E(12), -300, 560, eo) : 560;
  return <Shop f={f} you={<g transform={`translate(0,${run ? -Math.abs(Math.sin(f / 3)) * 30 : 0})`}><You x={youX} y={930} s={1.65} arm={run || line === 13 && f < q ? 66 : -50} mouth={line === 14 || line === 16 ? 'wavy' : 'smile'} sweat={line >= 14 ? 1 : 0} slump={line >= 14 ? 0.5 : 0} look={1} /></g>}
    okami={<Okami x={1380} y={930} s={1.65} mouth={line === 13 && f >= q || line === 15 ? 'open' : 'smirk'} brow={line >= 13 && f >= b ? 1 : 0} look={-1} />}
    extra={<g>
      {line === 13 && f >= q && f < b && <Bubble x={1000} y={200} s={sp(f, q) * 1.2} text="おめでとう" tail="right" />}
      {line === 13 && f >= b && <Bubble x={920} y={200} s={sp(f, b)} text="その1億円、どこ？" tail="right" />}
      {line === 14 && <Bubble x={860} y={200} s={sp(f, S(14))} text="……土地の中です" tail="left" />}
      {line === 15 && <Bubble x={940} y={200} s={sp(f, S(15))} text="じゃあ、ツケは？" tail="right" />}
      {line === 16 && <Bubble x={930} y={200} s={sp(f, S(16)) * 1.2} text="……来月で" tail="left" />}
    </g>} />;
};

const cuts: Cut[] = [[0, Party, {nw: false}], [S(2) - 4, Nikkei, {nw: false}], [S(5) - 4, Calc, {nw: false}], [S(12) - 4, Report]];
const nw = (f: number): NW => f < S(12) - 4 ? null : f < S(15) ? {value: '1億2,000万円', sub: '帳簿の上では', at: S(12) - 4} : {value: '1億2,000万円', sub: 'と、ツケ 5年分', at: S(15)};
registerRoot(reg('Ep01G', makeMain(tl, 'voice_g.wav', cuts, nw), frames));

// 1本目・章6（知っているのに売ってしまう＝ブラックマンデー）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_e.json';
import {Bubble, C, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL} from './kit';
import {Bag, Board, Graph} from './charts';
import {Container, Lot, Person} from './people';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
const Q = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * 0.45;

// 1. もうけを株に入れる
const Invest: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(1) + 50, S(1) + 110, 0, 1, eo);
  return (
    <g>
      <Rays f={f} bg={C.green} ray={C.karashi} cy={620} />
      <Bag x={520 + k * 780} y={560 - Math.sin(k * Math.PI) * 220} s={1.1} />
      <g transform="translate(1400,600)"><rect x={-260} y={-40} width={520} height={300} rx={20} fill={C.cream} stroke={C.line} strokeWidth={9} /><T x={0} y={130} fontSize={110} fill={C.enji}>株</T></g>
      <g transform={`translate(0,${Math.sin(f / 5) * 5})`}><You x={380} y={1080} s={1.3} arm={60} mouth="smile" look={1} /></g>
      {f >= S(1) + 130 && <Big x={1150} y={170} text="何倍にもなる！" size={120} s={sp(f, S(1) + 130, 9, 180)} fill={C.white} rot={-4} />}
      {f >= S(2) - 2 && <Tag x={1400} y={400} text="1,000万円" s={sp(f, S(2), 9, 200)} size={100} bg={C.karashi} />}
    </g>
  );
};
// 2. 1987年10月20日 → 暴落
const NIK = [[0, 25746], [0.15, 25200], [0.3, 24600], [0.45, 23900], [0.6, 23100], [0.8, 22300], [1, 21910]];
const Crash: React.FC<{f: number}> = ({f}) => {
  if (f < S(4) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#14181f" />
      <Big x={960} y={420} text="1987年10月20日" size={180} s={sp(f, S(3) + 2, 8, 200)} fill={C.white} />
      <rect x={360} y={640} width={1200} height={10} fill={C.enji} transform={`scale(${ip(f, S(3) + 10, S(3) + 40, 0, 1)},1)`} style={{transformOrigin: '960px 645px'}} />
    </g>
  );
  const shake = f >= S(5) ? Math.sin(f * 2.1) * ip(f, S(5), S(5) + 50, 7, 0) : 0;
  const k = ip(f, S(5) + 6, S(5) + 110, 0, 1, eo);
  return (
    <g transform={`translate(${shake},${-shake})`}>
      <Board f={f} down title={f < S(5) - 4 ? 'ニューヨーク 大暴落 → 東京も売り一色' : '日経平均株価'} />
      {f >= S(5) - 4 && (
        <g>
          <Graph x={200} y={230} w={880} h={620} pts={NIK} k={k} min={21000} max={26500} color="#3f8fe0" labels={[[0.06, '前日'], [0.9, '10月20日']]} />
          <g transform={`translate(1480,420) scale(${sp(f, S(5) + 40, 9, 180)})`}><rect x={-300} y={-150} width={600} height={300} rx={20} fill={C.cream} stroke={C.line} strokeWidth={10} /><T x={0} y={-40} fontSize={70} fill={C.line}>1日で</T><T x={0} y={90} fontSize={130} fill="#2f6fc0">−3,836円</T></g>
          {f >= S(5) + 130 && <Tag x={1500} y={700} text="−14.9％" s={sp(f, S(5) + 130, 9, 200)} size={120} bg={C.enji} fg={C.cream} rot={-4} />}
          {f >= E(5) - 90 && <Tag x={1480} y={880} text="今も破られていない記録" s={sp(f, E(5) - 90)} size={50} bg={C.white} />}
        </g>
      )}
    </g>
  );
};
// 3. 150万円が消えた → 名前は知っていた／日付は覚えていない
const Loss: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(6) + 40, E(6) - 20, 0, 1);
  const name = f >= S(7) - 4;
  return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      {!name ? (
        <g>
          <Bag x={820} y={520} s={1.3 - k * 0.2} />
          {Array.from({length: 12}).map((_, i) => { const p = Math.max(0, k - i * 0.05); return <g key={i} transform={`translate(${900 + i * 40 + p * 500},${420 - Math.sin(p * 3) * 120 + p * 400}) rotate(${p * 300 + i * 30})`} opacity={p > 0 ? 1 - p * 0.8 : 0}><rect x={-44} y={-24} width={88} height={48} fill="#e8d8a8" stroke={C.line} strokeWidth={5} /></g>; })}
          <Big x={1400} y={300} text="−150万円" size={170} s={sp(f, S(6) + 90, 9, 180)} fill="#7fb4f0" rot={-3} />
          <Tag x={1400} y={470} text="1日で消えた" s={sp(f, S(6) + 110)} size={64} bg={C.white} />
        </g>
      ) : (
        <g>
          <Tag x={960} y={250} text="ブラックマンデー" s={sp(f, S(7) + 2, 9, 180)} size={120} bg={C.line} fg={C.cream} />
          {f >= S(7) + 50 && <g transform={`translate(480,500) scale(${sp(f, S(7) + 50)})`}><circle r={90} fill={C.green} stroke={C.line} strokeWidth={9} /><path d="M-40,0 l30,32 l56,-66" fill="none" stroke={C.cream} strokeWidth={18} strokeLinecap="round" strokeLinejoin="round" /><T x={0} y={170} fontSize={60} fill={C.cream}>名前は知っていた</T></g>}
          {f >= S(8) + 10 && <g transform={`translate(1440,500) scale(${sp(f, S(8) + 10)})`}><circle r={90} fill={C.enji} stroke={C.line} strokeWidth={9} /><path d="M-40,-40 L40,40 M40,-40 L-40,40" stroke={C.cream} strokeWidth={18} strokeLinecap="round" /><T x={0} y={170} fontSize={60} fill={C.cream}>何年の何月かは…</T></g>}
        </g>
      )}
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={name ? 960 : 330} y={1090} s={1.2} arm={-60} mouth="o" sweat={1} slump={0.6} /></g>
    </g>
  );
};
// 4. 落ち着いて考えれば（天井は2年先）
const Calm: React.FC<{f: number}> = ({f}) => {
  const X = (y: number) => 260 + ((y - 1985) / 5) * 1400;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <line x1={X(1985)} y1={560} x2={X(1990)} y2={560} stroke={C.line} strokeWidth={10} />
      {[1985, 1986, 1987, 1988, 1989, 1990].map((y) => <g key={y}><line x1={X(y)} y1={540} x2={X(y)} y2={580} stroke={C.line} strokeWidth={8} /><T x={X(y)} y={640} fontSize={44} fill={C.line}>{y}</T></g>)}
      <g transform={`translate(${X(1987.8)},560) scale(${sp(f, S(9) + 10)})`}><circle r={26} fill="#3f8fe0" stroke={C.line} strokeWidth={7} /><T x={0} y={-60} fontSize={54} fill="#2f6fc0">いまここ</T></g>
      {f >= S(9) + 90 && <g transform={`translate(${X(1989.95)},560) scale(${sp(f, S(9) + 90, 9, 180)})`}><polygon points="0,-40 34,26 -34,26" fill={C.enji} stroke={C.line} strokeWidth={7} strokeLinejoin="round" /><T x={0} y={-70} fontSize={60} fill={C.enji}>バブルの天井</T></g>}
      {f >= S(9) + 110 && <g><path d={`M${X(1987.8) + 40},470 Q${X(1988.9)},360 ${X(1989.95) - 40},470`} fill="none" stroke={C.line} strokeWidth={7} strokeDasharray="18 14" /><Tag x={X(1988.9)} y={350} text="まだ2年も先" s={sp(f, S(9) + 110)} size={70} bg={C.karashi} /></g>}
      <Tag x={960} y={190} text="落ち着いて考えれば…" size={80} s={sp(f, S(9) + 2)} bg={C.white} />
    </g>
  );
};
// 5. こわい: テレビ・証券会社の人・客が半分
const Fear: React.FC<{f: number}> = ({f}) => {
  const a = S(10), seg = (E(10) - a) / 3;
  const p = f < a + seg ? 0 : f < a + seg * 2 ? 1 : 2;
  return (
    <g>
      <rect width="1920" height="1080" fill="#1d2538" />
      {p === 0 && <g transform="translate(960,520)"><rect x={-560} y={-360} width={1120} height={720} rx={40} fill={C.wood} stroke={C.line} strokeWidth={12} /><rect x={-500} y={-300} width={820} height={600} rx={50} fill="#cfe8df" stroke={C.line} strokeWidth={10} /><circle cx={440} cy={-180} r={50} fill={C.cream} stroke={C.line} strokeWidth={8} /><circle cx={440} cy={-20} r={50} fill={C.cream} stroke={C.line} strokeWidth={8} /><Big x={-90} y={-20} text="恐慌だ" size={220} s={sp(f, a + 6, 8, 200)} fill={C.enji} rot={-5} /><T x={-90} y={200} fontSize={60} fill={C.line}>ニュース速報</T></g>}
      {p === 1 && <g><Board f={f} down title="証券会社" /><g transform={`translate(${Math.sin(f * 1.3) * 5},0)`}><Person x={960} y={1120} s={2.6} c="#3a4a66" hair={0} mouth="o" /></g><ellipse cx={960} cy={600} rx={170} ry={165} fill="#7fb4f0" opacity={0.45} /><Tag x={1450} y={420} text="顔が青い" s={sp(f, a + seg + 6)} size={80} bg={C.white} rot={4} /></g>}
      {p === 2 && <Lot f={f} night><Container x={1250} y={800} s={1.25} lit={f} />{[0, 1, 2, 3, 4, 5].map((i) => <g key={i} opacity={i >= 3 ? ip(f, a + seg * 2 + 20, a + seg * 2 + 50, 1, 0.12) : 1}><Person x={820 - i * 120} y={1060} s={1.1} c={[C.blue, C.enji, '#5b6470', C.green, '#c96a3a', '#8c6a9a'][i]} hair={i % 4} mouth="flat" /></g>)}<Big x={560} y={280} text="客は半分に" size={140} s={sp(f, a + seg * 2 + 40, 9, 180)} fill={C.white} rot={-3} /></Lot>}
    </g>
  );
};
// 6. 全部、売る
const Sell: React.FC<{f: number}> = ({f}) => (
  <g>
    <Rays f={f} bg="#3a4a66" ray="#1d2538" cy={620} />
    <g transform={`translate(${Math.sin(f * 1.7) * 6},0)`}><You x={620} y={1460} s={2.9} arm={60} mouth="o" sweat={1} look={1} /></g>
    <g transform={`translate(1330,470) rotate(-6) scale(${sp(f, S(11) + 40, 8, 220)})`}><rect x={-330} y={-170} width={660} height={340} rx={30} fill="#c2281c" stroke={C.line} strokeWidth={12} /><T x={0} y={60} fontSize={200} fill={C.white}>売</T></g>
    <Big x={1330} y={790} text="全部、売る" size={130} s={sp(f, S(11) + 70, 9, 180)} fill={C.white} />
  </g>
);
// 7. 1年後、4割近く上がっていた
const AFT = [[0, 21910], [0.2, 22800], [0.4, 24500], [0.6, 26800], [0.8, 28300], [1, 30100]];
const After: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(12) + 30, E(12) - 40, 0, 1, eo);
  return (
    <g>
      <rect width="1920" height="1080" fill={C.green} />
      <Graph x={140} y={200} w={1200} h={700} pts={AFT} k={k} min={20000} max={31500} labels={[[0.07, '売った日'], [0.93, '1年後']]} />
      <Tag x={420} y={760} text="あなたが売った所" s={sp(f, S(12) + 10)} size={44} bg={C.white} />
      {f >= E(12) - 60 && <Big x={1620} y={360} text="＋約4割" size={150} s={sp(f, E(12) - 60, 9, 180)} fill={C.karashi} rot={-4} />}
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={1620} y={1080} s={1.2} arm={-60} mouth="wavy" sweat={1} slump={0.7} /></g>
    </g>
  );
};
// 8. おかみさんのひと言 → 知っているのと信じきれるのは別
const Okotoba: React.FC<{f: number}> = ({f}) => {
  if (f >= S(14) - 4) return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <Tag x={520} y={460} text="知っている" s={sp(f, S(14) + 4)} size={100} bg={C.karashi} />
      <T x={960} y={530} fontSize={220} fill={C.enji} opacity={ip(f, S(14) + 50, S(14) + 50 + 8, 0, 1)}>≠</T>
      <Tag x={1400} y={460} text="信じきれる" s={sp(f, S(14) + 60)} size={100} bg={C.white} />
    </g>
  );
  const q = Q(13);
  return <Shop f={f} you={<You x={560} y={930} s={1.65} arm={-50} mouth="wavy" slump={0.6} sweat={f >= q ? 1 : 0} look={1} />} okami={<Okami x={1380} y={930} s={1.65} mouth={f >= q ? 'open' : 'flat'} brow={1} look={-1} />}
    extra={f >= q ? <Bubble x={860} y={210} s={sp(f, q)} text="未来、知ってるんじゃ？" tail="right" /> : null} />;
};

const cuts: Cut[] = [[0, Invest], [S(3) - 4, Crash, {nw: false}], [S(6) - 4, Loss], [S(9) - 4, Calm, {nw: false}], [S(10) - 4, Fear, {nw: false}], [S(11) - 4, Sell, {nw: false}], [S(12) - 4, After, {nw: false}], [S(13) - 4, Okotoba]];
const nw = (f: number): NW => f < S(6) + 90 ? {value: '1,200万円', at: 0} : f < S(13) - 4 ? {value: '1,050万円', at: S(6) + 90} : {value: '1,050万円', sub: 'と、胃薬', at: S(13) - 4};
registerRoot(reg('Ep01E', makeMain(tl, 'voice_e.wav', cuts, nw), frames));

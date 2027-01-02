// 1本目・章9（知っていたのに、全部なくす）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_h.json';
import {C, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, sp, Stamp, T, Tag, useTL} from './kit';
import {Board, Graph} from './charts';
import {Container, Lot, Person} from './people';
import {Banker, Plot} from './land';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
const Q = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * 0.4;

// 1. 知っていた → 「来たな」
const Knew: React.FC<{f: number}> = ({f}) => {
  if (f < S(2) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={480} y={1130} s={1.5} arm={-50} mouth="smile" look={1} /></g>
      <g transform={`translate(1300,460) scale(${sp(f, S(1) + 40)})`}><circle r={230} fill="#f3b6c9" stroke={C.line} strokeWidth={10} /><ellipse cx={-70} cy={-80} rx={50} ry={30} fill={C.white} opacity={0.7} /><T x={0} y={36} fontSize={110} fill={C.line}>バブル</T></g>
      <Tag x={1300} y={800} text="はじけることは知っていた" s={sp(f, S(1) + 70)} size={60} bg={C.white} />
    </g>
  );
  return (
    <g>
      <Board f={f} down title="1990年 年明け 株が下がり始める" />
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={480} y={1130} s={1.5} arm={60} mouth="smile" look={1} /></g>
      <Big x={1300} y={480} text="来たな" size={240} s={sp(f, E(2) - 40, 8, 220)} fill={C.karashi} rot={-6} />
    </g>
  );
};
// 2. でも土地は下がらない（株より1年以上あと）
const STK = [[0, 100], [0.2, 88], [0.45, 72], [0.7, 60], [1, 58]];
const LND = [[0, 100], [0.3, 108], [0.6, 114], [0.8, 112], [1, 98]];
const LandHolds: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(3) + 10, E(4) - 30, 0, 1);
  const X = (t: number) => 260 + t * 1100, Y = (v: number) => 860 - ((v - 50) / 70) * 600;
  const line = (pts: number[][]) => pts.filter(([t]) => t <= k).map(([t, v]) => `${X(t)},${Y(v)}`).join(' ');
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <path d="M260,230 V860 H1400" fill="none" stroke={C.line} strokeWidth={7} />
      <polyline points={line(STK)} fill="none" stroke="#3f8fe0" strokeWidth={14} strokeLinejoin="round" strokeLinecap="round" />
      <polyline points={line(LND)} fill="none" stroke={C.enji} strokeWidth={14} strokeLinejoin="round" strokeLinecap="round" />
      <T x={260} y={920} fontSize={40} fill={C.line}>1990年</T><T x={1360} y={920} fontSize={40} fill={C.line}>1991年〜</T>
      <Tag x={1600} y={700} text="株" s={sp(f, S(3) + 20)} size={70} bg="#3f8fe0" fg={C.white} />
      <Tag x={1600} y={330} text="土地" s={sp(f, S(3) + 50)} size={70} bg={C.enji} fg={C.cream} />
      {f >= S(3) + 90 && f < S(4) && <Big x={820} y={240} text="まだ上がっている" size={100} s={sp(f, S(3) + 90)} fill={C.enji} rot={-3} />}
      {f >= S(4) + 40 && <Tag x={820} y={240} text="土地の天井は 株より1年以上あと" s={sp(f, S(4) + 40)} size={58} bg={C.karashi} />}
    </g>
  );
};
// 3. もう少し上がってから売ろう
const Greed: React.FC<{f: number}> = ({f}) => {
  const q = Q(5);
  return (
    <g>
      <Rays f={f} bg={C.green} ray={C.karashi} cy={620} />
      <g transform={`translate(0,${Math.sin(f / 5) * 5})`}><You x={620} y={1460} s={2.9} arm={-56} mouth="smile" look={1} /></g>
      {[0, 1, 2].map((i) => <circle key={i} cx={960 + i * 50} cy={560 - i * 60} r={16 + i * 9} fill={C.cream} stroke={C.line} strokeWidth={6} />)}
      {f >= q && <g transform={`translate(1350,330) scale(${sp(f, q)})`}><ellipse rx={470} ry={210} fill={C.cream} stroke={C.line} strokeWidth={10} /><T x={0} y={-20} fontSize={76} fill={C.line}>もう少し</T><T x={0} y={80} fontSize={76} fill={C.enji}>上がってから売ろう</T></g>}
    </g>
  );
};
// 4. 3月27日の通達 → 買い手が借りられない → 売れない
const Tsutatsu: React.FC<{f: number}> = ({f}) => {
  if (f < S(7) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#14181f" />
      <Big x={960} y={200} text="1990年3月27日" size={130} s={sp(f, S(6) + 2, 8, 200)} fill={C.white} />
      <g transform={`translate(960,${620 + (1 - sp(f, S(6) + 40, 12, 120)) * 700}) rotate(-3)`}>
        <rect x={-420} y={-250} width={840} height={500} fill="#f3ead2" stroke={C.line} strokeWidth={10} />
        <T x={0} y={-130} fontSize={90} fill={C.line}>通 達</T>
        <T x={0} y={0} fontSize={62} fill={C.line}>不動産向けの貸し出しを</T>
        <T x={0} y={90} fontSize={62} fill={C.enji}>抑えること</T>
        <circle cx={300} cy={150} r={56} fill="none" stroke="#c2281c" strokeWidth={9} />
      </g>
    </g>
  );
  const noSale = f >= S(8) - 4;
  return (
    <Lot f={f}>
      <Plot x={520} y={940} w={460} flag="売り地" price="下がらず" up={0.3} />
      <Person x={1150} y={1060} s={1.5} c={C.blue} hair={0} mouth="flat" />
      <g transform="translate(1560,760)"><rect x={-200} y={-330} width={400} height={330} fill="#d8d8c8" stroke={C.line} strokeWidth={9} /><path d="M-240,-330 L0,-450 L240,-330 Z" fill="#bfbfae" stroke={C.line} strokeWidth={9} strokeLinejoin="round" /><T x={0} y={-350} fontSize={60} fill={C.line}>銀行</T>{[0, 1, 2].map((i) => <rect key={i} x={-150 + i * 120} y={-290} width={60} height={290} fill="#efefe2" stroke={C.line} strokeWidth={6} />)}</g>
      <Stamp x={1560} y={560} text="貸せません" f={f} at={S(7) + 60} size={100} />
      {f >= S(7) + 100 && !noSale && <Tag x={700} y={240} text="買いたい人が 借りられない" s={sp(f, S(7) + 100)} size={66} bg={C.white} rot={-2} />}
      {noSale && <Big x={800} y={260} text="下がってないのに 売れない" size={100} s={sp(f, S(8) + 20, 9, 180)} fill={C.enji} rot={-3} />}
    </Lot>
  );
};
// 5. 金利6% → 利息が増える
const RATE = [[0, 2.5], [0.25, 3.25], [0.45, 4.25], [0.65, 5.25], [1, 6.0]];
const Rate: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(9) + 20, E(9) - 20, 0, 1, eo);
  const n = Math.floor(ip(f, S(10) + 60, E(10), 0, 7));
  if (f < S(10) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      <Graph x={140} y={220} w={1100} h={680} pts={RATE} k={k} min={2} max={6.6} color="#e0503f" labels={[[0.09, '1989年5月'], [0.86, '1990年8月30日']]} />
      <T x={1580} y={320} fontSize={64} fill={C.cream}>日本銀行の金利</T>
      <Big x={1580} y={540} text="6％" size={260} s={sp(f, E(9) - 50, 8, 200)} fill={C.karashi} />
    </g>
  );
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <Tag x={520} y={200} text="借金 2億円" s={sp(f, S(10) + 4)} size={90} bg={C.enji} fg={C.cream} />
      <Tag x={1350} y={200} text="金利 ＋1％ごとに" s={sp(f, S(10) + 40)} size={66} bg={C.white} />
      {Array.from({length: n}).map((_, i) => <g key={i} transform={`translate(${330 + (i % 4) * 400},${470 + Math.floor(i / 4) * 240}) scale(${sp(f, S(10) + 60 + i * ((E(10) - S(10) - 60) / 7))})`}><rect x={-170} y={-70} width={340} height={140} rx={14} fill={C.karashi} stroke={C.line} strokeWidth={8} /><T x={0} y={24} fontSize={62} fill={C.line}>年200万円</T></g>)}
      <Big x={1340} y={760} text="利息が増える" size={100} s={sp(f, E(10) - 50)} fill={C.enji} rot={-3} />
    </g>
  );
};
// 6. 店のもうけ半分 → 払えない
const CantPay: React.FC<{f: number}> = ({f}) => {
  const no = f >= S(12) - 4;
  return (
    <Lot f={f} night>
      <Container x={1250} y={800} s={1.25} lit={no ? 0 : f} />
      {[0, 1].map((i) => <Person key={i} x={820 - i * 130} y={1060} s={1.1} c={[C.blue, C.enji][i]} hair={i} mouth="flat" />)}
      {[0, 1, 2].map((i) => <Container key={i} x={260 + i * 330} y={600} s={0.45} c={['#c96a3a', '#8c6a9a', '#c96a8f'][i]} sign="BOX" lit={f + i * 7} note={f + i * 11} />)}
      {!no && <Tag x={620} y={240} text="ライバルだらけ もうけ半分" s={sp(f, S(11) + 40)} size={66} bg={C.white} rot={-2} />}
      {no && <g><rect width="1920" height="1080" fill="#14181f" opacity={0.6} /><Big x={960} y={300} text="利息が払えません" size={170} s={sp(f, S(12) + 2, 8, 220)} fill="#e0503f" rot={-3} /><g transform={`translate(0,${Math.sin(f * 1.5) * 4})`}><You x={960} y={1110} s={1.25} arm={-60} mouth="o" sweat={1} slump={0.8} /></g></g>}
    </Lot>
  );
};
// 7. 銀行の人（菓子折りなし）→ 土地は銀行のもの
const Seize: React.FC<{f: number}> = ({f}) => {
  const take = f >= S(14) - 4;
  if (!take) return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      <Banker x={ip(f, S(13), S(13) + 50, 2300, 1100, eo)} y={1180} s={2} cold flip />
      {f >= S(13) + 70 && <g transform={`translate(520,520) scale(${sp(f, S(13) + 70)})`}><rect x={-90} y={-50} width={180} height={100} fill="#c9a3c9" stroke={C.line} strokeWidth={7} opacity={0.5} /><path d="M-130,-90 L130,90 M130,-90 L-130,90" stroke="#c2281c" strokeWidth={18} strokeLinecap="round" /><T x={0} y={170} fontSize={64} fill={C.cream}>菓子折りなし</T></g>}
    </g>
  );
  return (
    <Lot f={f}>
      {[0, 1, 2].map((i) => { const c = f >= S(14) + 30 + i * 22; return <Plot key={i} x={420 + i * 520} y={930 - (i % 2) * 40} w={380} flag={c ? '銀行の' : 'あなたの'} flagC={c ? '#3a4a66' : C.enji} />; })}
      <Big x={960} y={280} text="全部、銀行のもの" size={140} s={sp(f, S(14) + 90, 8, 200)} fill={C.enji} rot={-3} />
    </Lot>
  );
};
// 8. あなたは正しかった → 期限と日付
const Right: React.FC<{f: number}> = ({f}) => {
  if (f >= S(17) - 4) return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <Tag x={520} y={400} text="借りたお金" s={sp(f, S(17) + 4)} size={90} bg={C.enji} fg={C.cream} />
      <Tag x={520} y={560} text="期限がある" s={sp(f, S(17) + 50)} size={70} bg={C.white} />
      <Tag x={1400} y={400} text="あなたの記憶" s={sp(f, S(17) + 110)} size={90} bg={C.karashi} />
      <Tag x={1400} y={560} text="日付がない" s={sp(f, S(17) + 150)} size={70} bg={C.white} />
    </g>
  );
  return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      <Big x={1060} y={200} text="あなたは正しかった" size={120} s={sp(f, S(15) + 40, 9, 180)} fill={C.karashi} />
      {[['バブルははじける', S(16) + 4], ['土地は株より長く持つ', S(16) + 80]].map(([t, at], i) => f >= (at as number) && <g key={i} transform={`translate(1100,${420 + i * 170}) scale(${sp(f, at as number)})`}><circle cx={-470} cy={0} r={54} fill={C.green} stroke={C.line} strokeWidth={8} /><path d="M-496,0 l18,20 l34,-40" fill="none" stroke={C.cream} strokeWidth={12} strokeLinecap="round" strokeLinejoin="round" /><T x={40} y={26} fontSize={80} fill={C.cream}>{t as string}</T></g>)}
      <g transform={`translate(0,${Math.sin(f / 7) * 4})`}><You x={300} y={1100} s={1.2} arm={-60} mouth="wavy" slump={0.8} /></g>
    </g>
  );
};

const cuts: Cut[] = [[0, Knew, {nw: false}], [S(3) - 4, LandHolds, {nw: false}], [S(5) - 4, Greed], [S(6) - 4, Tsutatsu, {nw: false}], [S(9) - 4, Rate, {nw: false}], [S(11) - 4, CantPay, {nw: false}], [S(13) - 4, Seize, {nw: false}], [S(15) - 4, Right, {nw: false}]];
const nw = (f: number): NW => ({value: '1億2,000万円', sub: '帳簿の上では', at: 0});
registerRoot(reg('Ep01H', makeMain(tl, 'voice_h.wav', cuts, nw), frames));

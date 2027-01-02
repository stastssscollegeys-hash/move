// 1本目・章10（結論・食堂に戻る・「だから、これ、誰？」）
import React from 'react';
import {Easing, registerRoot} from 'remotion';
import tl from '../ep01/public/timeline_i.json';
import {Bubble, C, Note, Okami, You} from './parts';
import {Big, Cut, ip, makeMain, NW, Rays, reg, Shop, sp, Stamp, T, Tag, useTL} from './kit';
import {Person} from './people';
import {Banker} from './land';

const {S, E, frames} = useTL(tl);
const eo = Easing.out(Easing.cubic);
const Q = (id: number) => (tl.lines[id - 1] as {q?: number}).q ?? S(id) + (E(id) - S(id)) * 0.45;

// 1. 食堂に戻る → 黙ってとんかつ定食 → 気づく
const Back: React.FC<{f: number}> = ({f}) => {
  const served = f >= S(2) + (E(2) - S(2)) * 0.55;
  const notice = f >= S(3) - 2;
  return <Shop f={f} tray={served} z={ip(f, 0, S(2), 1.1, 1)}
    you={<You x={ip(f, S(1), S(1) + 60, -300, 560, eo)} y={930} s={1.65} arm={-50} mouth={notice ? 'o' : 'wavy'} slump={notice ? 0.2 : 0.8} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth="flat" cross={!served} look={-1} />}
    extra={<g>
      {f >= S(2) + 20 && !served && <g transform={`translate(1000,230) scale(${sp(f, S(2) + 20)})`} opacity={0.55}><ellipse rx={330} ry={90} fill={C.white} stroke={C.line} strokeWidth={7} strokeDasharray="16 12" /><T x={0} y={22} fontSize={54} fill={C.line}>だから言ったでしょ</T><path d="M-300,-70 L300,70" stroke="#c2281c" strokeWidth={12} strokeLinecap="round" /></g>}
      {served && !notice && <Tag x={1000} y={240} text="黙って、とんかつ定食" s={sp(f, S(2) + (E(2) - S(2)) * 0.55)} size={64} bg={C.karashi} rot={-2} />}
      {notice && <T x={620} y={330} fontSize={150} fill={C.enji} stroke={C.white} strokeWidth={14} paintOrder="stroke">！</T>}
    </g>} />;
};
// 2. この店にも土地を売ってくれという人が来ていた → 全部断っていた
const Refused: React.FC<{f: number}> = ({f}) => {
  const q = Q(5), say = f >= S(5) - 2 && f >= q;
  const n = Math.floor(ip(f, S(4) + 40, E(4), 0, 3));
  return <Shop f={f}
    back={<g opacity={0.9}>{Array.from({length: n}).map((_, i) => <g key={i} transform={`translate(${ip(f, S(5), S(5) + 40 + i * 10, 0, -900 - i * 200, eo)},0)`}><Banker x={900 + i * 130} y={930} s={0.95 - i * 0.08} box /></g>)}</g>}
    you={<You x={560} y={930} s={1.65} arm={-50} mouth={say ? 'smile' : 'o'} look={1} />} tray
    okami={<Okami x={1380} y={930} s={1.65} mouth={say ? 'open' : 'flat'} brow={say ? 0 : 1} look={-1} />}
    extra={<g>
      {f < S(5) - 2 && <Tag x={1000} y={200} text="この5年、何度も来ていた" s={sp(f, S(4) + 30)} size={50} bg={C.white} rot={-2} />}
      {f >= S(5) - 2 && !say && <Stamp x={1000} y={330} text="全部お断り" f={f} at={S(5) + 6} size={120} />}
      {say && <Bubble x={900} y={200} s={sp(f, q) * 0.9} text="あんた、どこで食べるのよ" tail="right" />}
    </g>} />;
};
// 3. 問い → なれます → ただし
const Answer: React.FC<{f: number}> = ({f}) => {
  if (f < S(7) - 4) return (
    <g>
      <rect width="1920" height="1080" fill="#14181f" />
      <T x={960} y={330} fontSize={70} fill={C.cream} opacity={ip(f, S(6), S(6) + 15, 0, 1)}>記憶を持ったまま1985年の日本で目覚めたら</T>
      <Big x={960} y={560} text="億万長者になれるか？" size={150} s={sp(f, S(6) + 90, 9, 170)} fill={C.karashi} />
    </g>
  );
  const but = f >= S(8) - 4;
  return (
    <g>
      <Rays f={f} bg={but ? '#3a4a66' : C.karashi} ray={but ? '#2a3550' : C.cream} />
      <Big x={960} y={but ? 220 : 400} text="なれます" size={but ? 140 : 280} s={sp(f, S(7) + 2, 8, 220)} fill={C.white} rot={-4} />
      {!but && f >= S(7) + 50 && <Tag x={960} y={680} text="期限の日、1億2,000万円" s={sp(f, S(7) + 50)} size={76} bg={C.white} />}
      {but && <g>
        <Tag x={960} y={420} text="ただし" s={sp(f, S(8) + 2)} size={80} bg={C.enji} fg={C.cream} />
        <Tag x={620} y={620} text="その日のうちに土地を全部売る" s={sp(f, S(8) + 40)} size={58} bg={C.white} rot={-2} />
        <Tag x={1300} y={780} text="借金を返す" s={sp(f, S(8) + 110)} size={70} bg={C.white} rot={2} />
      </g>}
    </g>
  );
};
// 4. 必要だったのは知識ではなく、やめる勇気
const Lesson: React.FC<{f: number}> = ({f}) => {
  const c = f >= S(10) - 4, d = f >= S(11) - 4;
  return (
    <g>
      <rect width="1920" height="1080" fill={C.cream} />
      <g opacity={c ? 0.35 : 1}><Tag x={960} y={250} text="何が上がるかの知識" s={sp(f, S(9) + 30)} size={90} bg={C.karashi} /></g>
      {f >= E(9) - 50 && <g transform={`translate(960,250) scale(${sp(f, E(9) - 50)})`}><path d="M-480,0 H480" stroke="#c2281c" strokeWidth={16} strokeLinecap="round" /></g>}
      {c && <Tag x={960} y={470} text="上がっている最中に" size={84} s={sp(f, S(10) + 4)} bg={C.white} />}
      {c && <Big x={960} y={670} text="全部やめる勇気" size={190} s={sp(f, S(10) + 70, 8, 200)} fill={C.enji} rot={-3} />}
      {d && <Tag x={960} y={850} text="未来を知っていても、手に入らない" s={sp(f, S(11) + 30)} size={60} bg={C.white} />}
    </g>
  );
};
// 5. 財布を開ける → 1万円札 → 光にかざして返す → 「だから、これ、誰？」
const Last: React.FC<{f: number}> = ({f}) => {
  const note = f >= S(13) - 2, look = f >= S(14) - 2, say = f >= S(15) - 2, end = f >= S(16) - 4;
  if (note && !look) return (
    <g>
      <Rays f={f} bg={C.green} ray={C.karashi} />
      <g transform={`translate(960,540) rotate(-5) scale(${sp(f, S(13), 11, 120) * 3.4})`}><g transform="translate(-130,-62)"><Note /></g></g>
      <Tag x={1180} y={170} text="あの日、未来から持ってきた1万円札" s={sp(f, S(13) + 40)} size={60} bg={C.white} />
    </g>
  );
  if (end) return (
    <g>
      <rect width="1920" height="1080" fill="#14181f" />
      <g transform={`translate(960,380) rotate(-4) scale(${2.4})`}><g transform="translate(-130,-62)"><Note /></g></g>
      <Big x={960} y={760} text="あと34年" size={170} s={sp(f, S(16) + 90, 9, 180)} fill={C.karashi} />
      
    </g>
  );
  const up = look ? ip(f, S(14) + 20, S(14) + 50, 0, 1, eo) : 0;
  return <Shop f={f} tray z={say ? ip(f, S(15), S(15) + 40, 1, 1.1) : 1}
    you={<You x={560} y={930} s={1.65} arm={note || look ? 10 : -30} note={!look && f >= S(12) + 80} mouth={say ? 'wavy' : 'smile'} sweat={say ? 1 : 0} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={say ? 'open' : 'flat'} cross={!look} hold={look ? up : -1} brow={say ? 1 : 0} look={say ? -1 : 0} />}
    extra={<g>
      {!look && <Tag x={1000} y={240} text="5年分のツケを返そう" s={sp(f, S(12) + 20)} size={64} bg={C.white} rot={-2} />}
      {look && !say && <g opacity={up}><path d="M1500,140 L1380,520 L1620,520 Z" fill="#fff6c8" opacity={0.35} /></g>}
      {say && <Bubble x={900} y={200} s={sp(f, S(15)) * 1.1} text="だから、これ、誰？" tail="right" />}
    </g>} />;
};

const cuts: Cut[] = [[0, Back], [S(4) - 4, Refused], [S(6) - 4, Answer, {nw: false}], [S(9) - 4, Lesson, {nw: false}], [S(12) - 4, Last]];
const nw = (f: number): NW => f >= S(16) - 4 ? null : {value: '0円', sub: 'と、ツケ 5年分', at: 0};
registerRoot(reg('Ep01I', makeMain(tl, 'voice_i.wav', cuts, nw), frames));

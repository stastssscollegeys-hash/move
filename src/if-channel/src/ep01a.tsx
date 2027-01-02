// 1本目・章0〜1（目覚め〜「これ、誰？」〜皿洗い）。時刻は ep01/public/timeline_a.json（声の長さから作る）に合わせる
import React from 'react';
import {AbsoluteFill, Audio, Composition, Easing, interpolate, registerRoot, spring, staticFile, useCurrentFrame} from 'remotion';
import tl from '../ep01/public/timeline_a.json';
import {Bubble, C, Counter, FONT, NetWorth, Note, Okami, PaperDefs, PaperOverlay, Teishoku, You} from './parts';
import {CounterItems, Shokudo} from './shokudo';

const FPS = 30;
const TL = (tl as any).lines as {id: number; text: string; start: number; end: number}[];
const S = (id: number) => TL[id - 1].start;
const E = (id: number) => TL[id - 1].end;
const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const ip = (f: number, a: number, b: number, x: number, y: number, ease?: (n: number) => number) => interpolate(f, [a, Math.max(b, a + 1)], [x, y], {...cl, easing: ease});
const sp = (f: number, at: number, d = 11, st = 140) => spring({frame: f - at, fps: FPS, config: {damping: d, stiffness: st}});
const T = (p: React.SVGProps<SVGTextElement> & {children: React.ReactNode}) => <text fontFamily={FONT} fontWeight={900} textAnchor="middle" {...p} />;
const Cam: React.FC<{z: number; cx: number; cy: number; children: React.ReactNode}> = ({z, cx, cy, children}) => <g transform={`translate(960,540) scale(${z}) translate(${-cx},${-cy})`}>{children}</g>;

// 字幕（長い行は読点か句点で2行に分ける）
const Subtitle: React.FC<{f: number}> = ({f}) => {
  const c = TL.find((l) => f >= l.start - 2 && f < l.end + 6);
  if (!c) return null;
  let rows = [c.text];
  if (c.text.length > 24) {
    const mid = c.text.length / 2;
    let best = -1;
    [...c.text].forEach((ch, i) => { if ('、。'.includes(ch) && i < c.text.length - 1 && (best < 0 || Math.abs(i - mid) < Math.abs(best - mid))) best = i; });
    if (best > 0) rows = [c.text.slice(0, best + 1), c.text.slice(best + 1)];
  }
  return (
    <g>
      {rows.map((r, i) => (
        <text key={i} x={960} y={1040 - (rows.length - 1 - i) * 70} fontFamily={FONT} fontWeight={900} fontSize={54} fill={C.white} stroke={C.line} strokeWidth={14} paintOrder="stroke" strokeLinejoin="round" textAnchor="middle">{r}</text>
      ))}
    </g>
  );
};

// テレビ（部屋用）
const TV: React.FC<{x: number; y: number; f: number; talk?: boolean}> = ({x, y, f, talk}) => (
  <g transform={`translate(${x},${y})`}>
    <rect x={-40} y={230} width={400} height={90} fill={C.woodD} stroke={C.line} strokeWidth={6} />
    <rect x={-20} y={250} width={170} height={50} fill={C.wood} stroke={C.line} strokeWidth={4} />
    <rect x={170} y={250} width={170} height={50} fill={C.wood} stroke={C.line} strokeWidth={4} />
    <rect width={320} height={230} rx={18} fill={C.woodD} stroke={C.line} strokeWidth={7} />
    <rect x={22} y={22} width={210} height={186} rx={28} fill={Math.floor(f / 8) % 2 ? '#bfe0d8' : '#cfe8df'} stroke={C.line} strokeWidth={6} />
    <path d="M60,208 Q127,104 194,208 Z" fill={C.enji} stroke={C.line} strokeWidth={4} />
    <path d="M110,150 L127,176 L144,150" fill="none" stroke={C.karashi} strokeWidth={6} />
    <circle cx={127} cy={96} r={36} fill={C.skin} stroke={C.line} strokeWidth={4} />
    <path d="M91,90 Q100,50 127,54 Q156,50 163,90 Q140,70 127,72 Q112,70 91,90 Z" fill={C.line} />
    <circle cx={115} cy={98} r={4} fill={C.line} /><circle cx={139} cy={98} r={4} fill={C.line} />
    {talk && Math.floor(f / 4) % 2 ? <ellipse cx={127} cy={114} rx={7} ry={6} fill={C.enji} /> : <path d="M120,113 q7,5 14,0" fill="none" stroke={C.line} strokeWidth={3} />}
    <rect x={40} y={178} width={174} height={24} fill={C.white} stroke={C.line} strokeWidth={3} />
    <T x={127} y={196} fontSize={17} fill={C.enji}>新春特別番組</T>
    <circle cx={276} cy={60} r={18} fill={C.cream} stroke={C.line} strokeWidth={5} />
    <circle cx={276} cy={116} r={18} fill={C.cream} stroke={C.line} strokeWidth={5} />
    <path d="M254,160 h44 M254,176 h44 M254,192 h44" stroke={C.line} strokeWidth={4} />
    <path d="M120,0 L70,-80 M180,0 L240,-90" stroke={C.line} strokeWidth={6} strokeLinecap="round" />
  </g>
);

// 1. 目覚めの部屋
const Room: React.FC<{f: number}> = ({f}) => {
  const up = ip(f, S(1) - 6, S(1) + 30, 1, 0, Easing.out(Easing.back(1.4)));
  const z = f < S(2) ? ip(f, 0, S(2), 1, 1.06) : f < S(3) ? ip(f, S(2), S(2) + 22, 1.06, 1.75, Easing.inOut(Easing.cubic)) : ip(f, S(3), S(3) + 22, 1.75, 2.2, Easing.inOut(Easing.cubic));
  const cx = f < S(2) ? 960 : f < S(3) ? ip(f, S(2), S(2) + 22, 960, 1420, Easing.inOut(Easing.cubic)) : ip(f, S(3), S(3) + 22, 1420, 700, Easing.inOut(Easing.cubic));
  const cy = f < S(2) ? 540 : f < S(3) ? ip(f, S(2), S(2) + 22, 540, 400, Easing.inOut(Easing.cubic)) : ip(f, S(3), S(3) + 22, 400, 330, Easing.inOut(Easing.cubic));
  const bub = sp(f, S(2) + 50);
  return (
    <Cam z={z} cx={cx} cy={cy}>
      <rect width="1920" height="1080" fill="#eadfbf" />
      {/* 砂壁の上の長押 */}
      <rect y="120" width="1920" height="22" fill={C.woodD} stroke={C.line} strokeWidth={4} />
      {/* 窓と朝の光 */}
      <g transform="translate(120,190)">
        <rect width={330} height={360} fill="#cfe6ee" stroke={C.line} strokeWidth={8} />
        <path d="M0,260 q80,-60 160,-10 q90,-50 170,10 v100 h-330 Z" fill="#a9c9a0" />
        <circle cx={250} cy={90} r={38} fill="#f6d67a" />
        <line x1={165} y1={0} x2={165} y2={360} stroke={C.line} strokeWidth={8} />
        <line x1={0} y1={180} x2={330} y2={180} stroke={C.line} strokeWidth={6} />
        <path d="M-30,-20 h80 v400 q-40,20 -80,0 Z" fill="#c9a06a" stroke={C.line} strokeWidth={5} opacity={0.95} />
      </g>
      <path d="M450,200 L1100,1080 L300,1080 Z" fill="#fff6c8" opacity={0.28} />
      {/* カレンダー */}
      <g transform="translate(480,170)">
        <rect width={170} height={250} fill={C.white} stroke={C.line} strokeWidth={5} />
        <rect width={170} height={60} fill={C.enji} stroke={C.line} strokeWidth={5} />
        <T x={85} y={42} fontSize={32} fill={C.cream}>昭和60年</T>
        <T x={85} y={176} fontSize={120} fill={C.enji}>1</T>
        <T x={85} y={228} fontSize={28} fill={C.line}>1月 火曜日</T>
        <circle cx={85} cy={-8} r={8} fill={C.line} />
      </g>
      {/* ふすま */}
      <g transform="translate(760,150)">
        {[0, 1].map((i) => (
          <g key={i} transform={`translate(${i * 250},0)`}>
            <rect width={250} height={520} fill="#f3ead2" stroke={C.line} strokeWidth={6} />
            <circle cx={i ? 34 : 216} cy={270} r={13} fill={C.line} />
            <path d="M40,120 q60,-50 120,0 M70,400 q50,-30 110,10" fill="none" stroke="#b9c7a8" strokeWidth={8} opacity={0.7} />
          </g>
        ))}
      </g>
      {f >= S(3) + 70 && (
        <g transform={`translate(900,330) scale(${sp(f, S(3) + 70)})`}>
          <rect x={-150} y={-46} width={300} height={92} rx={12} fill={C.karashi} stroke={C.line} strokeWidth={6} />
          <T x={0} y={18} fontSize={52} fill={C.line}>＝1985年</T>
        </g>
      )}
      {/* 畳 */}
      <rect y="670" width="1920" height="410" fill="#c9c38a" />
      <rect y="662" width="1920" height="14" fill={C.woodD} stroke={C.line} strokeWidth={4} />
      {[0, 1, 2, 3].map((i) => <line key={i} x1={i * 560 - 100} y1={1080} x2={i * 400 + 240} y2={670} stroke="#5d6a3a" strokeWidth={10} />)}
      <line x1={0} y1={840} x2={1920} y2={840} stroke="#5d6a3a" strokeWidth={8} />
      {/* テレビ・みかん・こたつ */}
      <TV x={1330} y={360} f={f} talk={f >= S(2) && f < E(2)} />
      <g transform="translate(1040,760)">
        <path d="M-150,0 L150,0 L190,120 L-190,120 Z" fill="#b5453c" stroke={C.line} strokeWidth={6} strokeLinejoin="round" />
        <rect x={-160} y={-26} width={320} height={30} fill={C.wood} stroke={C.line} strokeWidth={6} />
        {[-40, 0, 40].map((dx, i) => <circle key={i} cx={dx} cy={-44 - (i === 1 ? 26 : 0)} r={20} fill="#e8963a" stroke={C.line} strokeWidth={4} />)}
        <path d="M70,-26 l-6,-44 h44 l-6,44 Z" fill="#6f8f7a" stroke={C.line} strokeWidth={5} />
      </g>
      {/* 布団とあなた */}
      <g transform={`translate(0,${up * 150})`}>
        <You x={330} y={1010} s={1.5} arm={ip(f, S(1) + 40, S(1) + 62, -70, -120)} slump={up} mouth={f < S(1) + 30 ? 'wavy' : 'o'} look={f >= S(2) ? 1 : 0} sweat={ip(f, S(1) + 40, S(1) + 80, 0, 0.8)} />
      </g>
      <path d="M120,920 Q500,840 900,930 L960,1080 L60,1080 Z" fill="#6c8fb3" stroke={C.line} strokeWidth={7} strokeLinejoin="round" />
      <path d="M180,960 q60,-30 120,0 M420,950 q60,-30 120,0 M660,970 q60,-30 120,0" fill="none" stroke={C.white} strokeWidth={6} opacity={0.6} />
      <rect x={80} y={900} width={200} height={70} rx={30} fill={C.white} stroke={C.line} strokeWidth={6} />
      {f < S(1) && <T x={500} y={600 - (f % 40)} fontSize={60} fill={C.line} opacity={0.6}>Zzz</T>}
      {bub > 0.01 && f < S(3) && (
        <g transform={`translate(1490,230) scale(${bub * 0.5})`}>
          <ellipse cx={0} cy={0} rx={400} ry={110} fill={C.white} stroke={C.line} strokeWidth={10} />
          <T x={0} y={24} fontSize={62} fill={C.line}>あけましておめでとう</T>
        </g>
      )}
    </Cam>
  );
};

// 2. 40年分の記憶
const Chart: React.FC<{x: number; y: number; title: string; k: number; pop: number; color: string}> = ({x, y, title, k, pop, color}) => {
  const pts = [[0, 200], [60, 180], [120, 150], [180, 120], [240, 70], [300, 10]];
  const n = Math.max(1, Math.round(k * (pts.length - 1)));
  const shown = pop > 0 ? [...pts, [330, 10 + pop * 150], [360, 40 + pop * 190]] : pts.slice(0, n + 1);
  return (
    <g transform={`translate(${x},${y}) rotate(${pop * 4}) scale(1.3)`}>
      <rect x={-40} y={-90} width={460} height={340} rx={18} fill={C.cream} stroke={C.line} strokeWidth={7} />
      <T x={190} y={-36} fontSize={50} fill={C.line}>{title}</T>
      <path d="M0,0 V210 H380" fill="none" stroke={C.line} strokeWidth={5} />
      <polyline points={shown.map((p) => p.join(',')).join(' ')} fill="none" stroke={pop > 0 ? C.blue : color} strokeWidth={12} strokeLinejoin="round" strokeLinecap="round" />
    </g>
  );
};
const Memory: React.FC<{f: number}> = ({f}) => {
  const a = S(5), d = (E(5) - S(5)) / 3;
  const pop = ip(f, a + d * 2 + 26, a + d * 2 + 44, 0, 1, Easing.out(Easing.cubic));
  return (
    <g>
      <rect width="1920" height="1080" fill="#2a3550" />
      {Array.from({length: 40}).map((_, i) => <circle key={i} cx={(i * 397) % 1920} cy={(i * 211) % 700} r={2 + (i % 3)} fill={C.cream} opacity={0.25 + 0.2 * Math.sin(f / 10 + i)} />)}
      <T x={960} y={170} fontSize={84} fill={C.cream} opacity={ip(f, S(4), S(4) + 12, 0, 1)}>この先40年の記憶</T>
      {f >= a && <g opacity={ip(f, a, a + 8, 0, 1)}><Chart x={120} y={300} title="株" k={ip(f, a, a + d, 0, 1)} pop={pop} color={C.enji} /></g>}
      {f >= a + d && <g opacity={ip(f, a + d, a + d + 8, 0, 1)}><Chart x={1240} y={300} title="土地" k={ip(f, a + d, a + d * 2, 0, 1)} pop={pop} color={C.enji} /></g>}
      {pop > 0.02 && (
        <g transform={`translate(960,420) scale(${sp(f, a + d * 2 + 26, 8, 200)})`}>
          <polygon points="0,-150 40,-60 140,-100 90,-10 170,50 70,60 90,160 0,90 -90,160 -70,60 -170,50 -90,-10 -140,-100 -40,-60" fill={C.karashi} stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
          <T x={0} y={30} fontSize={76} fill={C.enji}>パン！</T>
        </g>
      )}
      {[0, 1, 2].map((i) => <circle key={i} cx={960 + (i - 1) * 60 - i * 20} cy={760 - i * 50} r={14 + i * 8} fill={C.cream} stroke={C.line} strokeWidth={5} />)}
      <You x={960} y={1180} s={1.5} arm={-60} mouth={pop > 0.5 ? 'o' : 'smile'} sweat={pop} />
    </g>
  );
};

// 3. 元手と期限と目標
const NIK = [[1985, 13113], [1986, 18701], [1987, 21564], [1988, 30159], [1989, 38915]];
const Goal: React.FC<{f: number}> = ({f}) => {
  const k = ip(f, S(6), S(6) + 14, 0, 1, Easing.out(Easing.cubic));
  const line7 = f >= S(7) - 4 && f < S(8) - 4;
  const line8 = f >= S(8) - 4;
  const prog = ip(f, S(7) + 40, E(7) - 40, 0, 4);
  return (
    <g>
      <rect width="960" height="1080" fill={C.cream} />
      <rect x="960" width="960" height="1080" fill={C.enji} />
      {!line7 && !line8 && (
        <g>
          <g transform={`translate(${480 - (1 - k) * 500},430) rotate(-6) scale(2.2)`}><Note w={260} /></g>
          <T x={480} y={700} fontSize={110} fill={C.line}>1万円</T>
          <T x={1440} y={520} fontSize={190} fill={C.cream} opacity={ip(f, S(6) + 20, S(6) + 34, 0, 1)}>1億円？</T>
          <g transform={`translate(960,540) scale(${sp(f, S(6) + 10)})`}>
            <polygon points="-70,-50 40,-50 40,-90 130,0 40,90 40,50 -70,50" fill={C.karashi} stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
          </g>
          {f >= S(6) + 84 && (
            <g transform={`translate(480,860) scale(${sp(f, S(6) + 84)})`}>
              <rect x={-190} y={-56} width={380} height={112} rx={14} fill={C.line} />
              <T x={0} y={22} fontSize={64} fill={C.cream}>あなた 25歳</T>
            </g>
          )}
        </g>
      )}
      {line7 && (
        <g>
          <rect width="1920" height="1080" fill={C.cream} />
          <T x={960} y={150} fontSize={70} fill={C.line}>期限は5年</T>
          <path d="M260,820 H1700" stroke={C.line} strokeWidth={8} />
          {NIK.map(([y, v], i) => {
            const x = 300 + i * 340, h = (v / 40000) * 520;
            const on = prog >= i - 0.05;
            return (
              <g key={i}>
                <T x={x} y={890} fontSize={46} fill={C.line}>{y}年</T>
                {on && <g>
                  <rect x={x - 70} y={820 - h * ip(prog, i - 0.05, i + 0.5, 0, 1)} width={140} height={h * ip(prog, i - 0.05, i + 0.5, 0, 1)} fill={i === 4 ? C.enji : C.karashi} stroke={C.line} strokeWidth={6} />
                  <T x={x} y={800 - h} fontSize={40} fill={i === 4 ? C.enji : C.line} opacity={ip(prog, i + 0.3, i + 0.6, 0, 1)}>{v.toLocaleString()}円</T>
                </g>}
              </g>
            );
          })}
          <T x={620} y={300} fontSize={44} fill={C.line}>日経平均（年末）</T>
          {prog >= 3.9 && (
            <g transform={`translate(1500,210) rotate(-5) scale(${sp(f, E(7) - 42, 9, 180)})`}>
              <rect x={-300} y={-60} width={600} height={120} rx={12} fill={C.enji} stroke={C.line} strokeWidth={7} />
              <T x={0} y={20} fontSize={54} fill={C.cream}>1989年12月29日まで</T>
            </g>
          )}
        </g>
      )}
      {line8 && (
        <g>
          <rect width="1920" height="1080" fill={C.enji} />
          {Array.from({length: 16}).map((_, i) => <path key={i} d="M960,540 L2400,440 L2400,640 Z" fill={C.karashi} opacity={0.18} transform={`rotate(${i * 22.5 + f * 0.4} 960 540)`} />)}
          <g transform={`translate(960,520) scale(${sp(f, S(8) - 2, 9, 170)})`}>
            <T x={0} y={-150} fontSize={90} fill={C.cream}>目標</T>
            <T x={0} y={120} fontSize={300} fill={C.karashi} stroke={C.line} strokeWidth={26} paintOrder="stroke">1億円</T>
          </g>
        </g>
      )}
    </g>
  );
};

// 4. 楽勝ですよね
const Smug: React.FC<{f: number}> = ({f}) => (
  <g>
    <rect width="1920" height="1080" fill={C.karashi} />
    {Array.from({length: 18}).map((_, i) => <path key={i} d="M960,620 L2600,520 L2600,720 Z" fill={C.cream} opacity={0.3} transform={`rotate(${i * 20 + f * 0.5} 960 620)`} />)}
    <g transform={`translate(0,${Math.sin(f / 5) * 6})`}><You x={900} y={1500} s={3.1} arm={62} mouth="smile" look={1} /></g>
    {[[420, 260], [1480, 300], [1560, 700]].map(([x, y], i) => <path key={i} transform={`translate(${x},${y}) scale(${0.8 + 0.4 * Math.sin(f / 6 + i * 2)})`} d="M0,-60 L14,-14 L60,0 L14,14 L0,60 L-14,14 L-60,0 L-14,-14 Z" fill={C.white} stroke={C.line} strokeWidth={5} />)}
    <g transform={`translate(1520,300) rotate(-6) scale(${sp(f, S(9) + 50, 9, 180)})`}>
      <rect x={-250} y={-80} width={500} height={160} rx={16} fill={C.white} stroke={C.line} strokeWidth={8} />
      <T x={0} y={32} fontSize={96} fill={C.enji}>楽勝！</T>
    </g>
  </g>
);

// 定食屋の引きの絵（共通）
const Shop: React.FC<{f: number; you: React.ReactNode; okami: React.ReactNode; extra?: React.ReactNode; tray?: boolean; z?: number}> = ({f, you, okami, extra, tray = true, z = 1}) => (
  <Cam z={z} cx={960} cy={540}>
    <Shokudo tv={Math.floor(f / 8)} t={f} />
    <g transform={`translate(0,${Math.sin(f / 11 + 1) * 3})`}>{okami}</g>
    <g transform={`translate(0,${Math.sin(f / 9) * 4})`}>{you}</g>
    <Counter y={905} />
    {tray && <Teishoku x={880} y={905} />}
    <CounterItems y={905} t={f} />
    {extra}
  </Cam>
);

// 5. 入店
const Enter: React.FC<{f: number}> = ({f}) => {
  const x = ip(f, S(10) + 30, S(10) + 80, -300, 560, Easing.out(Easing.cubic));
  return <Shop f={f} tray={false} z={ip(f, S(10) - 8, S(11), 1.08, 1)} you={<You x={x} y={930 - Math.abs(Math.sin((x + 300) / 60)) * 14} s={1.65} arm={-60} mouth="wavy" look={1} />} okami={<Okami x={1380} y={930} s={1.65} mouth={f > S(10) + 70 ? 'open' : 'smirk'} look={-1} />} extra={f > S(10) + 70 ? <Bubble x={1010} y={230} s={sp(f, S(10) + 70) * 0.9} text="いらっしゃい" tail="right" /> : null} />;
};

// 6. とんかつ定食
const Food: React.FC<{f: number}> = ({f}) => {
  const eaten = Math.floor(ip(f, S(11) + 50, E(11) + 4, 0, 6));
  return (
    <g>
      <rect width="1920" height="1080" fill="url(#woodgrain)" />
      <rect width="1920" height="1080" fill={C.woodD} opacity={0.2} />
      <g transform={`translate(960,${600 + (1 - sp(f, S(11) - 4, 13, 120)) * 500})`}>
        <rect x={-640} y={-300} width={1280} height={620} rx={40} fill="#3a2a22" stroke={C.line} strokeWidth={10} />
        {/* 皿とカツ */}
        <ellipse cx={-210} cy={-20} rx={360} ry={230} fill={C.white} stroke={C.line} strokeWidth={9} />
        <path d="M-520,-60 q60,-150 250,-150 q-40,90 -30,200 q-120,40 -220,-50 Z" fill="#a9cf86" stroke={C.line} strokeWidth={7} strokeLinejoin="round" />
        {[0, 1, 2, 3, 4, 5].map((i) => i >= 6 - eaten ? null : <rect key={i} x={-300 + i * 70} y={-110} width={62} height={190} rx={18} fill="#d99a4a" stroke={C.line} strokeWidth={7} />)}
        {[0, 1, 2, 3, 4, 5].map((i) => i >= 6 - eaten ? null : <rect key={'m' + i} x={-288 + i * 70} y={-70} width={38} height={110} rx={10} fill="#f3d9c2" />)}
        <path d="M-300,-40 q210,-40 420,10" fill="none" stroke="#5a2a1a" strokeWidth={16} strokeLinecap="round" opacity={eaten < 5 ? 0.85 : 0} />
        {/* ごはんとみそ汁 */}
        <g transform="translate(370,-110)"><path d="M-130,0 q130,-150 260,0 Z" fill={C.white} stroke={C.line} strokeWidth={8} /><path d="M-140,0 h280 q-20,120 -140,120 q-120,0 -140,-120 Z" fill="#5b7fa6" stroke={C.line} strokeWidth={8} strokeLinejoin="round" /></g>
        <g transform="translate(400,170)"><ellipse cx={0} cy={0} rx={130} ry={40} fill="#c98a3a" stroke={C.line} strokeWidth={8} /><path d="M-130,0 q10,110 130,110 q120,0 130,-110" fill={C.enji} stroke={C.line} strokeWidth={8} strokeLinejoin="round" /><path d={`M-20,-50 q${14 + Math.sin(f / 9) * 8},-40 0,-70 q-12,-30 6,-60`} fill="none" stroke={C.white} strokeWidth={6} opacity={0.6} strokeLinecap="round" /></g>
        <path d="M-40,250 L520,278 M-40,270 L520,298" stroke={C.woodD} strokeWidth={12} strokeLinecap="round" />
      </g>
      <g transform={`translate(880,150) rotate(-4) scale(${sp(f, S(11) + 8) * 0.8})`}>
        <rect x={-270} y={-90} width={540} height={180} rx={14} fill={C.white} stroke={C.line} strokeWidth={8} />
        <T x={0} y={-14} fontSize={58} fill={C.line}>とんかつ定食</T>
        <T x={0} y={62} fontSize={70} fill={C.enji}>650円</T>
      </g>
      {f >= E(11) - 34 && <g transform={`translate(1560,260) rotate(8) scale(${sp(f, E(11) - 34, 8, 200)})`}><T x={0} y={0} fontSize={170} fill={C.karashi} stroke={C.line} strokeWidth={24} paintOrder="stroke">うまい</T></g>}
    </g>
  );
};

// 7. これ、誰？
const Gag: React.FC<{f: number}> = ({f}) => {
  const a = S(12), b = S(13), c = S(14);
  const arm = ip(f, a + 6, a + 34, -50, 6, Easing.out(Easing.back(1.6))) - ip(f, b + 4, b + 30, 0, 58);
  const hold = f >= b ? ip(f, b, b + 40, 1.3, 0, Easing.out(Easing.cubic)) + (f > b + 60 && f < c ? Math.sin((f - b) / 6) * 0.12 : 0) : -1;
  const bub = sp(f, c - 2);
  return <Shop f={f} z={ip(f, a, c + 40, 1, 1.08)}
    you={<You x={560} y={930} s={1.65} arm={arm} note={f < b} sweat={ip(f, c, c + 30, 0, 1)} mouth={f < b ? 'smile' : 'wavy'} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} hold={hold} brow={ip(f, b + 40, b + 60, 0, 1)} mouth={f >= c - 2 ? 'open' : 'smirk'} look={-1} />}
    extra={f >= c - 2 ? <Bubble x={1000} y={210} s={bub} text="これ、誰？" tail="right" /> : null} />;
};

// 8. お札のアップと年表
const NoteClose: React.FC<{f: number}> = ({f}) => {
  const t = f - (S(15) - 6);
  const k = sp(f, S(15) - 6, 14, 120);
  const cards: [string, string, number][] = [['聖徳太子', '〜1984年', S(16) + 150], ['福沢諭吉', '1984年11月〜', S(16) + 50], ['渋沢栄一', '2024年7月〜', S(15) + 20]];
  return (
    <g>
      <rect width="1920" height="1080" fill="url(#woodgrain)" />
      <rect width="1920" height="1080" fill={C.woodD} opacity={0.25} />
      <g transform={`translate(960,${390 + (1 - k) * 300}) rotate(${-4 + Math.sin(t / 14) * 1.2}) scale(${3.3 * k})`}><Note w={260} /></g>
      {cards.map(([n, y, at], i) => {
        const a = sp(f, at, 12, 160), last = i === 2;
        return (
          <g key={i} transform={`translate(${330 + i * 630},${800 + (1 - a) * 400})`}>
            <rect x={-270} y={-76} width={540} height={152} rx={14} fill={last ? C.enji : C.cream} stroke={C.line} strokeWidth={7} />
            <T x={0} y={-10} fontSize={60} fill={last ? C.cream : C.line}>{n}</T>
            <T x={0} y={50} fontSize={38} fill={last ? C.karashi : C.enji}>{y}</T>
          </g>
        );
      })}
      {f >= S(15) + 110 && f < S(17) && <g transform={`translate(1590,${690 - Math.abs(Math.sin(t / 5)) * 12})`}><T x={0} y={0} fontSize={56} fill={C.cream} stroke={C.line} strokeWidth={12} paintOrder="stroke">39年後のお札</T></g>}
      {f >= S(16) + 110 && f < S(17) && <g transform={`translate(960,${690 + Math.sin(t / 6) * 6})`}><T x={0} y={0} fontSize={50} fill={C.karashi} stroke={C.line} strokeWidth={12} paintOrder="stroke">まだ2か月</T></g>}
      {f >= S(17) + 100 && (
        <g transform={`translate(960,390) rotate(-12) scale(${0.85 * ip(f, S(17) + 100, S(17) + 108, 2.4, 1, Easing.out(Easing.cubic))})`} opacity={ip(f, S(17) + 100, S(17) + 104, 0, 1)}>
          <rect x={-440} y={-110} width={880} height={220} rx={20} fill="none" stroke="#c2281c" strokeWidth={20} />
          <T x={0} y={44} fontSize={128} fill="#c2281c">子ども銀行券</T>
        </g>
      )}
    </g>
  );
};

// 9. 小銭
const Coin: React.FC<{x: number; y: number; r: number; c: string; front: string; era: string; flip: number}> = ({x, y, r, c, front, era, flip}) => {
  const sx = Math.abs(Math.cos(flip * Math.PI)), back = flip > 0.5;
  return (
    <g transform={`translate(${x},${y}) scale(${Math.max(0.04, sx)},1)`}>
      <circle r={r} fill={c} stroke={C.line} strokeWidth={10} />
      <circle r={r - 26} fill="none" stroke={C.line} strokeWidth={4} opacity={0.4} />
      {!back ? <T x={0} y={r * 0.28} fontSize={r * 0.8} fill={C.line} opacity={0.8}>{front}</T> : (
        <g><T x={0} y={-r * 0.08} fontSize={r * 0.42} fill="#c2281c">{era}</T><T x={0} y={r * 0.42} fontSize={r * 0.3} fill={C.line} opacity={0.8}>{front}円</T></g>
      )}
    </g>
  );
};
const Coins: React.FC<{f: number}> = ({f}) => {
  const k = sp(f, S(18) - 2, 12, 130);
  const fl = (d: number) => ip(f, S(19) + 18 + d, S(19) + 44 + d, 0, 1, Easing.inOut(Easing.cubic));
  return (
    <g>
      <rect width="1920" height="1080" fill="url(#woodgrain)" />
      <rect width="1920" height="1080" fill={C.woodD} opacity={0.25} />
      <g transform={`translate(0,${(1 - k) * 700})`}>
        <Coin x={620} y={470} r={250} c="#b9774a" front="10" era="平成十年" flip={fl(0)} />
        <Coin x={1300} y={470} r={230} c="#cfd4d6" front="100" era="平成五年" flip={fl(14)} />
      </g>
      {f >= S(18) + 90 && f < S(19) && <g transform={`translate(960,830) scale(${sp(f, S(18) + 90)})`}><rect x={-330} y={-60} width={660} height={120} rx={14} fill={C.cream} stroke={C.line} strokeWidth={7} /><T x={0} y={22} fontSize={60} fill={C.line}>図柄は今と同じ</T></g>}
      {f >= S(19) + 90 && <g transform={`translate(960,830) rotate(-3) scale(${sp(f, S(19) + 90, 9, 180)})`}><rect x={-400} y={-64} width={800} height={128} rx={14} fill={C.enji} stroke={C.line} strokeWidth={7} /><T x={0} y={24} fontSize={62} fill={C.cream}>いまは昭和60年です</T></g>}
    </g>
  );
};

// 10. 出世払い
const Tsuke: React.FC<{f: number}> = ({f}) => {
  const c = S(21), half = c + (E(21) - c) * 0.42;
  return <Shop f={f}
    you={<You x={560} y={930} s={1.65} arm={-52} slump={ip(f, S(20), S(20) + 26, 0, 1, Easing.out(Easing.cubic)) * (f < half ? 1 : ip(f, half, half + 14, 1, 0.2))} sweat={1} mouth={f >= half ? 'o' : 'wavy'} look={1} />}
    okami={<Okami x={1380} y={930} s={1.65} mouth={f >= c ? 'open' : 'flat'} brow={f >= c ? 0.6 : 0} look={-1} />}
    extra={<g>
      {f < c && f > S(20) + 20 && <g opacity={ip(f, S(20) + 20, S(20) + 30, 0, 0.8)} transform={`translate(${1230 - (f - S(20)) * 1.2},${620 + (f - S(20)) * 0.5})`}><ellipse rx={50} ry={26} fill={C.white} stroke={C.line} strokeWidth={5} /><T x={0} y={12} fontSize={30} fill={C.line}>はぁ</T></g>}
      {f >= c && f < half && <Bubble x={980} y={210} s={sp(f, c) * 1.1} text="出世払いで" tail="right" />}
      {f >= half && <Bubble x={980} y={210} s={sp(f, half) * 1.15} text="皿、洗いな" tail="right" />}
    </g>} />;
};

// 11. 皿洗い
const Dishes: React.FC<{f: number}> = ({f}) => {
  const t = f - S(22);
  return <Shop f={f} tray={false} z={ip(f, S(22) - 6, E(22) + 60, 1.1, 1)}
    you={<g>
      <You x={620} y={930} s={1.65} arm={-40 + Math.sin(t / 3) * 14} mouth="wavy" slump={0.25} sweat={0.6} look={0} />
      <path d="M470,690 h300 l14,240 h-328 Z" fill={C.white} stroke={C.line} strokeWidth={8} strokeLinejoin="round" />
      <path d="M520,690 q100,-90 200,0" fill="none" stroke={C.white} strokeWidth={22} />
      <path d="M520,690 q100,-90 200,0" fill="none" stroke={C.line} strokeWidth={6} />
    </g>}
    okami={<Okami x={1380} y={930} s={1.65} mouth="smirk" look={-1} />}
    extra={<g>
      {Array.from({length: 14}).map((_, i) => <ellipse key={i} cx={1010 + Math.sin(t / 9 + i) * (i * 0.9)} cy={898 - i * 20} rx={96} ry={16} fill={C.white} stroke={C.line} strokeWidth={5} />)}
      {[0, 1, 2, 3, 4].map((i) => { const p = ((t + i * 17) % 80) / 80; return <circle key={i} cx={820 + i * 26 + Math.sin(p * 6 + i) * 20} cy={860 - p * 260} r={12 + i * 3} fill="#d6eef5" stroke={C.line} strokeWidth={4} opacity={1 - p} />; })}
      {f >= E(22) - 50 && (
        <g transform={`translate(1010,160) rotate(-2) scale(${0.8 * sp(f, E(22) - 50, 9, 170)})`}>
          <rect x={-520} y={-84} width={1040} height={168} rx={16} fill={C.karashi} stroke={C.line} strokeWidth={8} />
          <T x={0} y={28} fontSize={76} fill={C.line}>億万長者への第一歩：皿洗い</T>
        </g>
      )}
    </g>} />;
};

const Main: React.FC = () => {
  const f = useCurrentFrame();
  const cuts: [number, React.FC<{f: number}>][] = [[0, Room], [S(4) - 4, Memory], [S(6) - 4, Goal], [S(9) - 4, Smug], [S(10) - 8, Enter], [S(11) - 4, Food], [S(12) - 4, Gag], [S(15) - 6, NoteClose], [S(18) - 4, Coins], [S(20) - 4, Tsuke], [S(22) - 6, Dishes]];
  let idx = 0;
  cuts.forEach(([a], i) => { if (f >= a) idx = i; });
  const Cut = cuts[idx][1];
  const since = f - cuts[idx][0];
  // 純資産の札
  const nw = f < S(6) + 30 ? null : f < S(14) ? '10,000円' : f < S(17) + 104 ? '10,000円？' : '0円';
  const nwAt = f < S(14) ? S(6) + 30 : f < S(17) + 104 ? S(14) : S(17) + 104;
  const sub = f >= S(21) + 50 ? 'と、ツケ 650円' : undefined;
  const hideNW = idx === 2 && f >= S(7) - 4; // 期限と目標の全画面の絵では隠す
  return (
    <AbsoluteFill style={{backgroundColor: C.paper}}>
      <Audio src={staticFile('voice_a.wav')} />
      <svg viewBox="0 0 1920 1080" width={1920} height={1080}>
        <PaperDefs />
        <Cut f={f} />
        {nw && !hideNW && idx !== 3 && <NetWorth value={nw} sub={sub} pop={sp(f, nwAt, 8, 200)} />}
        <Subtitle f={f} />
        <PaperOverlay />
        {since < 5 && idx > 0 && <rect width="1920" height="1080" fill={C.cream} opacity={1 - since / 5} />}
      </svg>
    </AbsoluteFill>
  );
};

registerRoot(() => <Composition id="Ep01A" component={Main} width={1920} height={1080} fps={FPS} durationInFrames={(tl as any).frames} />);

// 「動く図」の形の本編（2026-12-30・1本目＝京都金杯 2027）
// 全編を、声に合わせて1つずつ増える図で組む。下に聞き役（左）とアスメシくん（右）と吹き出し、上に章の帯。
// 時刻表は scripts/motion/build_props.py が作る props.json。素材（絵・声・フォント）は --public-dir のフォルダ。
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

export type Line = {id: number; speaker: string; text: string; from: number; to: number; view: string; pose: Record<string, string>};
export type Seg = {view: string; from: number; to: number; steps: [number, number][]};
export type MotionProps = {
  fps: number; frames: number; w: number; h: number; chapters: string[]; chapterAt: [number, number][];
  lines: Line[]; segs: Seg[]; amp: number[]; data: Record<string, any>; bgm: string;
};

// ---- 色と字 ----
const INK = '#3A2418', CREAM = '#FFFDF4', RED = '#E8452C', GOLD = '#F6B21B', BLUE = '#2F8FDD', PINK = '#F58CB0', GREEN = '#2FA866', GREY = '#B9AFA6';
const F1 = 'MPR', F2 = 'DELA';
const FPS = 30;
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const pop = (f: number, at: number, damping = 11) => (f < at ? 0 : spring({frame: f - at, fps: FPS, config: {damping, stiffness: 170, mass: 0.7}}));
const fade = (f: number, at: number, d = 8) => interpolate(f, [at, at + d], [0, 1], clamp);
const card = (extra: React.CSSProperties = {}): React.CSSProperties => ({
  background: CREAM, border: `6px solid ${INK}`, borderRadius: 28, boxShadow: `8px 10px 0 rgba(58,36,24,.85)`, boxSizing: 'border-box', ...extra,
});
const outline = (px: number, color = INK): React.CSSProperties => ({WebkitTextStroke: `${px}px ${color}`, paintOrder: 'stroke fill'} as React.CSSProperties);

type V = {f: number; at: (k: number) => number; d: any; D: Record<string, any>};

// ---- 飾り ----
const Burst: React.FC<{x: number; y: number; r: number; color: string; f: number; n?: number; op?: number}> = ({x, y, r, color, f, n = 16, op = 0.9}) => (
  <svg style={{position: 'absolute', left: x - r, top: y - r, width: r * 2, height: r * 2, opacity: op, transform: `rotate(${f * 0.6}deg)`}} viewBox="-100 -100 200 200">
    {Array.from({length: n}).map((_, i) => {
      const a0 = (i / n) * Math.PI * 2, a1 = ((i + 0.5) / n) * Math.PI * 2;
      return <path key={i} d={`M0 0 L${Math.cos(a0) * 100} ${Math.sin(a0) * 100} L${Math.cos(a1) * 100} ${Math.sin(a1) * 100} Z`} fill={color} />;
    })}
  </svg>
);
const SpeedLines: React.FC<{f: number; op: number}> = ({f, op}) => (
  <svg style={{position: 'absolute', inset: 0, opacity: op}} viewBox="0 0 1920 1080">
    {Array.from({length: 26}).map((_, i) => {
      const y = (i * 137) % 1080, len = 260 + ((i * 71) % 420), x = 1920 - ((f * (34 + (i % 5) * 9) + i * 311) % (1920 + len));
      return <rect key={i} x={x} y={y} width={len} height={4 + (i % 3) * 2} rx={3} fill="#fff" opacity={0.55} />;
    })}
  </svg>
);
const Title: React.FC<{f: number; at: number; text: string; sub?: string}> = ({f, at, text, sub}) => {
  const p = pop(f, at, 14);
  return (
    <div style={{position: 'absolute', left: 70, top: 108, display: 'flex', alignItems: 'center', gap: 18, opacity: Math.min(1, p * 2), transform: `translateX(${(1 - p) * -60}px)`}}>
      <div style={{width: 16, height: 62, background: RED, borderRadius: 8, border: `4px solid ${INK}`}} />
      <div style={{fontFamily: F1, fontWeight: 900, fontSize: 54, color: '#fff', ...outline(12), letterSpacing: 1}}>{text}</div>
      {sub ? <div style={{fontFamily: F1, fontWeight: 800, fontSize: 28, color: INK, background: 'rgba(255,253,244,.9)', padding: '4px 16px', borderRadius: 20, border: `3px solid ${INK}`}}>{sub}</div> : null}
    </div>
  );
};
const Stamp: React.FC<{f: number; at: number; x: number; y: number; text: string; color?: string; size?: number; rot?: number}> = ({f, at, x, y, text, color = RED, size = 120, rot = -6}) => {
  if (f < at) return null;
  const p = pop(f, at, 9);
  return (
    <div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${2.2 - 1.2 * Math.min(1, p)})`, opacity: Math.min(1, p * 3),
      fontFamily: F2, fontSize: size, color, ...outline(size * 0.16, '#fff'), filter: `drop-shadow(6px 8px 0 ${INK})`, whiteSpace: 'nowrap'}}>{text}</div>
  );
};

// ---- 画面 1: つかみ ----
const Hook: React.FC<V> = ({f, at, d, D}) => {
  const p0 = pop(f, at(0), 13), p1 = pop(f, at(1), 10), p2 = pop(f, at(2), 10);
  return (
    <AbsoluteFill>
      <SpeedLines f={f} op={0.5} />
      <div style={{position: 'absolute', left: 80, top: 150, transform: `translateX(${(1 - p0) * -700}px) rotate(-3deg)`, display: 'flex', alignItems: 'center', gap: 20}}>
        <div style={{fontFamily: F2, fontSize: 150, color: '#fff', ...outline(26), filter: `drop-shadow(8px 10px 0 ${RED})`}}>{D.race}</div>
        <div style={{fontFamily: F2, fontSize: 64, color: '#fff', background: GREEN, border: `6px solid ${INK}`, borderRadius: 22, padding: '2px 22px', transform: `scale(${p0})`}}>{D.grade}</div>
      </div>
      <div style={{position: 'absolute', left: 110, top: 372, fontFamily: F1, fontWeight: 900, fontSize: 40, color: INK, background: 'rgba(255,253,244,.92)', border: `4px solid ${INK}`, borderRadius: 26, padding: '4px 24px', opacity: Math.min(1, p0 * 2)}}>{D.info}</div>
      <div style={{position: 'absolute', left: 110, top: 470, transform: `scale(${p1})`, transformOrigin: 'left center', fontFamily: F1, fontWeight: 900, fontSize: 60, color: '#fff', background: BLUE, border: `6px solid ${INK}`, borderRadius: 20, padding: '2px 30px', boxShadow: `6px 8px 0 ${INK}`}}>{d.tag}</div>
      <div style={{position: 'absolute', left: 100, top: 580, opacity: f >= at(2) ? 1 : 0, transform: `translateX(${(1 - p2) * -900}px)`, fontFamily: F2, fontSize: 104, color: GOLD, ...outline(22), whiteSpace: 'nowrap'}}>{d.name}</div>
      {f >= at(2) ? (
        <div style={{position: 'absolute', left: 640, top: 478, transform: `rotate(-6deg) scale(${pop(f, at(2) + 8, 8)})`}}>
          <Burst x={210} y={46} r={170} color={GOLD} f={f} op={0.95} />
          <div style={{position: 'relative', width: 420, textAlign: 'center', whiteSpace: 'nowrap', fontFamily: F2, fontSize: 68, lineHeight: 1.15, color: RED, ...outline(16, '#fff')}}>{d.badge}</div>
        </div>
      ) : null}
      <div style={{position: 'absolute', right: 30, top: 98, fontFamily: F1, fontWeight: 800, fontSize: 24, color: INK, background: 'rgba(255,253,244,.88)', borderRadius: 16, padding: '2px 16px', opacity: fade(f, at(1))}}>{d.note}</div>
    </AbsoluteFill>
  );
};

// ---- 画面 2: 20頭の中の順位 ----
const Ladder: React.FC<V> = ({f, at, d}) => {
  const n = d.n, bw = 86, x0 = (1920 - bw * n) / 2, y = 470;
  const m = pop(f, at(1), 13);
  const slot = d.pop + (d.rank - d.pop) * m, tx = x0 + (slot - 0.5) * bw;
  const hop = f >= at(1) ? Math.sin(Math.min(1, (f - at(1)) / 18) * Math.PI) * -150 : 0;
  const sh = f >= at(2) ? Math.sin((f - at(2)) * 2.4) * 10 * Math.max(0, 1 - (f - at(2)) / 14) : 0;
  return (
    <AbsoluteFill style={{transform: `translateX(${sh}px)`}}>
      <Title f={f} at={at(0)} text="独自指数の順位" sub="登録20頭・100点満点" />
      {Array.from({length: n}).map((_, i) => {
        const p = pop(f, at(0) + 4 + i, 12), hit = i + 1 === d.rank && m > 0.9;
        return (
          <div key={i} style={{position: 'absolute', left: x0 + i * bw + 5, top: y, width: bw - 10, height: 96, transform: `scale(${p * (hit ? 1.18 : 1)})`,
            ...card({borderRadius: 16, borderWidth: 5, boxShadow: `4px 6px 0 ${INK}`, background: hit ? RED : i < 3 ? '#FFE9A8' : CREAM}),
            display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F2, fontSize: 40, color: hit ? '#fff' : INK}}>{i + 1}</div>
        );
      })}
      <div style={{position: 'absolute', left: tx, top: y - 150 + hop, transform: `translateX(-50%) scale(${pop(f, at(0) + 12)})`}}>
        <div style={{...card({borderRadius: 20, background: '#E9F4FF'}), padding: '8px 22px', fontFamily: F1, fontWeight: 900, fontSize: 34, color: INK, whiteSpace: 'nowrap', textAlign: 'center'}}>
          {d.name}
          <div style={{fontSize: 24, color: m < 0.5 ? BLUE : RED}}>{m < 0.5 ? `人気は ${d.pop}番目` : `指数は ${d.rank}番目`}</div>
        </div>
        <div style={{width: 0, height: 0, margin: '0 auto', borderLeft: '16px solid transparent', borderRight: '16px solid transparent', borderTop: `22px solid ${INK}`}} />
      </div>
      <Stamp f={f} at={at(1) + 16} x={960} y={690} text={`${d.rank}位`} size={170} />
      <div style={{position: 'absolute', left: 1160, top: 660, fontFamily: F1, fontWeight: 900, fontSize: 44, color: '#fff', ...outline(10), opacity: fade(f, at(1) + 22)}}>／20頭　{d.score}点</div>
      {f >= at(2) ? <div style={{position: 'absolute', left: 420, top: 590, fontFamily: F2, fontSize: 150, color: GOLD, ...outline(24), transform: `rotate(-14deg) scale(${pop(f, at(2), 7)})`}}>!?</div> : null}
    </AbsoluteFill>
  );
};

// ---- 画面 3: 2番人気は10回で0勝 ----
const Zero: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <Title f={f} at={at(0)} text="京都金杯の2番人気" sub="過去10回" />
    {d.years.map((y: string[], i: number) => {
      const p = pop(f, at(0) + 6 + i * 3), ok = y[2] !== '着外';
      return (
        <div key={i} style={{position: 'absolute', left: 95 + i * 175, top: 300, width: 158, height: 230, transform: `scale(${p}) rotate(${(i % 2 ? 1 : -1) * 1.5}deg)`, ...card({borderRadius: 22}), textAlign: 'center', overflow: 'hidden'}}>
          <div style={{background: y[1] === '京都' ? RED : GREY, color: '#fff', fontFamily: F1, fontWeight: 900, fontSize: 28, padding: '4px 0'}}>{y[0]}</div>
          <div style={{fontFamily: F1, fontWeight: 800, fontSize: 22, color: INK, marginTop: 8}}>{y[1]}</div>
          <div style={{fontFamily: F2, fontSize: ok ? 62 : 50, color: ok ? BLUE : GREY, marginTop: ok ? 12 : 22}}>{y[2]}</div>
        </div>
      );
    })}
    {f >= at(1) ? <Burst x={960} y={660} r={250} color="#fff" f={f} op={0.55} /> : null}
    <Stamp f={f} at={at(1)} x={960} y={660} text="10回で 0勝" size={150} rot={-4} />
  </AbsoluteFill>
);

// ---- 画面 4: 指数の上位3頭（名前はまだ出さない） ----
const Top3: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <Title f={f} at={at(0)} text="独自指数 TOP3" sub="名前はこのあと" />
    {d.cards.map((c: string[], i: number) => {
      const p = pop(f, at(1) + i * 5), hot = i === 2 && f >= at(2), hp = pop(f, at(2), 8);
      return (
        <div key={i} style={{position: 'absolute', left: 190 + i * 530, top: 300, width: 470, height: 400, transform: `translateY(${(1 - p) * 500}px) scale(${hot ? 1 + 0.08 * hp : 1}) rotate(${hot ? -3 * hp : 0}deg)`}}>
          {hot ? <Burst x={235} y={200} r={330} color={GOLD} f={f} op={0.8 * Math.min(1, hp)} /> : null}
          <div style={{position: 'relative', width: '100%', height: '100%', ...card({background: hot ? '#FFF1C2' : CREAM}), textAlign: 'center'}}>
            <div style={{fontFamily: F2, fontSize: 78, color: i === 0 ? GOLD : INK, ...outline(i === 0 ? 10 : 0), marginTop: 18}}>{c[0]}</div>
            <div style={{fontFamily: F2, fontSize: 120, color: GREY, lineHeight: 1}}>？？？</div>
            <div style={{display: 'inline-block', marginTop: 22, fontFamily: F1, fontWeight: 900, fontSize: 44, color: '#fff', background: hot ? RED : BLUE, border: `5px solid ${INK}`, borderRadius: 18, padding: '2px 22px'}}>{c[1]}</div>
          </div>
        </div>
      );
    })}
    {f >= at(3) ? (
      <div style={{position: 'absolute', left: 0, right: 0, top: 716, textAlign: 'center', transform: `scale(${pop(f, at(3))})`}}>
        <span style={{fontFamily: F1, fontWeight: 900, fontSize: 40, color: INK, background: '#fff', border: `5px solid ${INK}`, borderRadius: 30, padding: '6px 34px'}}>印と買い目は、枠順が出てから</span>
      </div>
    ) : null}
  </AbsoluteFill>
);

// ---- 画面 5: 人気ごとの勝ち数（馬のしるしを並べる） ----
const Dot: React.FC<{win: boolean; p: number; size?: number}> = ({win, p, size = 46}) => (
  <div style={{width: size, height: size, borderRadius: '50%', boxSizing: 'border-box', border: `4px solid ${INK}`, background: win ? GOLD : '#E7DFD6', transform: `scale(${p})`, display: 'flex', alignItems: 'center', justifyContent: 'center',
    fontFamily: F2, fontSize: size * 0.5, color: INK, boxShadow: win ? `0 0 0 5px rgba(246,178,27,.45)` : 'none'}}>{win ? '勝' : ''}</div>
);
const Dots: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <Title f={f} at={at(0)} text="人気ごとの勝ち数" sub="過去10回" />
    {f < at(2) ? <Stamp f={f} at={at(0) + 6} x={960} y={500} text="たまたま？" color={BLUE} size={150} rot={-5} /> : null}
    <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(1)), transform: `translateY(${(1 - pop(f, at(1), 14)) * 40}px)`}} />
    {d.rows.map((r: any[], i: number) => {
      const a = at(2 + i);
      if (f < a) return null;
      const sz = r[1] > 10 ? 30 : 52, zero = r[2] === 0;
      return (
        <div key={i} style={{position: 'absolute', left: 120, top: 250 + i * 136, width: 1680, height: 120, display: 'flex', alignItems: 'center'}}>
          <div style={{width: 250, fontFamily: F1, fontWeight: 900, fontSize: 42, color: '#fff', background: zero ? RED : i === 3 ? GREEN : BLUE, border: `5px solid ${INK}`, borderRadius: 18, textAlign: 'center', padding: '6px 0', transform: `scale(${pop(f, a)})`}}>{r[0]}</div>
          <div style={{display: 'flex', flexWrap: 'wrap', gap: 6, width: 1090, marginLeft: 28}}>
            {Array.from({length: r[1]}).map((_, k) => <Dot key={k} win={k < r[2]} p={pop(f, a + 3 + k * (r[1] > 10 ? 0.5 : 1.2))} size={sz} />)}
          </div>
          <div style={{width: 300, textAlign: 'right', fontFamily: F2, fontSize: 70, color: zero ? RED : i === 3 ? GREEN : INK, transform: `scale(${pop(f, a + 12, 8)})`, transformOrigin: 'right center', whiteSpace: 'nowrap'}}>
            <span style={{fontFamily: F1, fontWeight: 900, fontSize: 30, color: INK}}>{r[1]}頭で </span>{r[2]}勝
          </div>
        </div>
      );
    })}
    <Stamp f={f} at={at(6)} x={1255} y={300} text="頭数が多いだけ？" color={BLUE} size={64} rot={-3} />
  </AbsoluteFill>
);

// ---- 画面 6: 単勝を1万円ずつ買うと ----
const Bars: React.FC<V> = ({f, at, d}) => {
  const X0 = 430, WMAX = 1260, bx = X0 + (d.base / d.max) * WMAX;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text="単勝を1万円ずつ買うと" sub="戻る金額・過去10回の平均" />
      <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
      <div style={{position: 'absolute', left: bx - 3, top: 250, width: 0, height: 520, borderLeft: `6px dashed ${INK}`, opacity: fade(f, at(0) + 10)}} />
      <div style={{position: 'absolute', left: bx - 110, top: 232, width: 220, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 30, color: '#fff', background: INK, borderRadius: 16, padding: '2px 0', opacity: fade(f, at(0) + 10)}}>買った 1万円</div>
      {d.rows.map((r: any[], i: number) => {
        const a = at(1 + i);
        if (f < a) return null;
        const g = interpolate(f, [a + 2, a + 22], [0, 1], {...clamp, easing: (t) => 1 - Math.pow(1 - t, 3)}), val = Math.round((r[1] * g) / 100) * 100, plus = r[1] >= d.base, zero = r[1] === 0;
        return (
          <div key={i} style={{position: 'absolute', left: 120, top: 300 + i * 150, width: 1700, height: 120}}>
            <div style={{position: 'absolute', left: 0, top: 22, width: 270, fontFamily: F1, fontWeight: 900, fontSize: 42, color: '#fff', background: zero ? RED : plus ? GREEN : BLUE, border: `5px solid ${INK}`, borderRadius: 18, textAlign: 'center', padding: '6px 0', transform: `scale(${pop(f, a)})`}}>{r[0]}</div>
            <div style={{position: 'absolute', left: X0 - 120, top: 16, width: Math.max(8, (r[1] / d.max) * WMAX * g), height: 88, background: plus ? `linear-gradient(90deg,#FFD866,${GOLD})` : zero ? RED : '#8EC5F5', border: `5px solid ${INK}`, borderRadius: 18, boxSizing: 'border-box'}} />
            <div style={{position: 'absolute', left: X0 - 120 + (r[1] / d.max) * WMAX * g + 24, top: 2, fontFamily: F2, fontSize: 84, color: zero ? RED : plus ? '#D98A00' : INK, ...outline(10, '#fff'), whiteSpace: 'nowrap'}}>{val.toLocaleString('en-US')}<span style={{fontSize: 44}}>円</span></div>
          </div>
        );
      })}
      {f >= at(4) ? <Burst x={1590} y={410} r={170} color={GOLD} f={f} op={0.9} /> : null}
      <Stamp f={f} at={at(4)} x={1590} y={410} text="プラス！" color={RED} size={84} rot={-8} />
      {f >= at(5) ? <div style={{position: 'absolute', left: 130, top: 730, fontFamily: F1, fontWeight: 900, fontSize: 32, color: INK, background: '#FFE9A8', border: `4px solid ${INK}`, borderRadius: 18, padding: '4px 22px', transform: `scale(${pop(f, at(5))})`, transformOrigin: 'left center'}}>※ 10回だけの数字。目安として</div> : null}
    </AbsoluteFill>
  );
};

// ---- 画面 7: 京都の6回だけにすると ----
const Kyoto: React.FC<V> = ({f, at, d}) => {
  const gone = interpolate(f, [at(2), at(2) + 12], [0, 1], clamp);
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={f >= at(2) ? '京都の6回だけにすると' : '京都金杯の10回'} sub={f >= at(2) ? '3着以内に来た数' : 'どこで行われた？'} />
      {d.years.map((y: string[], i: number) => {
        const p = pop(f, at(0) + 5 + i * 2), ck = y[1] === '中京', hi = ck && f >= at(1) ? pop(f, at(1) + i, 8) : 0;
        return (
          <div key={i} style={{position: 'absolute', left: 100 + i * 173, top: 240 - hi * 14 + (ck ? gone * -40 : 0), width: 156, height: 118, opacity: ck ? 1 - gone * 0.8 : 1, transform: `scale(${p * (ck ? 1 - gone * 0.25 : 1)})`,
            ...card({borderRadius: 20, background: ck ? '#D9D2CB' : '#FFE1DA', boxShadow: `5px 7px 0 ${INK}`}), textAlign: 'center'}}>
            <div style={{fontFamily: F1, fontWeight: 900, fontSize: 30, color: INK, marginTop: 6}}>{y[0]}</div>
            <div style={{fontFamily: F2, fontSize: 40, color: ck ? '#6E655D' : RED, lineHeight: 1.1}}>{y[1]}</div>
          </div>
        );
      })}
      {d.rows.map((r: any[], i: number) => {
        const a = at(3 + i);
        if (f < a) return null;
        const bad = i === 1;
        return (
          <div key={i} style={{position: 'absolute', left: 140, top: 410 + i * 200, width: 1640, height: 170, ...card({background: bad ? '#FFF0EE' : '#FFF8DC'}), transform: `translateX(${(1 - pop(f, a, 13)) * (i ? 900 : -900)}px)`, display: 'flex', alignItems: 'center'}}>
            <div style={{width: 280, marginLeft: 30, fontFamily: F1, fontWeight: 900, fontSize: 48, color: '#fff', background: bad ? RED : BLUE, border: `5px solid ${INK}`, borderRadius: 18, textAlign: 'center', padding: '6px 0'}}>{r[0]}</div>
            <div style={{display: 'flex', gap: 16, marginLeft: 44}}>
              {Array.from({length: r[1]}).map((_, k) => {
                const on = k < r[2], p = pop(f, a + 8 + k * 3);
                return <div key={k} style={{width: 96, height: 96, borderRadius: '50%', boxSizing: 'border-box', border: `6px solid ${INK}`, background: on ? GOLD : '#E7DFD6', transform: `scale(${p})`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F2, fontSize: 25, whiteSpace: 'nowrap', color: INK}}>{on ? '3着内' : ''}</div>;
              })}
            </div>
            <div style={{flex: 1, textAlign: 'right', marginRight: 40, fontFamily: F2, fontSize: 86, color: bad ? RED : '#D98A00', transform: `scale(${pop(f, a + 26, 8)})`, transformOrigin: 'right center', whiteSpace: 'nowrap'}}>
              <span style={{fontFamily: F1, fontWeight: 900, fontSize: 34, color: INK}}>{r[1]}頭のうち </span>{r[3]}
            </div>
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ---- 画面 8: 近走 ----
const Runs: React.FC<V> = ({f, at, d}) => {
  const all = [d.old, ...d.runs];
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={`${d.name}の近走`} />
      <div style={{position: 'absolute', left: 130, top: 470, width: 1660, height: 10, background: INK, borderRadius: 5, opacity: fade(f, at(1)), transformOrigin: 'left center', transform: `scaleX(${interpolate(f, [at(1), at(3) + 10], [0.3, 1], clamp)})`}} />
      {all.map((r: string[], i: number) => {
        const a = i === 0 ? at(4) : at(i);
        if (f < a) return null;
        const p = pop(f, a), good = i === 0, worst = r[3] === '15着';
        return (
          <div key={i} style={{position: 'absolute', left: 110 + i * 430, top: 250, width: 400, height: 440, transform: `translateY(${(1 - p) * -300}px) rotate(${good ? -3 : worst ? 2 : 0}deg)`, opacity: Math.min(1, p * 2)}}>
            <div style={{width: '100%', height: '100%', ...card({background: good ? '#FFF1C2' : worst ? '#FFE3DF' : CREAM}), textAlign: 'center'}}>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: 30, color: '#fff', background: INK, borderRadius: '20px 20px 0 0', padding: '4px 0'}}>{r[0]}</div>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: 40, color: INK, marginTop: 16}}>{r[1]}</div>
              <div style={{display: 'inline-block', fontFamily: F2, fontSize: 26, color: '#fff', background: r[2] === 'G1' ? BLUE : RED, borderRadius: 10, padding: '0 14px', marginTop: 4}}>{r[2]}</div>
              <div style={{fontFamily: F2, fontSize: 128, lineHeight: 1.15, color: good ? '#D98A00' : worst ? RED : INK, transform: `scale(${pop(f, a + 6, 8)})`}}>{r[3]}</div>
              {i > 0 && f >= at(6) ? (
                <div style={{fontFamily: F1, fontWeight: 900, fontSize: 34, color: '#fff', background: RED, border: `4px solid ${INK}`, borderRadius: 16, margin: '0 40px', transform: `scale(${pop(f, at(6) + (i - 1) * 6, 8)})`}}>上がり {r[4]}</div>
              ) : null}
            </div>
          </div>
        );
      })}
      {f >= at(5) ? <div style={{position: 'absolute', left: 150, top: 715, fontFamily: F1, fontWeight: 900, fontSize: 36, color: INK, background: '#fff', border: `4px solid ${INK}`, borderRadius: 18, padding: '4px 22px', transform: `scale(${pop(f, at(5))})`, transformOrigin: 'left center'}}>皐月賞は4月。そのあとの3走は…</div> : null}
    </AbsoluteFill>
  );
};

// ---- 画面 9: 前走が重賞で10着以下 ----
const Prev10: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <Title f={f} at={at(0)} text="前走が重賞で10着以下だった馬" sub="過去10回" />
    <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
    <div style={{position: 'absolute', left: 150, top: 270, width: 1000, display: 'flex', flexWrap: 'wrap', gap: 12}}>
      {Array.from({length: d.n}).map((_, k) => <Dot key={k} win={k < d.win && f >= at(1)} p={pop(f, at(0) + 8 + k * 0.8)} size={86} />)}
    </div>
    <div style={{position: 'absolute', left: 1210, top: 300, width: 580, textAlign: 'center'}}>
      <div style={{fontFamily: F2, fontSize: 150, color: INK, transform: `scale(${pop(f, at(0) + 30, 9)})`}}>{d.n}<span style={{fontSize: 70}}>頭</span></div>
      {f >= at(1) ? <div style={{fontFamily: F2, fontSize: 190, lineHeight: 1.1, color: RED, ...outline(16, '#fff'), transform: `scale(${pop(f, at(1), 7)}) rotate(-4deg)`}}>{d.win}<span style={{fontSize: 90}}>勝</span></div> : null}
    </div>
  </AbsoluteFill>
);

// ---- 画面 10: 次の章へ ----
const Next: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <SpeedLines f={f} op={0.35} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 190, zIndex: 3, textAlign: 'center', fontFamily: F2, fontSize: 92, color: '#fff', ...outline(22), transform: `scale(${pop(f, at(0))})`}}>{d.q}</div>
    {f >= at(1) ? (
      <div style={{position: 'absolute', left: 0, right: 0, top: 470, textAlign: 'center', transform: `scale(${pop(f, at(1), 8)}) rotate(-3deg)`}}>
        <Burst x={960} y={150} r={270} color={GOLD} f={f} op={0.85} />
        <div style={{position: 'relative', fontFamily: F1, fontWeight: 900, fontSize: 54, color: INK}}>次は</div>
        <div style={{position: 'relative', fontFamily: F2, fontSize: 200, lineHeight: 1.05, color: RED, ...outline(30, '#fff')}}>{d.next}</div>
      </div>
    ) : null}
  </AbsoluteFill>
);

// ==== 汎用の部品（2026-12-30 追加・「軸馬の選び方」の回から）====
// view を「部品名:データ名」と書くと、同じ部品を別の数字で何度も使える（数字は viewdata.json の同じ名前の所に置く）。
// 段（step）の決まり: gbars＝0 題・1〜 行／checks＝0 題・1〜 項目／stack＝0〜 段・最後+1 スタンプ／big＝0 上の文・1 大きい字・2 下の文／duo＝0 題・1〜 カード／jhook＝0 題・1 もとの数字・2 問い
const num = (v: number, dec = 0, round = 1) => (dec ? v.toFixed(dec) : (Math.round(v / round) * round).toLocaleString('en-US'));
const KCOL: Record<string, {bar: string; val: string; tag: string; bg: string}> = {
  hi: {bar: `linear-gradient(90deg,#FFD866,${GOLD})`, val: '#D98A00', tag: GREEN, bg: '#FFF1C2'},
  mid: {bar: '#8EC5F5', val: INK, tag: BLUE, bg: CREAM},
  lo: {bar: '#F7A79B', val: RED, tag: RED, bg: '#FFE3DF'},
};
const NotePill: React.FC<{f: number; at: number; text: string}> = ({f, at, text}) => (f < at ? null : (
  <div style={{position: 'absolute', right: 90, top: 112, fontFamily: F1, fontWeight: 900, fontSize: 32, color: INK, background: '#FFE9A8', border: `4px solid ${INK}`, borderRadius: 18, padding: '4px 22px', transform: `scale(${pop(f, at)})`, transformOrigin: 'right center', whiteSpace: 'nowrap'}}>{text}</div>
));
const DStamp: React.FC<{f: number; at: (k: number) => number; s: any}> = ({f, at, s}) => (!s || f < at(s.step) ? null : (
  <>
    {s.burst ? <Burst x={s.x} y={s.y} r={s.burst} color={s.burstColor || '#fff'} f={f} op={0.6} /> : null}
    <Stamp f={f} at={at(s.step)} x={s.x} y={s.y} text={s.text} color={s.color || RED} size={s.size || 96} rot={s.rot == null ? -5 : s.rot} />
  </>
));

// 横棒: d = {title, sub, unit, dec, round, max, base?, baseLabel?, rows: [[名前, 値, 'hi'|'mid'|'lo', 小さい注記?]], note?: [段, 文], stamp?}
const GBars: React.FC<V> = ({f, at, d}) => {
  const n = d.rows.length, rh = Math.min(132, 520 / n), y0 = 262 + (520 - rh * n) / 2, X0 = 500, WMAX = 940;
  const bx = X0 + ((d.base || 0) / d.max) * WMAX;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
      {d.base != null ? (
        <>
          <div style={{position: 'absolute', left: bx - 3, top: 268, width: 0, height: 510, borderLeft: `6px dashed ${INK}`, opacity: fade(f, at(0) + 10)}} />
          <div style={{position: 'absolute', left: bx - 120, top: 230, width: 240, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 28, color: '#fff', background: INK, borderRadius: 16, padding: '2px 0', opacity: fade(f, at(0) + 10)}}>{d.baseLabel}</div>
        </>
      ) : null}
      {d.rows.map((r: any[], i: number) => {
        const a = at(1 + i);
        const fs = Math.min(84, rh * 0.62), L = String(r[0]).length, ls = L > 9 ? 30 : L > 6 ? 36 : 42;
        if (f < a) return (
          <div key={i} style={{position: 'absolute', left: 120, top: y0 + i * rh, width: 1700, height: rh, opacity: fade(f, at(0) + 8 + i * 2)}}>
            <div style={{position: 'absolute', left: 0, top: rh / 2 - 36, width: 350, height: 72, lineHeight: '62px', boxSizing: 'border-box', fontFamily: F1, fontWeight: 900, fontSize: ls, color: 'rgba(58,36,24,.45)', background: '#EFE9E2', border: '5px solid rgba(58,36,24,.3)', borderRadius: 18, textAlign: 'center', whiteSpace: 'nowrap'}}>{r[0]}</div>
            <div style={{position: 'absolute', left: X0 - 120, top: rh * 0.16, width: WMAX * 0.62, height: rh * 0.68, border: '4px dashed rgba(58,36,24,.3)', borderRadius: 16, boxSizing: 'border-box'}} />
            <div style={{position: 'absolute', left: X0 - 120 + WMAX * 0.62 + 24, top: rh / 2 - fs * 0.6, fontFamily: F2, fontSize: fs * 0.8, color: 'rgba(58,36,24,.28)', whiteSpace: 'nowrap'}}>？</div>
          </div>
        );
        const g = interpolate(f, [a + 2, a + 20], [0, 1], {...clamp, easing: (t) => 1 - Math.pow(1 - t, 3)}), c = KCOL[r[2] || 'mid'], w = Math.max(8, (r[1] / d.max) * WMAX * g);
        return (
          <div key={i} style={{position: 'absolute', left: 120, top: y0 + i * rh, width: 1700, height: rh}}>
            <div style={{position: 'absolute', left: 0, top: rh / 2 - 36, width: 350, height: 72, lineHeight: '62px', boxSizing: 'border-box', fontFamily: F1, fontWeight: 900, fontSize: ls, color: '#fff', background: c.tag, border: `5px solid ${INK}`, borderRadius: 18, textAlign: 'center', whiteSpace: 'nowrap', transform: `scale(${pop(f, a)})`}}>{r[0]}</div>
            <div style={{position: 'absolute', left: X0 - 120, top: rh * 0.16, width: w, height: rh * 0.68, background: c.bar, border: `5px solid ${INK}`, borderRadius: 16, boxSizing: 'border-box'}} />
            <div style={{position: 'absolute', left: X0 - 120 + w + 20, top: rh / 2 - fs * 0.74, fontFamily: F2, fontSize: fs, color: c.val, ...outline(10, '#fff'), whiteSpace: 'nowrap'}}>
              {num(r[1] * g, d.dec || 0, d.round || 1)}<span style={{fontSize: fs * 0.52}}>{d.unit}</span>
              {r[3] ? <span style={{fontFamily: F1, fontWeight: 900, fontSize: 28, color: INK, marginLeft: 14, WebkitTextStroke: '0px'}}>{r[3]}</span> : null}
            </div>
          </div>
        );
      })}
      {d.note ? <NotePill f={f} at={at(d.note[0])} text={d.note[1]} /> : null}
      <DStamp f={f} at={at} s={d.stamp} />
    </AbsoluteFill>
  );
};

// チェックの一覧: d = {title, sub, items: [[名前, 右の数字?]], flat?（いまの項目を光らせない）}
const Checks: React.FC<V> = ({f, at, d}) => {
  const n = d.items.length, rh = Math.min(110, 540 / n), y0 = 240 + (540 - rh * n) / 2;
  let cur = -1;
  for (let i = 0; i < n; i++) if (f >= at(i + 1)) cur = i;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 250, top: 215, width: 1420, height: 590, ...card(), opacity: fade(f, at(0) + 4)}} />
      {d.items.map((it: any[], i: number) => {
        const a = at(i + 1), on = f >= a, p = on ? pop(f, a, 10) : 0, hot = i === cur && !d.flat;
        return (
          <div key={i} style={{position: 'absolute', left: 300, top: y0 + i * rh, width: 1320, height: rh - 14, borderRadius: 20, boxSizing: 'border-box', display: 'flex', alignItems: 'center', opacity: fade(f, at(0) + 6 + i * 2),
            background: hot ? '#FFF1C2' : on ? '#fff' : 'rgba(58,36,24,.07)', border: `4px solid ${on ? INK : 'rgba(58,36,24,.25)'}`, transform: `scale(${hot ? 1 + 0.03 * p : 1})`}}>
            <div style={{width: 64, height: 64, borderRadius: '50%', marginLeft: 18, flexShrink: 0, boxSizing: 'border-box', border: `4px solid ${on ? INK : 'rgba(58,36,24,.3)'}`, background: on ? RED : '#D9D2CB', color: '#fff', fontFamily: F2, fontSize: 36, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>{i + 1}</div>
            <div style={{marginLeft: 26, fontFamily: F1, fontWeight: 900, fontSize: Math.min(50, rh * 0.46), color: on ? INK : 'rgba(58,36,24,.28)', whiteSpace: 'nowrap'}}>{on ? it[0] : '？？？'}</div>
            <div style={{flex: 1}} />
            {on && it[1] ? <div style={{marginRight: 22, fontFamily: F2, fontSize: Math.min(44, rh * 0.4), color: '#D98A00', transform: `scale(${p})`, whiteSpace: 'nowrap'}}>{it[1]}</div> : null}
            {on ? (
              <svg style={{marginRight: 22, width: 60, height: 60, flexShrink: 0, transform: `scale(${p}) rotate(-6deg)`}} viewBox="0 0 60 60">
                <path d="M8 32 L24 48 L52 12" fill="none" stroke={INK} strokeWidth={15} strokeLinecap="round" strokeLinejoin="round" />
                <path d="M8 32 L24 48 L52 12" fill="none" stroke={GREEN} strokeWidth={8} strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            ) : null}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// 階段: d = {title, sub, unit, lo, hi, steps: [[名前, 値, 小さい注記]], stamp?}。段 i で i 本目が立つ
const Stack: React.FC<V> = ({f, at, d}) => {
  const n = d.steps.length, cw = 1640 / n, base = 776;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
      {d.steps.map((s: any[], i: number) => {
        const a = i === 0 ? at(0) + 8 : at(i);
        if (f < a) return (
          <div key={i} style={{position: 'absolute', left: 140 + i * cw + 10, top: base - 300, width: cw - 20, height: 300, opacity: fade(f, at(0) + 10 + i * 2)}}>
            <div style={{height: 96, textAlign: 'center', fontFamily: F2, fontSize: 56, lineHeight: '96px', color: 'rgba(58,36,24,.28)'}}>？</div>
            <div style={{height: 204, boxSizing: 'border-box', border: '4px dashed rgba(58,36,24,.3)', borderRadius: '16px 16px 0 0', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end'}}>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: 28, lineHeight: 1.22, color: 'rgba(58,36,24,.45)', textAlign: 'center', padding: '0 6px', marginBottom: 30}}>{i ? `＋${s[0]}` : s[0]}</div>
            </div>
          </div>
        );
        const g = interpolate(f, [a, a + 16], [0, 1], {...clamp, easing: (t) => 1 - Math.pow(1 - t, 3)}), last = i === n - 1;
        const h = (110 + ((s[1] - d.lo) / (d.hi - d.lo)) * 290) * g;
        return (
          <div key={i} style={{position: 'absolute', left: 140 + i * cw + 10, top: base - h - 96, width: cw - 20, height: h + 96}}>
            <div style={{height: 96, textAlign: 'center', fontFamily: F2, fontSize: last ? 76 : 60, lineHeight: '96px', color: last ? RED : i === 0 ? INK : '#D98A00', ...outline(10, '#fff'), whiteSpace: 'nowrap', transform: `scale(${pop(f, a + 8, 8)})`}}>
              {num(s[1] * g, d.dec || 0)}<span style={{fontSize: last ? 40 : 32}}>{d.unit}</span>
            </div>
            <div style={{height: h, boxSizing: 'border-box', border: `5px solid ${INK}`, borderRadius: '16px 16px 0 0', background: last ? `linear-gradient(180deg,#FFD866,${GOLD})` : i === 0 ? '#D9D2CB' : '#8EC5F5', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'flex-end', overflow: 'hidden'}}>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: 28, lineHeight: 1.22, color: INK, textAlign: 'center', padding: '0 6px'}}>{i ? `＋${s[0]}` : s[0]}</div>
              <div style={{fontFamily: F1, fontWeight: 800, fontSize: 22, color: INK, opacity: 0.75, marginBottom: 6}}>{s[2]}</div>
            </div>
          </div>
        );
      })}
      <DStamp f={f} at={at} s={d.stamp} />
    </AbsoluteFill>
  );
};

// 大きい字: d = {top, big, bottom?, color?, size?}
const Big: React.FC<V> = ({f, at, d}) => (
  <AbsoluteFill>
    <SpeedLines f={f} op={0.3} />
    <div style={{position: 'absolute', left: 0, right: 0, top: 170, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 60, color: '#fff', ...outline(14), transform: `scale(${pop(f, at(0), 13)})`}}>{d.top}</div>
    {f >= at(1) ? (
      <div style={{position: 'absolute', left: 0, right: 0, top: 290, textAlign: 'center', transform: `scale(${pop(f, at(1), 8)}) rotate(-3deg)`}}>
        <Burst x={960} y={150} r={280} color="#fff" f={f} op={0.5} />
        <div style={{position: 'relative', fontFamily: F2, fontSize: d.size || 190, lineHeight: 1.25, color: d.color || GOLD, ...outline(28), whiteSpace: 'nowrap'}}>{d.big}</div>
      </div>
    ) : null}
    {d.bottom && f >= at(2) ? (
      <div style={{position: 'absolute', left: 0, right: 0, top: 640, textAlign: 'center', transform: `scale(${pop(f, at(2))})`}}>
        <span style={{fontFamily: F1, fontWeight: 900, fontSize: 44, color: INK, background: '#fff', border: `5px solid ${INK}`, borderRadius: 30, padding: '6px 34px'}}>{d.bottom}</span>
      </div>
    ) : null}
  </AbsoluteFill>
);

// 並べて比べる: d = {title, sub, cards: [{head, pre?, big, unit, foot?, kind}], note?: [段, 文], stamp?}
const Duo: React.FC<V> = ({f, at, d}) => {
  const n = d.cards.length, gap = 50, cw = (1640 - gap * (n - 1)) / n;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      {d.cards.map((c: any, i: number) => {
        const a = at(1 + i);
        if (f < a) return (
          <div key={i} style={{position: 'absolute', left: 140 + i * (cw + gap), top: 232, width: cw, height: 540, opacity: fade(f, at(0) + 6 + i * 3)}}>
            <div style={{width: '100%', height: '100%', boxSizing: 'border-box', border: '5px dashed rgba(58,36,24,.35)', borderRadius: 28, background: 'rgba(255,253,246,.72)', textAlign: 'center', overflow: 'hidden'}}>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: n > 2 ? 36 : 46, color: 'rgba(58,36,24,.55)', background: '#EFE9E2', padding: '10px 0', borderBottom: '5px dashed rgba(58,36,24,.35)', whiteSpace: 'nowrap'}}>{c.head}</div>
              <div style={{marginTop: 76, fontFamily: F2, fontSize: n > 2 ? 112 : 150, lineHeight: 1.2, color: 'rgba(58,36,24,.25)'}}>？</div>
            </div>
          </div>
        );
        const p = pop(f, a, 12), k = KCOL[c.kind || 'mid'];
        return (
          <div key={i} style={{position: 'absolute', left: 140 + i * (cw + gap), top: 232, width: cw, height: 540, transform: `translateY(${(1 - p) * 400}px) rotate(${c.kind === 'hi' ? -1.2 : c.kind === 'lo' ? 1.2 : 0}deg)`, opacity: Math.min(1, p * 2)}}>
            <div style={{width: '100%', height: '100%', ...card({background: k.bg}), textAlign: 'center', overflow: 'hidden'}}>
              <div style={{fontFamily: F1, fontWeight: 900, fontSize: n > 2 ? 36 : 46, color: '#fff', background: k.tag, padding: '10px 0', borderBottom: `5px solid ${INK}`, whiteSpace: 'nowrap'}}>{c.head}</div>
              <div style={{height: 76, lineHeight: '86px', fontFamily: F1, fontWeight: 900, fontSize: 34, color: INK, whiteSpace: 'nowrap'}}>{c.pre || ''}</div>
              <div style={{fontFamily: F2, fontSize: n > 2 ? 112 : 150, lineHeight: 1.2, color: k.val, whiteSpace: 'nowrap', transform: `scale(${pop(f, a + 6, 8)})`}}>{c.big}<span style={{fontSize: n > 2 ? 52 : 68}}>{c.unit}</span></div>
              {c.foot ? <div style={{display: 'inline-block', marginTop: 16, fontFamily: F1, fontWeight: 900, fontSize: n > 2 ? 28 : 32, color: INK, background: '#fff', border: `4px solid ${INK}`, borderRadius: 18, padding: '2px 22px', whiteSpace: 'nowrap'}}>{c.foot}</div> : null}
            </div>
          </div>
        );
      })}
      {d.note ? <NotePill f={f} at={at(d.note[0])} text={d.note[1]} /> : null}
      <DStamp f={f} at={at} s={d.stamp} />
    </AbsoluteFill>
  );
};

// 過去の動画を勧める: d = {img（サムネ）, title, lead}
const RefV: React.FC<V> = ({f, at, d}) => {
  const p = pop(f, at(0), 13);
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text="あわせて見たい動画" sub="右上のカード・概要欄のリンクから" />
      <div style={{position: 'absolute', left: 150, top: 250, width: 800, height: 450, ...card({borderRadius: 24}), overflow: 'hidden', transform: `scale(${p}) rotate(-2deg)`}}>
        <Img src={staticFile(d.img)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </div>
      <div style={{position: 'absolute', left: 1010, top: 262, width: 790, fontFamily: F1, fontWeight: 900, fontSize: 52, lineHeight: 1.36, color: '#fff', ...outline(12), opacity: fade(f, at(0) + 8)}}>{d.title}</div>
      <div style={{position: 'absolute', left: 1010, top: 640, fontFamily: F1, fontWeight: 900, fontSize: 36, color: INK, background: '#FFE9A8', border: `5px solid ${INK}`, borderRadius: 24, padding: '4px 26px', transform: `scale(${pop(f, at(0) + 14)})`, transformOrigin: 'left center', whiteSpace: 'nowrap'}}>{d.lead}</div>
    </AbsoluteFill>
  );
};

// 最後の画像（全動画共通の「登録・高評価・ハイプ」）: d = {img, w, h}
const EndC: React.FC<V> = ({f, at, d}) => {
  const hh = 690, ww = Math.round((hh * (d.w || 1536)) / (d.h || 1024));
  return (
    <AbsoluteFill>
      <div style={{position: 'absolute', left: (1920 - ww) / 2, top: 108, width: ww, height: hh, ...card({borderRadius: 24}), overflow: 'hidden', transform: `scale(${pop(f, at(0), 14)})`}}>
        <Img src={staticFile(d.img)} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      </div>
    </AbsoluteFill>
  );
};

// つかみ（数字の問いかけ）: d = {l1, tag, l2, from, to}
const JHook: React.FC<V> = ({f, at, d}) => {
  const p0 = pop(f, at(0), 13);
  return (
    <AbsoluteFill>
      <SpeedLines f={f} op={0.45} />
      <div style={{position: 'absolute', left: 90, top: 118, transform: `translateX(${(1 - p0) * -900}px) rotate(-3deg)`, fontFamily: F2, fontSize: 150, color: '#fff', ...outline(26), filter: `drop-shadow(8px 10px 0 ${RED})`, whiteSpace: 'nowrap'}}>{d.l1}</div>
      <div style={{position: 'absolute', left: 1130, top: 190, transform: `scale(${pop(f, at(0) + 10, 9)}) rotate(4deg)`, fontFamily: F1, fontWeight: 900, fontSize: 60, color: '#fff', background: BLUE, border: `6px solid ${INK}`, borderRadius: 22, padding: '2px 30px', boxShadow: `6px 8px 0 ${INK}`, whiteSpace: 'nowrap'}}>{d.tag}</div>
      {f >= at(1) ? (
        <>
          <div style={{position: 'absolute', left: 330, top: 400, fontFamily: F1, fontWeight: 900, fontSize: 44, color: INK, background: 'rgba(255,253,244,.94)', border: `4px solid ${INK}`, borderRadius: 26, padding: '4px 26px', transform: `scale(${pop(f, at(1))})`, transformOrigin: 'left center', whiteSpace: 'nowrap'}}>{d.l2}</div>
          <div style={{position: 'absolute', left: 330, top: 488, fontFamily: F2, fontSize: 180, color: '#fff', ...outline(26), whiteSpace: 'nowrap', transform: `scale(${pop(f, at(1) + 6, 9)})`, transformOrigin: 'left center'}}>{d.from}</div>
        </>
      ) : null}
      {f >= at(2) ? (
        <>
          <div style={{position: 'absolute', left: 985, top: 540, fontFamily: F2, fontSize: 130, color: GOLD, ...outline(22), transform: `scale(${pop(f, at(2), 9)})`}}>→</div>
          <div style={{position: 'absolute', left: 1160, top: 470, transform: `rotate(-5deg) scale(${pop(f, at(2) + 6, 7)})`}}>
            <Burst x={230} y={130} r={250} color={GOLD} f={f} op={0.9} />
            <div style={{position: 'relative', fontFamily: F2, fontSize: d.toSize || 210, color: RED, ...outline(30, '#fff'), whiteSpace: 'nowrap'}}>{d.to}</div>
          </div>
        </>
      ) : null}
    </AbsoluteFill>
  );
};

// ==== 2026-12-31 追加（「期待値競馬の始め方」の回から）: 式・天びん・折れ線と、回ごとの雰囲気（theme）====
// 段の決まり: formula＝0 題と式・1〜 行／scale＝0 題と空の天びん・1 左のおもり・2 右のおもり（傾く）・3 判定のスタンプ／line＝0 題と枠・1 線を引く・2 最後の数字・3 いちばん低い所
// かけ算の式: d = {title, sub, rows: [{p, o, ev, verdict, kind}]}
const Formula: React.FC<V> = ({f, at, d}) => {
  const p0 = pop(f, at(0) + 6, 12), HD = d.heads || ['勝つ確率', 'オッズ', '期待値'], OPS = d.ops || ['×', '＝'];
  const head = (t: string, bg: string) => <div style={{width: 330, height: 104, lineHeight: '92px', boxSizing: 'border-box', textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 50, color: '#fff', background: bg, border: `6px solid ${INK}`, borderRadius: 24, boxShadow: `6px 8px 0 rgba(58,36,24,.85)`}}>{t}</div>;
  const op = (t: string) => <div style={{width: 110, textAlign: 'center', fontFamily: F2, fontSize: 76, color: '#fff', ...outline(14)}}>{t}</div>;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 250, top: 200, width: 1420, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${p0})`}}>
        {head(HD[0], BLUE)}{op(OPS[0])}{head(HD[1], GREEN)}{op(OPS[1])}{head(HD[2], RED)}
      </div>
      {d.rows.map((r: any, i: number) => {
        const a = at(1 + i), on = f >= a, k = KCOL[r.kind || 'mid'];
        const cell = (t: string, delay: number, big = false) => (on
          ? <div style={{width: 290, textAlign: 'center', fontFamily: F2, fontSize: big ? 92 : 72, color: big ? k.val : INK, transform: `scale(${pop(f, a + delay, 9)})`, whiteSpace: 'nowrap'}}>{t}</div>
          : <div style={{width: 290, textAlign: 'center', fontFamily: F2, fontSize: 64, color: 'rgba(58,36,24,.25)'}}>？</div>);
        const sym = (t: string) => <div style={{width: 84, textAlign: 'center', fontFamily: F2, fontSize: 54, color: INK, opacity: on ? 0.65 : 0.25}}>{t}</div>;
        return (
          <div key={i} style={{position: 'absolute', left: 150, top: 338 + i * 150, width: 1620, height: 132, boxSizing: 'border-box', display: 'flex', alignItems: 'center', borderRadius: 26, opacity: fade(f, at(0) + 8 + i * 3),
            background: on ? k.bg : 'rgba(255,253,246,.72)', border: on ? `6px solid ${INK}` : '5px dashed rgba(58,36,24,.35)', boxShadow: on ? '8px 10px 0 rgba(58,36,24,.85)' : 'none', transform: `translateX(${on ? (1 - pop(f, a, 13)) * -80 : 0}px)`}}>
            <div style={{width: 40}} />
            {cell(r.p, 0)}{sym(OPS[0])}{cell(r.o, 5)}{sym(OPS[1])}{cell(r.ev, 12, true)}
            <div style={{flex: 1}} />
            {on ? <div style={{marginRight: 28, fontFamily: F1, fontWeight: 900, fontSize: 32, color: '#fff', background: k.tag, border: `4px solid ${INK}`, borderRadius: 18, padding: '4px 20px', whiteSpace: 'nowrap', transform: `scale(${pop(f, a + 18)})`}}>{r.verdict}</div> : null}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// 天びん: d = {title, sub, unit, left: {label, val}, right: {label, val}, verdict: {text, color}}。重いほうが下がる
const Scale: React.FC<V> = ({f, at, d}) => {
  const L = 430, PX = 960, PY = 322, diff = d.left.val - d.right.val, fin = Math.sign(diff) * (6 + Math.min(6, Math.abs(diff)));
  const sw = (a0: number) => (f < a0 ? 0 : spring({frame: f - a0, fps: FPS, config: {damping: 6, stiffness: 60, mass: 1}}));
  const ang = 7 * sw(at(1) + 6) + (fin - 7) * sw(at(2) + 6), th = (ang * Math.PI) / 180;
  const ends = [{x: PX - L * Math.cos(th), y: PY + L * Math.sin(th)}, {x: PX + L * Math.cos(th), y: PY - L * Math.sin(th)}];
  const heavy = diff > 0 ? 0 : 1;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <svg style={{position: 'absolute', inset: 0, opacity: fade(f, at(0) + 4)}} viewBox="0 0 1920 1080">
        <rect x={PX - 16} y={PY} width={32} height={452} rx={10} fill="#8A6A52" stroke={INK} strokeWidth={6} />
        <rect x={PX - 170} y={PY + 440} width={340} height={34} rx={14} fill="#8A6A52" stroke={INK} strokeWidth={6} />
        <line x1={ends[0].x} y1={ends[0].y} x2={ends[1].x} y2={ends[1].y} stroke={INK} strokeWidth={30} strokeLinecap="round" />
        <line x1={ends[0].x} y1={ends[0].y} x2={ends[1].x} y2={ends[1].y} stroke={GOLD} strokeWidth={18} strokeLinecap="round" />
        {ends.map((e, i) => (
          <g key={i}>
            <line x1={e.x} y1={e.y} x2={e.x - 200} y2={e.y + 78} stroke={INK} strokeWidth={6} />
            <line x1={e.x} y1={e.y} x2={e.x + 200} y2={e.y + 78} stroke={INK} strokeWidth={6} />
            <circle cx={e.x} cy={e.y} r={15} fill="#fff" stroke={INK} strokeWidth={6} />
          </g>
        ))}
        <circle cx={PX} cy={PY} r={26} fill={RED} stroke={INK} strokeWidth={7} />
      </svg>
      {[d.left, d.right].map((w: any, i: number) => {
        const a = at(1 + i), on = f >= a, e = ends[i], p = on ? pop(f, a, 9) : 0, win = on && f >= at(2) + 14 && i === heavy;
        return (
          <div key={i} style={{position: 'absolute', left: e.x - 240, top: e.y + 72, width: 480, height: 250, boxSizing: 'border-box', borderRadius: 26, textAlign: 'center', overflow: 'hidden', opacity: fade(f, at(0) + 6),
            background: on ? (win ? '#FFF1C2' : CREAM) : 'rgba(255,253,246,.72)', border: on ? `6px solid ${INK}` : '5px dashed rgba(58,36,24,.35)', boxShadow: on ? '8px 10px 0 rgba(58,36,24,.85)' : 'none'}}>
            <div style={{fontFamily: F1, fontWeight: 900, fontSize: 34, color: on ? '#fff' : 'rgba(58,36,24,.55)', background: on ? (i ? GREEN : BLUE) : '#EFE9E2', padding: '8px 0', borderBottom: on ? `5px solid ${INK}` : '5px dashed rgba(58,36,24,.35)', whiteSpace: 'nowrap'}}>{w.label}</div>
            {on
              ? <div style={{fontFamily: F2, fontSize: 124, lineHeight: '176px', color: win ? '#D98A00' : INK, transform: `translateY(${(1 - Math.min(1, p)) * -120}px) scale(${0.6 + 0.4 * Math.min(1.1, p)})`, whiteSpace: 'nowrap'}}>{num(w.val, 1)}<span style={{fontSize: 60}}>{d.unit}</span></div>
              : <div style={{fontFamily: F2, fontSize: 110, lineHeight: '176px', color: 'rgba(58,36,24,.25)'}}>？</div>}
          </div>
        );
      })}
      {d.verdict && f >= at(3) ? <Stamp f={f} at={at(3)} x={ends[1 - heavy].x} y={680} text={d.verdict.text} color={d.verdict.color} size={92} rot={-4} /> : null}
    </AbsoluteFill>
  );
};

// 折れ線（残高の動き）: d = {title, sub, x0, x1, series: [{name, color, pts}], end, endColor, low?, foot?}
const LineV: React.FC<V> = ({f, at, d}) => {
  const X0 = 300, X1 = 1640, Y0 = 300, Y1 = 730, all = d.series.flatMap((s: any) => s.pts as number[]).concat([0]);
  const lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.12 || 1, mn = lo - pad, mx = hi + pad;
  const yy = (v: number) => Y1 - ((v - mn) / (mx - mn)) * (Y1 - Y0);
  const g = interpolate(f, [at(1), at(1) + 75], [0, 1], {...clamp, easing: (t) => 1 - Math.pow(1 - t, 2)});
  const man = (v: number) => (Math.abs(v) >= 10000 ? `${v < 0 ? '−' : ''}${(Math.abs(v) / 10000).toFixed(0)}万円` : `${v < 0 ? '−' : ''}${Math.abs(Math.round(v)).toLocaleString('en-US')}円`);
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
      <svg style={{position: 'absolute', inset: 0, opacity: fade(f, at(0) + 8)}} viewBox="0 0 1920 1080">
        <line x1={X0} y1={Y0 - 20} x2={X0} y2={Y1 + 14} stroke={INK} strokeWidth={6} strokeLinecap="round" />
        <line x1={X0} y1={yy(0)} x2={X1 + 30} y2={yy(0)} stroke={INK} strokeWidth={5} strokeDasharray="14 12" opacity={0.6} />
        {d.series.map((s: any, k: number) => {
          const n = s.pts.length, m = Math.max(1, g * (n - 1)), xs = (i: number) => X0 + (i / (n - 1)) * (X1 - X0);
          const pts: [number, number][] = [];
          for (let i = 0; i <= Math.floor(m); i++) pts.push([xs(i), yy(s.pts[i])]);
          const fr = m - Math.floor(m), j = Math.floor(m);
          if (j < n - 1 && fr > 0) pts.push([xs(j + fr), yy(s.pts[j] + (s.pts[j + 1] - s.pts[j]) * fr)]);
          const path = pts.map((q, i) => `${i ? 'L' : 'M'}${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join(' '), last = pts[pts.length - 1];
          if (f < at(1)) return null;
          return (
            <g key={k}>
              <path d={`${path} L${last[0]} ${yy(0)} L${X0} ${yy(0)} Z`} fill={s.color} opacity={0.18} />
              <path d={path} fill="none" stroke={INK} strokeWidth={15} strokeLinejoin="round" strokeLinecap="round" />
              <path d={path} fill="none" stroke={s.color} strokeWidth={8} strokeLinejoin="round" strokeLinecap="round" />
              <circle cx={last[0]} cy={last[1]} r={16 + Math.sin(f / 4) * 2} fill="#fff" stroke={INK} strokeWidth={7} />
            </g>
          );
        })}
      </svg>
      <div style={{position: 'absolute', left: 110, top: yy(0) - 24, width: 170, textAlign: 'right', fontFamily: F1, fontWeight: 900, fontSize: 32, color: INK, opacity: fade(f, at(0) + 8)}}>0円</div>
      <div style={{position: 'absolute', left: 110, top: yy(hi) - 24, width: 170, textAlign: 'right', fontFamily: F1, fontWeight: 900, fontSize: 28, color: 'rgba(58,36,24,.6)', opacity: yy(0) - yy(hi) > 60 ? fade(f, at(0) + 8) : 0}}>{man(hi)}</div>
      <div style={{position: 'absolute', left: 110, top: yy(lo) - 24, width: 170, textAlign: 'right', fontFamily: F1, fontWeight: 900, fontSize: 28, color: 'rgba(58,36,24,.6)', opacity: lo < 0 && !d.low ? fade(f, at(0) + 8) : 0}}>{man(lo)}</div>
      <div style={{position: 'absolute', left: X0 - 10, top: 742, fontFamily: F1, fontWeight: 900, fontSize: 30, color: INK, opacity: fade(f, at(0) + 8)}}>{d.x0}</div>
      <div style={{position: 'absolute', left: X1 - 100, top: 742, fontFamily: F1, fontWeight: 900, fontSize: 30, color: INK, opacity: fade(f, at(0) + 8)}}>{d.x1}</div>
      {d.end && f >= at(2) ? (() => {
        const s = d.series[0], rise = s.pts[s.pts.length - 1] >= s.pts[0];
        return <div style={{position: 'absolute', left: X0 + 60, top: rise ? Y0 - 30 : Y1 - 140, transform: `scale(${pop(f, at(2), 8)})`, transformOrigin: 'left center', fontFamily: F2, fontSize: 84, color: d.endColor || RED, ...outline(14, '#fff'), filter: `drop-shadow(5px 6px 0 ${INK})`, whiteSpace: 'nowrap'}}>{d.end}</div>;
      })() : null}
      {d.low && f >= at(3) ? (() => {
        const s = d.series[0], mi = s.pts.indexOf(Math.min(...s.pts)), lx = X0 + (mi / (s.pts.length - 1)) * (X1 - X0), ly = yy(s.pts[mi]);
        return (
          <>
            <div style={{position: 'absolute', left: lx - 20, top: ly - 20, width: 40, height: 40, borderRadius: '50%', boxSizing: 'border-box', background: RED, border: `6px solid ${INK}`, transform: `scale(${pop(f, at(3), 7)})`}} />
            <div style={{position: 'absolute', left: Math.max(330, lx - 40), top: Math.min(ly + 30, 676), fontFamily: F1, fontWeight: 900, fontSize: 34, color: '#fff', background: RED, border: `4px solid ${INK}`, borderRadius: 18, padding: '2px 20px', whiteSpace: 'nowrap', transform: `scale(${pop(f, at(3) + 4)})`, transformOrigin: 'left center'}}>{d.low}</div>
          </>
        );
      })() : null}
      {d.foot ? <NotePill f={f} at={at(1) + 10} text={d.foot} /> : null}
    </AbsoluteFill>
  );
};

// 回ごとの雰囲気: data.theme = {bg（背景の絵）, tint（色のかぶせ）, float（ただよう記号の並び）, floatColor, wipe（画面替わりの光の色）}。無ければ今までどおり
// 金額の配り方の表: d = {title, sub, rows: [{name, odds, bet, pay, w(棒の長さ 0〜1), kind}], total, result?: {text, kind}}。段1＝買う金額／段2＝払い戻し／段3＝結論
const Split: React.FC<V> = ({f, at, d}) => {
  const n = d.rows.length, rh = Math.min(124, 380 / n), y0 = 318;
  const hd = (t: string, x: number, w: number) => <div style={{position: 'absolute', left: x, top: 240, width: w, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 32, color: '#fff', background: INK, borderRadius: 16, padding: '4px 0', opacity: fade(f, at(0) + 6)}}>{t}</div>;
  return (
    <AbsoluteFill>
      <Title f={f} at={at(0)} text={d.title} sub={d.sub} />
      <div style={{position: 'absolute', left: 80, top: 220, width: 1760, height: 580, ...card(), opacity: fade(f, at(0) + 4)}} />
      {hd('買い目', 120, 300)}{hd('オッズ', 440, 220)}{hd('買う金額', 680, 520)}{hd('当たったときの払い戻し', 1220, 580)}
      {d.rows.map((r: any, i: number) => {
        const a1 = at(1) + i * 5, a2 = at(2) + i * 6, k = KCOL[r.kind || 'mid'], top = y0 + i * rh;
        const g = interpolate(f, [a1, a1 + 16], [0, 1], {...clamp, easing: (t) => 1 - Math.pow(1 - t, 3)});
        return (
          <div key={i} style={{position: 'absolute', left: 0, top, width: 1920, height: rh, opacity: fade(f, at(0) + 8 + i * 3)}}>
            <div style={{position: 'absolute', left: 120, top: rh / 2 - 38, width: 300, height: 76, lineHeight: '66px', boxSizing: 'border-box', textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 40, color: '#fff', background: BLUE, border: `5px solid ${INK}`, borderRadius: 18, whiteSpace: 'nowrap'}}>{r.name}</div>
            <div style={{position: 'absolute', left: 440, top: rh / 2 - 46, width: 220, textAlign: 'center', fontFamily: F2, fontSize: 64, color: INK, whiteSpace: 'nowrap'}}>{r.odds}</div>
            {f >= a1 ? (
              <>
                <div style={{position: 'absolute', left: 690, top: rh * 0.2, width: Math.max(10, 250 * r.w * g), height: rh * 0.6, background: `linear-gradient(180deg,#FFD866,${GOLD})`, border: `5px solid ${INK}`, borderRadius: 14, boxSizing: 'border-box'}} />
                <div style={{position: 'absolute', left: 690 + 250 * r.w * g + 16, top: rh / 2 - 42, fontFamily: F2, fontSize: 58, color: '#D98A00', ...outline(8, '#fff'), whiteSpace: 'nowrap'}}>{r.bet}</div>
              </>
            ) : <div style={{position: 'absolute', left: 690, top: rh * 0.2, width: 300, height: rh * 0.6, border: '4px dashed rgba(58,36,24,.3)', borderRadius: 14, boxSizing: 'border-box'}} />}
            {f >= a2 ? (
              <div style={{position: 'absolute', left: 1220, top: rh / 2 - 48, width: 580, height: 96, lineHeight: '84px', boxSizing: 'border-box', textAlign: 'center', fontFamily: F2, fontSize: 64, color: k.val, background: k.bg, border: `5px solid ${INK}`, borderRadius: 20, whiteSpace: 'nowrap', transform: `scale(${pop(f, a2, 9)})`}}>{r.pay}{r.tag ? <span style={{fontFamily: F1, fontWeight: 900, fontSize: 28, color: INK, marginLeft: 14}}>{r.tag}</span> : null}</div>
            ) : <div style={{position: 'absolute', left: 1220, top: rh / 2 - 48, width: 580, height: 96, lineHeight: '90px', boxSizing: 'border-box', textAlign: 'center', fontFamily: F2, fontSize: 56, color: 'rgba(58,36,24,.28)', border: '4px dashed rgba(58,36,24,.3)', borderRadius: 20}}>？</div>}
          </div>
        );
      })}
      <div style={{position: 'absolute', left: 120, top: 706, fontFamily: F1, fontWeight: 900, fontSize: 40, color: INK, background: '#fff', border: `5px solid ${INK}`, borderRadius: 20, padding: '4px 28px', whiteSpace: 'nowrap', opacity: fade(f, at(1))}}>合計 <span style={{fontFamily: F2, fontSize: 52, color: '#D98A00'}}>{d.total}</span></div>
      {d.result && f >= at(3) ? (
        <div style={{position: 'absolute', left: 580, top: 700, fontFamily: F2, fontSize: 50, color: '#fff', background: KCOL[d.result.kind || 'mid'].tag, border: `6px solid ${INK}`, borderRadius: 24, padding: '6px 34px', boxShadow: `6px 8px 0 rgba(58,36,24,.85)`, whiteSpace: 'nowrap', transform: `scale(${pop(f, at(3), 8)}) rotate(-1.5deg)`, transformOrigin: 'left center'}}>{d.result.text}</div>
      ) : null}
    </AbsoluteFill>
  );
};
const Floaters: React.FC<{f: number; th: any}> = ({f, th}) => (
  <AbsoluteFill>
    {Array.from({length: 14}).map((_, i) => {
      const s = th.float[i % th.float.length], size = 64 + ((i * 37) % 80), sp = 0.35 + (i % 4) * 0.12;
      const x = ((i * 263 + 90) % 1840) + Math.sin(f / 70 + i) * 26, y = 1180 - ((f * sp + i * 211) % 1320);
      return <div key={i} style={{position: 'absolute', left: x, top: y, fontFamily: F2, fontSize: size, color: th.floatColor || '#fff', opacity: 0.2, transform: `rotate(${Math.sin(f / 90 + i * 1.7) * 14}deg)`}}>{s}</div>;
    })}
  </AbsoluteFill>
);

const VIEWS: Record<string, React.FC<V>> = {hook: Hook, ladder: Ladder, zero: Zero, top3: Top3, dots: Dots, bars: Bars, kyoto: Kyoto, runs: Runs, prev10: Prev10, next: Next,
  gbars: GBars, checks: Checks, stack: Stack, big: Big, duo: Duo, refv: RefV, endc: EndC, jhook: JHook, formula: Formula, scale: Scale, line: LineV, split: Split};
const FULL = new Set(['hook']); // 背景の絵をぼかさずに見せる画面

// ---- 上の帯 ----
const TopBar: React.FC<{p: MotionProps; f: number}> = ({p, f}) => {
  let cur = 0;
  for (const [fr, i] of p.chapterAt) if (f >= fr) cur = i;
  const D = p.data;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1920, height: 84, background: `linear-gradient(180deg, rgba(58,36,24,.92), rgba(58,36,24,.78))`, borderBottom: `5px solid ${GOLD}`, display: 'flex', alignItems: 'center'}}>
      <div style={{marginLeft: 28, fontFamily: F2, fontSize: 40, color: '#fff'}}>{D.race} <span style={{fontSize: 30, color: GOLD}}>{D.year}</span></div>
      <div style={{marginLeft: 12, fontFamily: F2, fontSize: 26, color: '#fff', background: GREEN, borderRadius: 10, padding: '0 12px', border: '3px solid #fff'}}>{D.grade}</div>
      <div style={{flex: 1}} />
      {p.chapters.map((c, i) => {
        const on = i === cur, done = i < cur;
        return (
          <div key={i} style={{display: 'flex', alignItems: 'center'}}>
            {i ? <div style={{width: 34, height: 6, background: done || on ? GOLD : 'rgba(255,255,255,.35)'}} /> : null}
            <div style={{fontFamily: F1, fontWeight: 900, fontSize: on ? 34 : 26, color: on ? INK : done ? GOLD : 'rgba(255,255,255,.7)', background: on ? GOLD : 'transparent', border: `4px solid ${on || done ? GOLD : 'rgba(255,255,255,.45)'}`, borderRadius: 26, padding: on ? '2px 24px' : '0 16px',
              transform: `translateY(${on ? Math.sin(f / 6) * 2 : 0}px)`}}>{c}</div>
          </div>
        );
      })}
      <div style={{width: 28}} />
    </div>
  );
};

// ---- 下: 聞き役・アスメシくん・吹き出し ----
const rich = (t: string) => t.split(/(<y>.*?<\/y>|<r>.*?<\/r>)/).filter(Boolean).map((s, i) => {
  const m = s.match(/^<(y|r)>(.*)<\/\1>$/);
  if (!m) return <span key={i}>{s}</span>;
  return m[1] === 'y'
    ? <span key={i} style={{color: '#C96A00', background: 'linear-gradient(transparent 62%, #FFE27A 62%)'}}>{m[2]}</span>
    : <span key={i} style={{color: RED, background: 'linear-gradient(transparent 62%, #FFD0CA 62%)'}}>{m[2]}</span>;
});
const Talk: React.FC<{p: MotionProps; f: number}> = ({p, f}) => {
  let li = -1;
  for (let i = 0; i < p.lines.length; i++) if (f >= p.lines[i].from - 2) li = i;
  const ln = li >= 0 ? p.lines[li] : null;
  const talking = ln && f <= ln.to + 2 ? ln.speaker : '';
  const amp = p.amp[Math.min(p.amp.length - 1, f)] || 0;
  const pose = ln ? ln.pose : {asumeshi: 'point', fan: 'smile'};
  const prev = li > 0 ? p.lines[li - 1].pose : pose;
  const ch = (who: 'asumeshi' | 'fan') => {
    const on = talking === who, right = who === 'asumeshi', h = right ? 318 : 292;
    const changed = ln && prev[who] !== pose[who] ? pop(f, ln.from - 2, 8) : 1;
    const bob = on ? -amp * 16 : 0, sq = on ? 1 + amp * 0.05 : 1;
    return (
      <div style={{position: 'absolute', bottom: -8, [right ? 'right' : 'left']: right ? 26 : 22, height: h, transformOrigin: 'bottom center',
        transform: `translateY(${bob}px) scale(${(on ? 1.04 : 0.95) * (0.8 + 0.2 * changed)}, ${(on ? 1.04 : 0.95) * sq * (0.8 + 0.2 * changed)})`, filter: on ? `drop-shadow(0 0 14px ${right ? PINK : '#7CC8FF'})` : 'brightness(.9)'}}>
        <Img src={staticFile(`${right ? 'asu' : 'fan'}_${pose[who] || (right ? 'point' : 'smile')}.png`)} style={{height: '100%'}} />
      </div>
    );
  };
  const who = ln ? ln.speaker : 'asumeshi', right = who === 'asumeshi';
  const bp = ln ? pop(f, ln.from - 2, 13) : 0;
  const len = ln ? ln.text.replace(/<\/?[yr]>/g, '').length : 0, fs = len > 74 ? 34 : len > 58 ? 38 : len > 44 ? 42 : 48;
  return (
    <>
      <div style={{position: 'absolute', left: 0, bottom: 0, width: 1920, height: 150, background: 'linear-gradient(180deg, rgba(58,36,24,0), rgba(58,36,24,.55))'}} />
      {ch('fan')}
      {ch('asumeshi')}
      {ln ? (
        <div style={{position: 'absolute', left: 392, top: 842, width: 1136, height: 212, transformOrigin: right ? 'right center' : 'left center', transform: `scale(${0.85 + 0.15 * bp})`, opacity: Math.min(1, bp * 2.5)}}>
          <div style={{position: 'absolute', inset: 0, background: right ? '#FFFDF4' : '#EAF6FF', border: `6px solid ${INK}`, borderRadius: 40, boxShadow: `6px 8px 0 rgba(58,36,24,.85)`, boxSizing: 'border-box'}} />
          <svg style={{position: 'absolute', top: 70, [right ? 'right' : 'left']: -46, width: 56, height: 60, transform: right ? 'none' : 'scaleX(-1)'}} viewBox="0 0 56 60">
            <path d="M0 6 L52 30 L0 54 Z" fill={right ? '#FFFDF4' : '#EAF6FF'} stroke={INK} strokeWidth={6} strokeLinejoin="round" />
            <rect x={-4} y={8} width={10} height={44} fill={right ? '#FFFDF4' : '#EAF6FF'} />
          </svg>
          <div style={{position: 'absolute', left: 14, top: -24, fontFamily: F1, fontWeight: 900, fontSize: 26, color: '#fff', background: right ? PINK : BLUE, border: `4px solid ${INK}`, borderRadius: 16, padding: '0 16px', ...(right ? {left: 'auto', right: 14} : {})}}>{right ? 'アスメシ' : '競馬ファン'}</div>
          <div style={{position: 'absolute', inset: '14px 34px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F1, fontWeight: 900, fontSize: fs, lineHeight: 1.32, color: INK, textAlign: 'center', lineBreak: 'strict'}}>
            <div lang="ja" style={{wordBreak: 'auto-phrase' as never, textWrap: 'balance' as never}}>{rich(ln.text)}</div>
          </div>
        </div>
      ) : null}
    </>
  );
};

// ---- 全体 ----
export const Motion: React.FC<MotionProps> = (p) => {
  const f = useCurrentFrame();
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const fs = [new FontFace(F1, `url(${staticFile('fonts/MPLUSRounded1c-Black.ttf')})`, {weight: '900'}), new FontFace(F1, `url(${staticFile('fonts/MPLUSRounded1c-ExtraBold.ttf')})`, {weight: '800'}), new FontFace(F2, `url(${staticFile('fonts/DelaGothicOne-Regular.ttf')})`)];
    Promise.all(fs.map((x) => x.load())).then((l) => { l.forEach((x) => (document as any).fonts.add(x)); continueRender(h); }).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
  let si = 0;
  for (let i = 0; i < p.segs.length; i++) if (f >= p.segs[i].from) si = i;
  const seg = p.segs[si], View = VIEWS[seg.view] || VIEWS[seg.view.split(':')[0]]; // 「部品名:データ名」なら部品名で引く
  const at = (k: number) => { for (const [s, fr] of seg.steps) if (s >= k) return fr; return 1e9; };
  const TH = p.data.theme || {};
  const full = FULL.has(seg.view), img = (p.data[seg.view] && p.data[seg.view].img && full) ? p.data[seg.view].img : (TH.bg || 'BG1.jpg');
  const z = 1.06 + 0.05 * Math.sin(f / 240), inn = interpolate(f, [seg.from, seg.from + 9], [0, 1], clamp);
  const wipe = si > 0 ? interpolate(f, [seg.from, seg.from + 10], [0, 1], clamp) : 1;
  return (
    <AbsoluteFill style={{background: INK, overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${z}) translateX(${Math.sin(f / 300) * 18}px)`, filter: full ? 'none' : 'blur(7px) saturate(1.15)'}}>
        <Img src={staticFile(img)} style={{width: 1920, height: 1080, objectFit: 'cover'}} />
      </AbsoluteFill>
      {full ? null : <AbsoluteFill style={{background: TH.tint || 'linear-gradient(180deg, rgba(255,246,225,.30), rgba(255,255,255,.10) 55%, rgba(58,36,24,.22))'}} />}
      {!full && TH.float ? <Floaters f={f} th={TH} /> : null}
      <AbsoluteFill style={{opacity: inn}}>{View ? <View f={f} at={at} d={p.data[seg.view] || {}} D={p.data} /> : null}</AbsoluteFill>
      {wipe < 1 ? <div style={{position: 'absolute', top: 0, left: `${wipe * 130 - 30}%`, width: '30%', height: '100%', background: `linear-gradient(90deg, transparent, ${TH.wipe || GOLD}, #fff, transparent)`, transform: 'skewX(-18deg)', opacity: 0.85}} /> : null}
      <TopBar p={p} f={f} />
      <Talk p={p} f={f} />
      <Audio src={staticFile('voice.wav')} />
      {p.bgm ? <Audio src={staticFile(p.bgm)} volume={0.09} loop /> : null}
    </AbsoluteFill>
  );
};


// ==== 縦のショート（2026-12-31 追加）: 本編の「動く図」の画面をそのまま上に置き、下に大きい吹き出しと2人を置く ====
// 時刻表は本編と同じ（build_props.py）。props の w=1080・h=1920 と data.short = {t1（上の小さい行）, t2（大きい行）, foot（下のひとこと）} を足す
export const MotionShort: React.FC<MotionProps> = (p) => {
  const f = useCurrentFrame();
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const fs = [new FontFace(F1, `url(${staticFile('fonts/MPLUSRounded1c-Black.ttf')})`, {weight: '900'}), new FontFace(F1, `url(${staticFile('fonts/MPLUSRounded1c-ExtraBold.ttf')})`, {weight: '800'}), new FontFace(F2, `url(${staticFile('fonts/DelaGothicOne-Regular.ttf')})`)];
    Promise.all(fs.map((x) => x.load())).then((l) => { l.forEach((x) => (document as any).fonts.add(x)); continueRender(h); }).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
  let si = 0;
  for (let i = 0; i < p.segs.length; i++) if (f >= p.segs[i].from) si = i;
  const seg = p.segs[si], View = VIEWS[seg.view] || VIEWS[seg.view.split(':')[0]];
  const at = (k: number) => { for (const [s, fr] of seg.steps) if (s >= k) return fr; return 1e9; };
  const TH = p.data.theme || {}, SH = p.data.short || {}, K = 0.6, BAND = !!SH.band, bc = SH.bandColor || RED, bc2 = SH.bandColor2 || '#B32A18', isEnd = !!SH.end && si === p.segs.length - 1, e0 = p.segs[p.segs.length - 1].from, inn = interpolate(f, [seg.from, seg.from + 9], [0, 1], clamp);
  let li = -1;
  for (let i = 0; i < p.lines.length; i++) if (f >= p.lines[i].from - 2) li = i;
  const ln = li >= 0 ? p.lines[li] : null, talking = ln && f <= ln.to + 2 ? ln.speaker : '', amp = p.amp[Math.min(p.amp.length - 1, f)] || 0;
  const pose = ln ? ln.pose : {asumeshi: 'point', fan: 'smile'}, right = !ln || ln.speaker === 'asumeshi', bp = ln ? pop(f, ln.from - 2, 13) : 0;
  const len = ln ? ln.text.replace(/<\/?[yr]>/g, '').length : 0, fs = len > 60 ? 46 : len > 44 ? 52 : len > 30 ? 58 : 64;
  const ch = (who: 'asumeshi' | 'fan') => {
    const on = talking === who, r = who === 'asumeshi';
    return (
      <div style={{position: 'absolute', top: BAND ? 1195 : 1330, [r ? 'right' : 'left']: BAND ? 70 : 40, height: BAND ? 340 : 400, transformOrigin: 'bottom center', transform: `translateY(${on ? -amp * 18 : 0}px) scale(${on ? 1.05 : 0.93})`, filter: on ? `drop-shadow(0 0 16px ${r ? PINK : '#7CC8FF'})` : 'brightness(.88)'}}>
        <Img src={staticFile(`${r ? 'asu' : 'fan'}_${pose[who] || (r ? 'point' : 'smile')}.png`)} style={{height: '100%'}} />
      </div>
    );
  };
  const t0 = pop(f, 2, 12);
  return (
    <AbsoluteFill style={{background: INK, overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${1.08 + 0.04 * Math.sin(f / 240)})`, filter: 'blur(9px) saturate(1.15)'}}>
        <Img src={staticFile(TH.bg || 'BG1.jpg')} style={{width: 1080, height: 1920, objectFit: 'cover'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: TH.tint || 'linear-gradient(180deg, rgba(58,36,24,.42), rgba(255,246,225,.18) 30%, rgba(255,255,255,.10) 60%, rgba(58,36,24,.40))'}} />
      {BAND ? (
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 372, background: `linear-gradient(180deg, ${bc2}, ${bc} 55%)`, borderBottom: `10px solid ${INK}`, boxShadow: `0 10px 0 ${GOLD}`, boxSizing: 'border-box'}}>
          <div style={{position: 'absolute', left: 0, top: 96, width: 1080, textAlign: 'center', transform: `scale(${0.7 + 0.3 * t0})`, opacity: Math.min(1, t0 * 2)}}>
            <div style={{display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 46, color: INK, background: CREAM, border: `5px solid ${INK}`, borderRadius: 40, padding: '0 34px', whiteSpace: 'nowrap'}}>{SH.t1}</div>
            <div style={{marginTop: 6, fontFamily: F2, fontSize: SH.t2Size || 120, lineHeight: 1.1, color: '#FFE94A', ...outline(22), filter: `drop-shadow(6px 8px 0 ${INK})`, whiteSpace: 'nowrap', transform: `scale(${1 + 0.02 * Math.sin(f / 9)})`}}>{SH.t2}</div>
          </div>
        </div>
      ) : null}
      <div style={{position: 'absolute', left: 0, top: 150, width: 1080, textAlign: 'center', display: BAND ? 'none' : 'block', transform: `scale(${0.7 + 0.3 * t0})`, opacity: Math.min(1, t0 * 2)}}>
        <div style={{display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 50, color: '#fff', background: RED, border: `6px solid ${INK}`, borderRadius: 24, padding: '2px 34px', boxShadow: `6px 8px 0 ${INK}`, transform: 'rotate(-2deg)', whiteSpace: 'nowrap'}}>{SH.t1}</div>
        <div style={{marginTop: 14, fontFamily: F2, fontSize: SH.t2Size || 92, lineHeight: 1.12, color: GOLD, ...outline(20), filter: `drop-shadow(6px 8px 0 ${INK})`, whiteSpace: 'nowrap'}}>{SH.t2}</div>
      </div>
      <div style={{position: 'absolute', left: (1080 - 1920 * K) / 2, top: (BAND ? 392 : 440) - 50 * K, width: 1920 * K, height: 835 * K, overflow: 'hidden'}}>
        <div style={{position: 'relative', width: 1920, height: 1080, transform: `scale(${K})`, transformOrigin: 'top left', opacity: inn}}>
          {View ? <View f={f} at={at} d={p.data[seg.view] || {}} D={p.data} /> : null}
        </div>
      </div>
      {ch('fan')}
      {ch('asumeshi')}
      {ln ? (
        <div style={{position: 'absolute', left: 40, top: BAND ? 895 : 985, width: 1000, height: BAND ? 290 : 330, transformOrigin: right ? 'right bottom' : 'left bottom', transform: `scale(${0.85 + 0.15 * bp})`, opacity: Math.min(1, bp * 2.5)}}>
          <div style={{position: 'absolute', inset: 0, background: right ? '#FFFDF4' : '#EAF6FF', border: `7px solid ${INK}`, borderRadius: 46, boxShadow: `7px 9px 0 rgba(58,36,24,.85)`, boxSizing: 'border-box'}} />
          <svg style={{position: 'absolute', bottom: -48, [right ? 'right' : 'left']: 170, width: 64, height: 60}} viewBox="0 0 64 60">
            <path d="M6 0 L32 54 L58 0 Z" fill={right ? '#FFFDF4' : '#EAF6FF'} stroke={INK} strokeWidth={7} strokeLinejoin="round" />
            <rect x={8} y={-5} width={48} height={11} fill={right ? '#FFFDF4' : '#EAF6FF'} />
          </svg>
          <div style={{position: 'absolute', top: -28, [right ? 'right' : 'left']: 30, fontFamily: F1, fontWeight: 900, fontSize: 34, color: '#fff', background: right ? PINK : BLUE, border: `5px solid ${INK}`, borderRadius: 18, padding: '0 20px'}}>{right ? 'アスメシ' : '競馬ファン'}</div>
          <div style={{position: 'absolute', inset: '20px 40px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F1, fontWeight: 900, fontSize: fs, lineHeight: 1.34, color: INK, textAlign: 'center', lineBreak: 'strict'}}>
            <div lang="ja" style={{wordBreak: 'auto-phrase' as never, textWrap: 'balance' as never}}>{rich(ln.text)}</div>
          </div>
        </div>
      ) : null}
      {BAND && SH.b ? (
        <div style={{position: 'absolute', left: 0, top: 1400, width: 1080, height: 176, background: `linear-gradient(180deg, ${bc}, ${bc2})`, borderTop: `9px solid ${INK}`, borderBottom: `9px solid ${INK}`, boxShadow: `0 -9px 0 ${GOLD}, 0 9px 0 ${GOLD}`, boxSizing: 'border-box'}}>
          <div style={{position: 'absolute', left: 30, top: 0, width: 900, height: 158, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F2, fontSize: SH.bSize || 84, color: '#fff', ...outline(18), whiteSpace: 'nowrap', transform: `scale(${0.75 + 0.25 * pop(f, 14, 10)})`}}>{String(SH.b).split(/<\/?y>/).map((t: string, i: number) => <span key={i} style={{color: i % 2 ? '#FFE94A' : '#fff'}}>{t}</span>)}</div>
        </div>
      ) : null}
      {isEnd ? (
        <AbsoluteFill style={{background: `radial-gradient(circle at 50% 38%, ${bc}, ${bc2})`, opacity: interpolate(f, [e0, e0 + 6], [0, 1], clamp)}}>
          <div style={{position: 'absolute', left: 0, top: 230, width: 1080, textAlign: 'center'}}>
            <div style={{fontFamily: F2, fontSize: 132, lineHeight: 1.16, color: '#FFE94A', ...outline(24), filter: `drop-shadow(7px 9px 0 ${INK})`, transform: `scale(${pop(f, e0 + 3, 9)})`}}>チャンネル登録</div>
            <div style={{fontFamily: F2, fontSize: 168, lineHeight: 1.16, color: '#fff', ...outline(26), filter: `drop-shadow(7px 9px 0 ${INK})`, transform: `scale(${pop(f, e0 + 12, 9)})`}}>高評価</div>
            <div style={{fontFamily: F2, fontSize: 104, lineHeight: 1.2, color: '#FFE94A', ...outline(22), filter: `drop-shadow(7px 9px 0 ${INK})`, transform: `scale(${pop(f, e0 + 21, 9)})`}}>お願いします！</div>
            <div style={{marginTop: 20, fontFamily: F1, fontWeight: 900, fontSize: 46, color: '#fff', ...outline(12), opacity: pop(f, e0 + 30, 13)}}>よければ ハイプも！</div>
          </div>
          <div style={{position: 'absolute', left: 60, top: 880, width: 960, textAlign: 'center', background: CREAM, border: `9px solid ${INK}`, borderRadius: 50, boxShadow: `9px 11px 0 ${INK}`, padding: '26px 0 30px', boxSizing: 'border-box', transform: `scale(${pop(f, e0 + 34, 10)})`}}>
            <div style={{fontFamily: F2, fontSize: 96, lineHeight: 1.2, color: RED}}>詳細は本編を</div>
            <div style={{fontFamily: F2, fontSize: 96, lineHeight: 1.2, color: INK}}>ご確認ください</div>
            <div style={{marginTop: 12, display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 50, color: '#fff', background: INK, borderRadius: 40, padding: '2px 40px'}}>{SH.endNote || '▶ 関連動画から見られます'}</div>
          </div>
          <Img src={staticFile('asu_happy.png')} style={{position: 'absolute', left: 390, top: 1290, height: 330, transform: `translateY(${-10 * Math.abs(Math.sin(f / 7))}px)`}} />
        </AbsoluteFill>
      ) : null}
      {SH.foot && !BAND ? <div style={{position: 'absolute', left: 340, top: 1480, width: 400, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 36, lineHeight: 1.3, color: INK, background: 'rgba(255,253,244,.94)', border: `5px solid ${INK}`, borderRadius: 26, padding: '10px 0', boxSizing: 'border-box', whiteSpace: 'pre-line'}}>{SH.foot}</div> : null}
      <Audio src={staticFile('voice.wav')} />
      {p.bgm ? <Audio src={staticFile(p.bgm)} volume={0.09} loop /> : null}
    </AbsoluteFill>
  );
};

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

const VIEWS: Record<string, React.FC<V>> = {hook: Hook, ladder: Ladder, zero: Zero, top3: Top3, dots: Dots, bars: Bars, kyoto: Kyoto, runs: Runs, prev10: Prev10, next: Next};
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
  const seg = p.segs[si], View = VIEWS[seg.view];
  const at = (k: number) => { for (const [s, fr] of seg.steps) if (s >= k) return fr; return 1e9; };
  const full = FULL.has(seg.view), img = (p.data[seg.view] && p.data[seg.view].img && full) ? p.data[seg.view].img : 'BG1.jpg';
  const z = 1.06 + 0.05 * Math.sin(f / 240), inn = interpolate(f, [seg.from, seg.from + 9], [0, 1], clamp);
  const wipe = si > 0 ? interpolate(f, [seg.from, seg.from + 10], [0, 1], clamp) : 1;
  return (
    <AbsoluteFill style={{background: INK, overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${z}) translateX(${Math.sin(f / 300) * 18}px)`, filter: full ? 'none' : 'blur(7px) saturate(1.15)'}}>
        <Img src={staticFile(img)} style={{width: 1920, height: 1080, objectFit: 'cover'}} />
      </AbsoluteFill>
      {full ? null : <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(255,246,225,.30), rgba(255,255,255,.10) 55%, rgba(58,36,24,.22))'}} />}
      <AbsoluteFill style={{opacity: inn}}>{View ? <View f={f} at={at} d={p.data[seg.view] || {}} D={p.data} /> : null}</AbsoluteFill>
      {wipe < 1 ? <div style={{position: 'absolute', top: 0, left: `${wipe * 130 - 30}%`, width: '30%', height: '100%', background: `linear-gradient(90deg, transparent, ${GOLD}, #fff, transparent)`, transform: 'skewX(-18deg)', opacity: 0.85}} /> : null}
      <TopBar p={p} f={f} />
      <Talk p={p} f={f} />
      <Audio src={staticFile('voice.wav')} />
      {p.bgm ? <Audio src={staticFile(p.bgm)} volume={0.09} loop /> : null}
    </AbsoluteFill>
  );
};

// 縦のショート「図が主役の形」（2027-01-01）。これまでの縦の動くショート（MotionShort）の骨組み＝色の帯・アニメ調の背景・アスメシくんと聞き役 はそのままに、
// 再生数の多い競馬データ系ショートの動き（docs/keiba_video_reference/リサーチ_ショートの傾向_20270101.md の「動きと配置」）を足した形。
//  ・図は縦の画面に合わせて大きく組む（横長の図を縮めて入れない）。声の句ごとに、部品が1つずつ出る
//  ・数字は数え上がる／赤い丸で囲む／スタンプ／「？」の札をめくる／取り消し線と言い換え／式が1語ずつ出る
//  ・せりふは全文の吹き出しをやめ、短い句を1つずつ出す
// 時刻表は .claude/skills/keiba-short-motion-ss/scripts/short_motion.py が作る。
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Audio, Img, continueRender, delayRender, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';

type Phr = {t: string; from: number; to: number};
type SLine = {speaker: string; from: number; to: number; phr: Phr[]; pose: Record<string, string>};
type SSeg = {view: string; from: number; to: number; steps: [number, number][]};
export type ShortFocusProps = {fps: number; frames: number; w: number; h: number; lines: SLine[]; segs: SSeg[]; amp: number[]; data: Record<string, any>; bgm: string;
  short: {t1: string; t2s: {from: number; t: string}[]; t2Size?: number; note?: string; bandColor?: string; bandColor2?: string; bg?: string; tint?: string;
    endFrom: number; end: {l1: string; l2: string; btn: string; sub: string}}};

const INK = '#3A2418', CREAM = '#FFFDF4', RED = '#E8452C', GOLD = '#F6B21B', BLUE = '#2F8FDD', PINK = '#F58CB0', GREEN = '#2FA866', GREY = '#9A8F86', YEL = '#FFE94A';
const COL: Record<string, string> = {ink: INK, red: RED, gold: '#D98A00', blue: BLUE, green: GREEN, white: '#fff', yellow: YEL, grey: GREY};
const F1 = 'MPR', F2 = 'DELA', FPS = 30;
const clamp = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
const pop = (f: number, at: number, damping = 11) => (f < at ? 0 : spring({frame: f - at, fps: FPS, config: {damping, stiffness: 170, mass: 0.7}}));
const outline = (px: number, color = INK): React.CSSProperties => ({WebkitTextStroke: `${px}px ${color}`, paintOrder: 'stroke fill'} as React.CSSProperties);
const card = (x: React.CSSProperties = {}): React.CSSProperties => ({background: CREAM, border: `7px solid ${INK}`, borderRadius: 34, boxShadow: '8px 10px 0 rgba(58,36,24,.85)', boxSizing: 'border-box', ...x});
const rich = (t: string, y = '#C96A00') => t.split(/(<y>.*?<\/y>|<r>.*?<\/r>)/).filter(Boolean).map((s, i) => {
  const m = s.match(/^<(y|r)>(.*)<\/\1>$/);
  return m ? <span key={i} style={{color: m[1] === 'y' ? y : RED}}>{m[2]}</span> : <span key={i}>{s}</span>;
});
const num = (v: number, dp = 0) => v.toLocaleString('en-US', {minimumFractionDigits: dp, maximumFractionDigits: dp});
const count = (f: number, at: number, a: number, b: number, d = 18) => a + (b - a) * (1 - Math.pow(1 - interpolate(f, [at, at + d], [0, 1], clamp), 3));
const shake = (f: number, at: number, n = 10) => (f >= at && f < at + n ? Math.sin((f - at) * 2.4) * 9 * (1 - (f - at) / n) : 0);

// 手描きふうの赤い丸（stroke が回りこんで閉じる）
const Circle: React.FC<{f: number; at: number; w: number; h: number}> = ({f, at, w, h}) => {
  const L = Math.PI * (3 * (w / 2 + h / 2) - Math.sqrt((3 * w / 2 + h / 2) * (w / 2 + 3 * h / 2))), k = interpolate(f, [at, at + 12], [0, 1], clamp);
  return f < at ? null : <svg style={{position: 'absolute', left: '50%', top: '50%', width: w + 40, height: h + 40, marginLeft: -(w + 40) / 2, marginTop: -(h + 40) / 2, overflow: 'visible', pointerEvents: 'none'}}>
    <ellipse cx={(w + 40) / 2} cy={(h + 40) / 2} rx={w / 2} ry={h / 2} fill="none" stroke={RED} strokeWidth={11} strokeLinecap="round" strokeDasharray={`${L * 1.04} ${L * 2}`} strokeDashoffset={L * 1.04 * (1 - k)} transform={`rotate(-8 ${(w + 40) / 2} ${(h + 40) / 2})`} />
  </svg>;
};
// 放射の線（出た瞬間に広がる）
const Rays: React.FC<{f: number; at: number; r: number; color?: string}> = ({f, at, r, color = RED}) => {
  const k = interpolate(f, [at, at + 9], [0, 1], clamp), o = interpolate(f, [at + 6, at + 16], [1, 0], clamp);
  return f < at || o <= 0 ? null : <svg style={{position: 'absolute', left: '50%', top: '50%', width: r * 2, height: r * 2, marginLeft: -r, marginTop: -r, opacity: o, overflow: 'visible', pointerEvents: 'none'}} viewBox="-100 -100 200 200">
    {Array.from({length: 12}, (_, i) => { const a = (i / 12) * Math.PI * 2, r1 = 62 + 20 * k, r2 = r1 + 18; return <line key={i} x1={Math.cos(a) * r1} y1={Math.sin(a) * r1 * 0.5} x2={Math.cos(a) * r2} y2={Math.sin(a) * r2 * 0.5} stroke={color} strokeWidth={5} strokeLinecap="round" />; })}
  </svg>;
};

type IP = {it: any; f: number; at: (k: number) => number};
const Item: React.FC<IP> = ({it, f, at}) => {
  const a = at(it.s ?? 0), p = pop(f, a), vis: React.CSSProperties = {opacity: Math.min(1, p * 3), transform: `scale(${0.6 + 0.4 * p})`};
  if (it.k === 'label') return <div style={{...vis, display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: it.size || 64, color: INK, background: CREAM, border: `6px solid ${INK}`, borderRadius: 60, padding: '4px 44px', whiteSpace: 'nowrap', boxShadow: '6px 7px 0 rgba(58,36,24,.85)'}}>{rich(it.t)}</div>;
  if (it.k === 'burst') return <div style={{position: 'relative', ...vis, transform: `scale(${0.4 + 0.6 * p}) rotate(${it.rot || -3}deg)`}}>
    <Rays f={f} at={a} r={520} color={COL[it.color || 'yellow']} />
    <div style={{fontFamily: F2, fontSize: it.size || 150, lineHeight: 1.12, color: COL[it.color || 'yellow'], ...outline(26), filter: `drop-shadow(8px 10px 0 ${INK})`, whiteSpace: 'nowrap'}}>{it.t}</div>
  </div>;
  if (it.k === 'num') { const v = count(f, a + 3, it.from ?? 0, it.to), c = it.c !== undefined ? at(it.c) : 1e9;
    return <div style={{position: 'relative', ...vis, ...card({padding: '8px 50px 12px', minWidth: 760, textAlign: 'center'})}}>
      <div style={{fontFamily: F1, fontWeight: 900, fontSize: 46, lineHeight: 1.2, color: INK}}>{it.cap}</div>
      <div style={{fontFamily: F2, fontSize: it.size || 190, lineHeight: 1.05, color: COL[it.color || 'red'], whiteSpace: 'nowrap', transform: `translateX(${shake(f, a + 21)}px)`}}>{num(v, it.dp || 0)}<span style={{fontSize: (it.size || 190) * 0.48}}>{it.unit}</span></div>
      <Circle f={f} at={c} w={820} h={260} />
    </div>; }
  if (it.k === 'bars') { const W = 700, cp = !!it.compact, bh = cp ? 34 : 62;   // compact＝行を低く（5行まで）・mark＝基準の線（1万円など）
    return <div style={{...card({padding: '18px 40px 26px', width: 980}), ...vis}}>
      {it.rows.map((r: any, i: number) => { const ra = at(r.s), k = interpolate(f, [ra, ra + 20], [0, 1], clamp), e = 1 - Math.pow(1 - k, 3), v = r.v * e;
        return <div key={i} style={{opacity: f >= ra ? 1 : 0.38, marginTop: i ? (cp ? 8 : 14) : 0, textAlign: 'left'}}>
          <div style={{display: 'flex', alignItems: 'baseline', justifyContent: 'space-between'}}>
            <span style={{fontFamily: F1, fontWeight: 900, fontSize: cp ? 42 : 50, lineHeight: 1.1, color: INK, whiteSpace: 'nowrap'}}>{r.cap}</span>
            <span style={{position: 'relative', fontFamily: F2, fontSize: cp ? (r.big ? 80 : 58) : (r.big ? 112 : 78), lineHeight: 1.1, color: COL[r.color || 'ink'], transform: `translateX(${shake(f, ra + 20)}px)`, display: 'inline-block'}}>{f >= ra ? num(v, it.dp || 0) : '？'}<span style={{fontSize: cp ? 32 : 46}}>{f >= ra ? (it.unit || '円') : ''}</span>{r.c !== undefined ? <Circle f={f} at={at(r.c)} w={cp ? 400 : r.big ? 560 : 420} h={cp ? 110 : 150} /> : null}</span>
          </div>
          <div style={{position: 'relative', height: bh, width: W + 180, background: 'rgba(58,36,24,.10)', borderRadius: 14, marginTop: cp ? 0 : 4}}>
            <div style={{position: 'absolute', left: 0, top: 0, height: bh, width: (W + 180) * (r.v / it.max) * e, background: COL[r.color || 'ink'], borderRadius: 14, border: `5px solid ${INK}`, boxSizing: 'border-box'}} />
            {it.mark ? <div style={{position: 'absolute', left: (W + 180) * (it.mark / it.max) - 3, top: -6, height: bh + 12, borderLeft: `6px dashed ${INK}`}} /> : null}
          </div>
        </div>; })}
    </div>; }
  if (it.k === 'stamp') { const k = interpolate(f, [a, a + 5], [2.6, 1], clamp);
    return <div style={{opacity: f >= a ? 1 : 0, transform: `scale(${k}) rotate(${it.rot ?? -6}deg) translateX(${shake(f, a + 5, 8)}px)`, display: 'inline-block', fontFamily: F2, fontSize: it.size || 120, lineHeight: 1.15, color: COL[it.color || 'red'], background: '#fff', border: `12px solid ${COL[it.color || 'red']}`, borderRadius: 26, padding: '2px 44px', whiteSpace: 'nowrap', boxShadow: '8px 10px 0 rgba(58,36,24,.6)'}}>{it.t}</div>; }
  if (it.k === 'react') return <div style={{...vis, alignSelf: it.side === 'right' ? 'flex-end' : 'flex-start', margin: it.side === 'right' ? '0 90px 0 0' : '0 0 0 70px', transform: `scale(${0.3 + 0.7 * p}) rotate(${it.side === 'right' ? 4 : -5}deg)`, fontFamily: F2, fontSize: it.size || 110, color: '#fff', background: it.side === 'right' ? PINK : BLUE, border: `9px solid ${INK}`, borderRadius: 50, padding: '4px 50px', whiteSpace: 'nowrap', boxShadow: '8px 10px 0 rgba(58,36,24,.85)', ...outline(14)}}>{it.t}</div>;
  if (it.k === 'q') { const b = at(it.s2), k = interpolate(f, [b, b + 12], [0, 180], clamp), back = k > 90;
    return <div style={{...vis, perspective: 1600}}>
      <div style={{fontFamily: F1, fontWeight: 900, fontSize: 60, color: '#fff', ...outline(14), marginBottom: 10}}>{it.cap}</div>
      <div style={{position: 'relative', width: 820, height: 330, transform: `rotateY(${back ? k - 180 : k}deg)`}}>
        <Rays f={f} at={b + 8} r={560} color={YEL} />
        <div style={{...card({width: 820, height: 330, background: back ? CREAM : '#1F6B45', display: 'flex', alignItems: 'center', justifyContent: 'center'})}}>
          <span style={{fontFamily: F2, fontSize: back ? (it.size || 200) : 230, color: back ? RED : '#fff', whiteSpace: 'nowrap', transform: back ? `scale(${0.9 + 0.1 * pop(f, b + 7)})` : `rotate(${6 * Math.sin(f / 5)}deg)`, display: 'inline-block'}}>{back ? it.ans : '？'}</span>
        </div>
      </div>
    </div>; }
  if (it.k === 'swap') { const b = at(it.s2), k = interpolate(f, [a + 8, a + 18], [0, 1], clamp), p2 = pop(f, b);
    return <div style={{width: 960}}>
      <div style={{...vis, position: 'relative', display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 78, color: k > 0.5 ? GREY : INK, ...card({padding: '6px 50px', background: k > 0.5 ? '#EEE8E0' : CREAM})}}>{it.no}
        <div style={{position: 'absolute', left: 24, top: '50%', height: 12, marginTop: -6, width: `calc(${k * 100}% - 48px)`, background: RED, borderRadius: 6}} />
        <span style={{position: 'absolute', right: -50, top: -46, fontFamily: F2, fontSize: 110, color: RED, opacity: k, transform: `scale(${0.5 + 0.5 * k})`}}>×</span>
      </div>
      <div style={{marginTop: 34, opacity: Math.min(1, p2 * 3), transform: `scale(${0.5 + 0.5 * p2})`}}>
        <div style={{position: 'relative', display: 'inline-block', fontFamily: F2, fontSize: it.size || 104, color: INK, ...card({padding: '10px 50px 14px', background: '#FFF3B0'})}}>{rich(it.yes, RED)}
          <span style={{position: 'absolute', right: -54, top: -58, fontFamily: F2, fontSize: 120, color: GREEN, ...outline(10, '#fff')}}>◎</span>
        </div>
      </div>
    </div>; }
  if (it.k === 'formula') return <div style={{display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 16, flexWrap: 'wrap', width: 1000}}>
    {it.toks.map((t: any, i: number) => { const q = pop(f, at(t.s)); return t.op
      ? <span key={i} style={{fontFamily: F2, fontSize: 110, lineHeight: 1.1, color: '#fff', ...outline(16), opacity: Math.min(1, q * 3), transform: `scale(${q}) rotate(${(1 - q) * 90}deg)`}}>{t.t}</span>
      : <span key={i} style={{fontFamily: F2, fontSize: t.size || 92, lineHeight: 1.2, color: COL[t.color || 'ink'], ...card({padding: '4px 34px 8px', background: t.bg || CREAM}), opacity: Math.min(1, q * 3), transform: `scale(${0.5 + 0.5 * q})`, whiteSpace: 'nowrap', flexBasis: t.wide ? '100%' : 'auto', textAlign: 'center'}}>{t.t}</span>; })}
  </div>;
  if (it.k === 'duo') return <div style={{display: 'flex', gap: 30, justifyContent: 'center'}}>
    {it.cards.map((c: any, i: number) => { const ca = at(c.s), q = pop(f, ca), up = c.dir === 'up';
      return <div key={i} style={{...card({width: 470, padding: '12px 0 18px', textAlign: 'center', background: up ? '#E9F8EE' : '#FDECEA', borderColor: INK}), opacity: Math.min(1, q * 3), transform: `scale(${0.5 + 0.5 * q}) translateY(${(1 - q) * 60}px)`}}>
        <div style={{fontFamily: F2, fontSize: c.cap.length > 5 ? 70 : 84, lineHeight: 1.2, color: INK, whiteSpace: 'nowrap'}}>{c.cap}</div>
        <div style={{fontFamily: F2, fontSize: 96, lineHeight: 1.0, color: up ? GREEN : RED, transform: `translateY(${(up ? -1 : 1) * 10 * Math.sin((f - ca) / 5)}px)`}}>{up ? '▲' : '▼'}</div>
        <div style={{fontFamily: F2, fontSize: 104, lineHeight: 1.15, color: up ? GREEN : RED}}>{c.val}</div>
      </div>; })}
  </div>;
  return null;
};

export const ShortFocus: React.FC<ShortFocusProps> = (p) => {
  const f = useCurrentFrame();
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    const fs = [new FontFace(F1, `url(${staticFile('fonts/MPLUSRounded1c-Black.ttf')})`, {weight: '900'}), new FontFace(F2, `url(${staticFile('fonts/DelaGothicOne-Regular.ttf')})`)];
    Promise.all(fs.map((x) => x.load())).then((l) => { l.forEach((x) => (document as any).fonts.add(x)); continueRender(h); }).catch((e) => { console.error(e); continueRender(h); });
  }, [h]);
  const SH = p.short, bc = SH.bandColor || '#2F7FD6', bc2 = SH.bandColor2 || '#174E96';
  let si = 0; for (let i = 0; i < p.segs.length; i++) if (f >= p.segs[i].from) si = i;
  const seg = p.segs[si], at = (k: number) => { for (const [s, fr] of seg.steps) if (s >= k) return fr; return 1e9; };
  const items: any[] = (p.data[seg.view] || {}).items || [], segIn = interpolate(f, [seg.from, seg.from + 5], [0, 1], clamp);
  let li = -1; for (let i = 0; i < p.lines.length; i++) if (f >= p.lines[i].from - 2) li = i;
  const ln = li >= 0 ? p.lines[li] : null, talking = ln && f <= ln.to + 2 ? ln.speaker : '', amp = p.amp[Math.min(p.amp.length - 1, f)] || 0;
  const pose = ln ? ln.pose : {asumeshi: 'point', fan: 'smile'};
  let ph: Phr | null = null; if (ln) for (const x of ln.phr) if (f >= x.from - 1) ph = x;
  if (ph && f > ph.to + 8) ph = null;
  const fanLine = ln?.speaker === 'fan', pp = ph ? pop(f, ph.from - 1, 13) : 0;
  let t2 = SH.t2s[0], ti = 0; SH.t2s.forEach((x, i) => { if (f >= x.from) { t2 = x; ti = i; } });
  const t2w = Array.from(t2.t).reduce((a, c) => a + (c.charCodeAt(0) < 0x2E80 ? 0.72 : 1.04), 0);   // 大きい行は幅に収まる大きさに
  const tp = pop(f, ti ? t2.from : 2, 10), isEnd = f >= SH.endFrom, e0 = SH.endFrom;
  const ch = (who: 'asumeshi' | 'fan') => { const on = talking === who, r = who === 'asumeshi';
    return <div style={{position: 'absolute', top: 1385, [r ? 'right' : 'left']: r ? 150 : 50, height: 300, transformOrigin: 'bottom center', transform: `translateY(${on ? -amp * 18 : 0}px) scale(${on ? 1.08 : 0.88})`, filter: on ? 'none' : 'brightness(.8) saturate(.8)'}}>
      <Img src={staticFile(`${r ? 'asu' : 'fan'}_${pose[who] || (r ? 'point' : 'smile')}.png`)} style={{height: '100%'}} />
    </div>; };
  return (
    <AbsoluteFill style={{background: INK, overflow: 'hidden'}}>
      <AbsoluteFill style={{transform: `scale(${1.1 + 0.05 * Math.sin(f / 200)}) translateY(${8 * Math.sin(f / 90)}px)`, filter: 'blur(7px) saturate(1.15)'}}>
        <Img src={staticFile(SH.bg || 'BG1.jpg')} style={{width: 1080, height: 1920, objectFit: 'cover'}} />
      </AbsoluteFill>
      <AbsoluteFill style={{background: SH.tint || 'linear-gradient(180deg, rgba(20,30,70,.55), rgba(20,40,90,.30) 40%, rgba(10,16,40,.62))'}} />
      {/* 上の帯：小さい行＋大きい行（大きい行は話の進みに合わせて替わる） */}
      <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 392, background: `linear-gradient(180deg, ${bc2}, ${bc} 55%)`, borderBottom: `10px solid ${INK}`, boxShadow: `0 10px 0 ${GOLD}`, boxSizing: 'border-box'}}>
        <div style={{position: 'absolute', left: 0, top: 92, width: 1080, textAlign: 'center'}}>
          <div style={{display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 50, color: INK, background: CREAM, border: `5px solid ${INK}`, borderRadius: 40, padding: '0 36px', whiteSpace: 'nowrap', transform: `scale(${0.7 + 0.3 * pop(f, 2, 12)})`}}>{SH.t1}</div>
          <div style={{marginTop: 4, fontFamily: F2, fontSize: Math.min(SH.t2Size || 128, Math.floor(980 / t2w)), lineHeight: 1.12, color: YEL, ...outline(24), filter: `drop-shadow(6px 8px 0 ${INK})`, whiteSpace: 'nowrap', transform: `scale(${0.6 + 0.4 * tp}) rotate(${(1 - tp) * -4}deg)`, opacity: Math.min(1, tp * 3)}}>{t2.t}</div>
        </div>
      </div>
      {/* 図：声の句に合わせて1つずつ出る */}
      <div style={{position: 'absolute', left: 0, top: 420, width: 1080, height: 800, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: (p.data[seg.view] || {}).gap ?? 34, opacity: isEnd ? 0 : segIn, transform: `translateY(${(1 - segIn) * 30}px)`, textAlign: 'center'}}>
        {items.map((it, i) => <Item key={`${si}-${i}`} it={it} f={f} at={at} />)}
      </div>
      {/* せりふ：短い句を1つずつ */}
      {ph && !isEnd ? <div style={{position: 'absolute', left: 0, top: 1236, width: 1080, textAlign: 'center'}}>
        <div style={{display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: ph.t.replace(/<\/?[yr]>/g, '').length > 13 ? 56 : 66, lineHeight: 1.25, color: INK, background: fanLine ? '#EAF6FF' : '#fff', border: `7px solid ${fanLine ? BLUE : INK}`, borderRadius: 70, padding: '8px 46px 10px', whiteSpace: 'nowrap', boxShadow: '6px 8px 0 rgba(58,36,24,.85)', transform: `scale(${0.8 + 0.2 * pp})`, opacity: Math.min(1, pp * 3)}}>{rich(ph.t)}</div>
      </div> : null}
      {SH.note && !isEnd ? <div style={{position: 'absolute', left: 250, top: 1440, width: 580, textAlign: 'center', fontFamily: F1, fontWeight: 900, fontSize: 28, lineHeight: 1.35, color: '#fff', opacity: 0.92, whiteSpace: 'pre-line', textShadow: '0 2px 6px rgba(0,0,0,.8)'}}>{SH.note}</div> : null}
      {!isEnd ? ch('fan') : null}
      {!isEnd ? ch('asumeshi') : null}
      {/* 終わり：「答えは本編で」 */}
      {isEnd ? <AbsoluteFill style={{opacity: interpolate(f, [e0, e0 + 6], [0, 1], clamp)}}>
        <div style={{position: 'absolute', left: 60, top: 470, width: 960, ...card({padding: '34px 0 44px', textAlign: 'center', borderRadius: 50}), transform: `scale(${pop(f, e0 + 2, 10)})`}}>
          <div style={{fontFamily: F2, fontSize: 76, lineHeight: 1.25, color: INK, whiteSpace: 'nowrap'}}>{SH.end.l1}</div>
          <div style={{fontFamily: F2, fontSize: 104, lineHeight: 1.25, color: INK}}>{rich(SH.end.l2, RED)}</div>
          <div style={{marginTop: 26, display: 'inline-block', fontFamily: F2, fontSize: 112, color: '#fff', background: RED, border: `8px solid ${INK}`, borderRadius: 30, padding: '4px 60px 10px', boxShadow: '7px 9px 0 rgba(58,36,24,.85)', transform: `scale(${pop(f, e0 + 14, 8) * (1 + 0.03 * Math.sin(f / 4))})`}}>{SH.end.btn}</div>
        </div>
        <Img src={staticFile('asu_happy.png')} style={{position: 'absolute', left: 365, top: 1040, height: 350, transform: `translateY(${-12 * Math.abs(Math.sin(f / 7))}px)`}} />
        <div style={{position: 'absolute', left: 0, top: 1420, width: 1080, textAlign: 'center', transform: `scale(${pop(f, e0 + 24, 11)})`}}>
          <span style={{display: 'inline-block', fontFamily: F1, fontWeight: 900, fontSize: 46, color: INK, background: YEL, border: `6px solid ${INK}`, borderRadius: 60, padding: '4px 40px', whiteSpace: 'nowrap'}}>{SH.end.sub}</span>
        </div>
      </AbsoluteFill> : null}
      <Audio src={staticFile('voice.wav')} />
      {p.bgm ? <Audio src={staticFile(p.bgm)} volume={0.09} loop /> : null}
    </AbsoluteFill>
  );
};

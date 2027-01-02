// 章ごとの画面で共通に使う道具（時刻表・字幕・カメラ・定食屋の引きの絵・組み立て）
import React from 'react';
import {AbsoluteFill, Audio, Composition, interpolate, spring, staticFile, useCurrentFrame} from 'remotion';
import {C, Counter, FONT, NetWorth, PaperDefs, PaperOverlay, Teishoku} from './parts';
import {CounterItems, Shokudo} from './shokudo';

export const FPS = 30;
const cl = {extrapolateLeft: 'clamp' as const, extrapolateRight: 'clamp' as const};
// 声が短くて区間が0以下になっても止まらないよう、終わりを始まり+1 以上にする
export const ip = (f: number, a: number, b: number, x: number, y: number, ease?: (n: number) => number) => interpolate(f, [a, Math.max(b, a + 1)], [x, y], {...cl, easing: ease});
export const sp = (f: number, at: number, d = 11, st = 140) => spring({frame: f - at, fps: FPS, config: {damping: d, stiffness: st}});
export const T = (p: React.SVGProps<SVGTextElement> & {children: React.ReactNode}) => <text fontFamily={FONT} fontWeight={900} textAnchor="middle" {...p} />;
export const Cam: React.FC<{z: number; cx?: number; cy?: number; children: React.ReactNode}> = ({z, cx = 960, cy = 540, children}) => <g transform={`translate(960,540) scale(${z}) translate(${-cx},${-cy})`}>{children}</g>;

export type Line = {id: number; text: string; start: number; end: number};
export const useTL = (tl: any) => {
  const TL = tl.lines as Line[];
  return {TL, S: (id: number) => TL[id - 1].start, E: (id: number) => TL[id - 1].end, frames: tl.frames as number};
};

export const Subtitle: React.FC<{f: number; TL: Line[]}> = ({f, TL}) => {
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
        <text key={i} x={960} y={1040 - (rows.length - 1 - i) * 70} fontFamily={FONT} fontWeight={900} fontSize={r.length > 30 ? 46 : 54} fill={C.white} stroke={C.line} strokeWidth={14} paintOrder="stroke" strokeLinejoin="round" textAnchor="middle">{r}</text>
      ))}
    </g>
  );
};

// 定食屋の引きの絵
export const Shop: React.FC<{f: number; you?: React.ReactNode; okami?: React.ReactNode; extra?: React.ReactNode; back?: React.ReactNode; tray?: boolean; z?: number; cx?: number; cy?: number}> = ({f, you, okami, extra, back, tray = false, z = 1, cx, cy}) => (
  <Cam z={z} cx={cx} cy={cy}>
    <Shokudo tv={Math.floor(f / 8)} t={f} />
    {back}
    <g transform={`translate(0,${Math.sin(f / 11 + 1) * 3})`}>{okami}</g>
    <g transform={`translate(0,${Math.sin(f / 9) * 4})`}>{you}</g>
    <Counter y={905} />
    {tray && <Teishoku x={880} y={905} />}
    <CounterItems y={905} t={f} />
    {extra}
  </Cam>
);

// 札・はんこ・見出しなど、よく使う小さな部品
export const Tag: React.FC<{x: number; y: number; text: string; s?: number; bg?: string; fg?: string; rot?: number; size?: number; w?: number}> = ({x, y, text, s = 1, bg = C.cream, fg = C.line, rot = 0, size = 60, w}) => {
  const ww = w ?? text.length * size * 1.02 + 70;
  return (
    <g transform={`translate(${x},${y}) rotate(${rot}) scale(${s})`}>
      <rect x={-ww / 2} y={-size} width={ww} height={size * 2} rx={14} fill={bg} stroke={C.line} strokeWidth={7} />
      <T x={0} y={size * 0.36} fontSize={size} fill={fg}>{text}</T>
    </g>
  );
};
export const Big: React.FC<{x: number; y: number; text: string; s?: number; size?: number; fill?: string; rot?: number}> = ({x, y, text, s = 1, size = 170, fill = C.karashi, rot = 0}) => (
  <g transform={`translate(${x},${y}) rotate(${rot}) scale(${s})`}><T x={0} y={size * 0.35} fontSize={size} fill={fill} stroke={C.line} strokeWidth={size * 0.14} paintOrder="stroke" strokeLinejoin="round">{text}</T></g>
);
export const Stamp: React.FC<{x: number; y: number; text: string; f: number; at: number; size?: number; rot?: number}> = ({x, y, text, f, at, size = 120, rot = -10}) => f < at ? null : (
  <g transform={`translate(${x},${y}) rotate(${rot}) scale(${ip(f, at, at + 8, 2.4, 1)})`} opacity={ip(f, at, at + 4, 0, 1)}>
    <rect x={-(text.length * size * 0.56 + 40)} y={-size * 0.85} width={text.length * size * 1.12 + 80} height={size * 1.7} rx={18} fill="none" stroke="#c2281c" strokeWidth={size * 0.15} />
    <T x={0} y={size * 0.36} fontSize={size} fill="#c2281c">{text}</T>
  </g>
);
export const Rays: React.FC<{f: number; bg: string; ray: string; cy?: number}> = ({f, bg, ray, cy = 540}) => (
  <g>
    <rect width="1920" height="1080" fill={bg} />
    {Array.from({length: 18}).map((_, i) => <path key={i} d={`M960,${cy} L2700,${cy - 110} L2700,${cy + 110} Z`} fill={ray} opacity={0.25} transform={`rotate(${i * 20 + f * 0.4} 960 ${cy})`} />)}
  </g>
);
export const Wood: React.FC = () => <g><rect width="1920" height="1080" fill="url(#woodgrain)" /><rect width="1920" height="1080" fill={C.woodD} opacity={0.22} /></g>;

export type Cut = [number, React.FC<{f: number}>, {nw?: boolean}?];
export type NW = {value: string; sub?: string; at: number} | null;
export const makeMain = (tl: any, voice: string, cuts: Cut[], nwFn: (f: number) => NW): React.FC => () => {
  const f = useCurrentFrame();
  const {TL} = useTL(tl);
  let idx = 0;
  cuts.forEach(([a], i) => { if (f >= a) idx = i; });
  const CutC = cuts[idx][1];
  const since = f - cuts[idx][0];
  const nw = nwFn(f);
  const show = nw && cuts[idx][2]?.nw !== false;
  return (
    <AbsoluteFill style={{backgroundColor: C.paper}}>
      <Audio src={staticFile(voice)} />
      <svg viewBox="0 0 1920 1080" width={1920} height={1080}>
        <PaperDefs />
        <CutC f={f} />
        {show && <NetWorth value={nw!.value} sub={nw!.sub} pop={sp(f, nw!.at, 8, 200)} />}
        <Subtitle f={f} TL={TL} />
        <PaperOverlay />
        {since < 5 && idx > 0 && <rect width="1920" height="1080" fill={C.cream} opacity={1 - since / 5} />}
      </svg>
    </AbsoluteFill>
  );
};
export const reg = (id: string, Main: React.FC, frames: number) => () => <Composition id={id} component={Main} width={1920} height={1080} fps={FPS} durationInFrames={frames} />;

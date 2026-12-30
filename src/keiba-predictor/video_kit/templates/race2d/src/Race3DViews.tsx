// いろいろな視点の3Dシミュレーション（2026-12-17・朝日杯FSの見本）。1カット＝1本の動画として書き出し、あとで ffmpeg でつなぐ（メモリの少ないPC用）
// 位置は build_frames.py を等倍（--fast 1 --slow 1 --final 1）で作った sim_A.json・sim_B.json。どの速さでも間を補って動かす
import React, {useCallback, useLayoutEffect, useMemo, useState} from 'react';
import * as THREE from 'three';
import {AbsoluteFill, cancelRender, Composition, continueRender, delayRender, Img, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {HDRLoader} from 'three/examples/jsm/loaders/HDRLoader.js';
import * as BGU from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {cumDistTable, gallopTime, WAKU, Frame, HorseMeta, V3} from './race3d/logic';
import {buildField, disposeField, disposeKit, HorseRig, loadHorseKit, poseRig} from './race3d/horses';
import {Assets, Track, ViewScene} from './race3d/ViewScene';
import {Post} from './race3d/Post';

const FPS = 30, INTRO = 1.0;                      // build_frames.py は最初の1秒がゲートの中
type Sim = {horses: (HorseMeta & {coat?: string})[]; frame: Frame[]; track: Track};
type Sc = 'A' | 'B';
type Cam = {pos: V3; target: V3; fov: number};
type Cap = {at: number; text: string};             // at＝カットの中の秒
type Shot = {
  sc: Sc; sec: number; t: [number, number][];      // t＝[カットの秒, レースの秒] の折れ線
  w?: number; label: string; sub?: string; hero?: number; tags: number[]; trail?: number[]; trailFrom?: number; caps: Cap[]; title?: boolean; map?: boolean;
  cam: (c: Ctx) => Cam;
};
type Ctx = {sim: Sim; t: number; k: number; s: number; at: (u: number, t?: number) => P; lead: () => P; half: boolean};
type P = {x: number; y: number; yaw: number; fx: number; fy: number; ox: number; oy: number};   // 2D（上から）の位置・進む向き f・外ラチ側 o

const NAME = {BB: 9, RE: 16, SA: 3, TO: 7, BJ: 10, RZ: 15, RA: 14};
const COL: Record<number, string> = {9: '#ff6a3d', 16: '#4fc3f7', 3: '#ffd54f', 7: '#b388ff', 10: '#8bd17c', 15: '#f48fb1', 14: '#ffffff'};
const ease = (x: number) => { const t = Math.max(0, Math.min(1, x)); return t * t * (3 - 2 * t); };
const mix = (a: number, b: number, w: number) => a + (b - a) * w;
const v3 = (x: number, y: number, h: number): V3 => [x, h, -y];

// 騎手の目線：鞍の上・目の高さ。進む先を見る。走りの上下動を少し足す
// glance＝内側（抜く相手のいる方）へ目を向ける量（m）
const jockey = (u: number, look = 16, fov = 62, glance = 0) => (c: Ctx): Cam => {
  const p = c.at(u), q = c.at(u, c.t + .5), bob = c.t > .3 ? Math.sin(c.t * 2 * Math.PI * 2.35) * .045 : 0;
  return {pos: v3(p.x - p.fx * .5, p.y - p.fy * .5, 2.32 + bob), target: v3(p.x + q.fx * look - p.ox * glance, p.y + q.fy * look - p.oy * glance, 1.25 + bob * .4), fov};
};

export const SHOTS: Record<string, Shot> = {
  // 1 空からゲートへ
  sky: {sc: 'A', sec: 6, t: [[0, -1], [6, -1]], label: '', tags: [], title: true, caps: [],
    cam: (c) => { const p = c.at(9), w = ease(c.s / 6); return {pos: v3(p.x + p.fx * mix(250, 34, w) + p.ox * mix(150, 9, w), p.y + p.fy * mix(250, 34, w) + p.oy * mix(150, 9, w), mix(120, 5, w)), target: v3(p.x + p.fx * mix(60, 0, w), p.y + p.fy * mix(60, 0, w), 1.5), fov: 42}; }},
  // 2 ゲートを正面から → 通り過ぎる馬群
  gate: {sc: 'A', sec: 5, t: [[0, -.6], [5, 4.4]], label: 'スタート正面', sub: '芝1600m・18頭', tags: [NAME.BB, NAME.RE], map: true, caps: [{at: .2, text: '2歳馬18頭。最初の争点は「誰が逃げるか」'}],
    cam: (c) => { const p = c.at(9, -1); return {pos: v3(p.x + p.fx * 84 + p.ox * 1, p.y + p.fy * 84 + p.oy * 1, 3.0), target: v3(p.x + p.ox * 1, p.y + p.oy * 1, 1.9), fov: mix(13, 24, ease((c.s - 1.6) / 3.2))}; }},
  // 3 逃げ馬の目線（展開A）
  lead: {sc: 'A', sec: 9, t: [[0, 13], [9, 22]], label: '逃げ馬の目線', sub: 'ブラッドバローズ', hero: NAME.BB, tags: [], map: true,
    caps: [{at: .2, text: 'もし楽に先手を取れたら、前には誰もいない'}, {at: 4.6, text: '自分のペースで、3コーナーへ'}], cam: jockey(NAME.BB, 20, 62)},
  // 4 中団の目線（展開A・3〜4コーナー）
  mid: {sc: 'A', sec: 10, t: [[0, 46], [10, 56]], label: '中団の目線', sub: 'レッチュベルク', hero: NAME.RE, tags: [NAME.BB], map: true,
    caps: [{at: .2, text: '同じレースを、中団から見るとこうなる'}, {at: 4.8, text: '前に9頭。どこから外へ出すか'}], cam: jockey(NAME.RE, 16, 70, 2.5)},
  // 5 内ラチのすぐ内側を並走（展開B・先行争い）
  rail: {sc: 'B', sec: 7, t: [[0, 27], [7, 34]], label: 'ラチ沿い並走カメラ', sub: '先行争いになった場合', tags: [NAME.BB, NAME.RZ, NAME.RA], map: true,
    caps: [{at: .2, text: 'では、競りかける馬がいたら？'}, {at: 3.6, text: '前の3頭が、早くから脚を使ってしまう'}],
    cam: (c) => { const p = c.at(9), w = c.s / 7; return {pos: v3(p.x - p.ox * 7 - p.fx * mix(2.2, .8, w), p.y - p.oy * 7 - p.fy * mix(2.2, .8, w), 2.0), target: v3(p.x - p.fx * mix(2.2, .8, w), p.y - p.fy * mix(2.2, .8, w), 1.6), fov: 44}; }},
  // 6 真上の2画面（残り800→400m）
  topA: {sc: 'A', sec: 9, w: 958, t: [[0, 51], [9, 69]], label: '楽に逃げた場合', tags: [NAME.BB, NAME.RE], trail: [NAME.BB, NAME.RE], trailFrom: 44, caps: [], cam: (c) => top(c)},
  topB: {sc: 'B', sec: 9, w: 958, t: [[0, 49], [9, 67]], label: '先行争いになった場合', tags: [NAME.BB, NAME.RE], trail: [NAME.BB, NAME.RE], trailFrom: 42, caps: [], cam: (c) => top(c)},
  // 7 差し馬の目線（展開B・直線）
  close: {sc: 'B', sec: 12, t: [[0, 67.5], [12, 80.5]], label: '差し馬の目線', sub: 'レッチュベルク・最後の直線', hero: NAME.RE, tags: [NAME.BB, NAME.SA], map: true,
    caps: [{at: .2, text: '直線。前の馬の脚が、鈍りはじめる'}, {at: 5.6, text: '1頭ずつ、かわして先頭へ'}], cam: jockey(NAME.RE, 18, 74, 7)},
  // 8 ゴール前の2画面（半分の速さ）
  goalA: {sc: 'A', sec: 8, w: 958, t: [[0, 90], [6.9, 93.6], [8, 93.6]], label: '楽に逃げた場合', tags: [NAME.BB, NAME.RE, NAME.SA], caps: [], cam: (c) => goal(c)},
  goalB: {sc: 'B', sec: 8, w: 958, t: [[0, 89.4], [6.9, 93.0], [8, 93.0]], label: '先行争いになった場合', tags: [NAME.BB, NAME.RE, NAME.SA], caps: [], cam: (c) => goal(c)},
};
// 真上から：逃げ馬と中団の馬の真ん中を追う。進む向きが画面の上
const top = (c: Ctx): Cam => {
  const a = c.at(NAME.BB), b = c.at(NAME.RE), x = (a.x + b.x) / 2 + a.ox * 3, y = (a.y + b.y) / 2 + a.oy * 3;
  return {pos: v3(x - b.fx * 16, y - b.fy * 16, 62), target: v3(x + b.fx * 2, y + b.fy * 2, 0), fov: 44};
};
// ゴールの線の真横（外から望遠）。先頭に合わせて振る
const goal = (c: Ctx): Cam => {
  const m = c.sim.track.marks.find((q) => q.u === 0)!, l = c.lead(); let gx = m.b[0] - m.a[0], gy = m.b[1] - m.a[1]; const n = Math.hypot(gx, gy); gx /= n; gy /= n;
  const s = Math.min(0, (l.x - m.a[0]) * l.fx + (l.y - m.a[1]) * l.fy), X = m.a[0] + gx * 5, Y = m.a[1] + gy * 5;
  return {pos: v3(m.a[0] + gx * 36, m.a[1] + gy * 36, 7.5), target: v3(X + l.fx * (s * .93 - .6), Y + l.fy * (s * .93 - .6), .9), fov: 32};
};

const tAt = (sh: Shot, s: number) => { const T = sh.t; for (let i = 1; i < T.length; i++) if (s <= T[i][0]) return mix(T[i - 1][1], T[i][1], (s - T[i - 1][0]) / (T[i][0] - T[i - 1][0])); return T[T.length - 1][1]; };
const sampler = (sim: Sim) => {
  const n = sim.frame.length, idx = (t: number) => Math.max(0, Math.min(n - 1.001, (t + INTRO) * FPS));
  const xy = (i: number, t: number) => { const k = idx(t), a = Math.floor(k), w = k - a, p = sim.frame[a].p[i], q = sim.frame[a + 1].p[i]; return [mix(p[0], q[0], w), mix(p[1], q[1], w)]; };
  const side = sim.track.turn === 'right' ? 1 : -1;                                    // 外ラチ側＝右回りは進む向きの左
  const at = (u: number, t: number): P => {
    const i = sim.horses.findIndex((h) => h.umaban === u), [x, y] = xy(i, t); let a = xy(i, t - .25), b = xy(i, t + .25);
    if (Math.hypot(b[0] - a[0], b[1] - a[1]) < .6) { const t0 = Math.max(t, 0); a = xy(i, t > 10 ? t - 1.5 : t0); b = xy(i, t > 10 ? t : t0 + 2.5); }
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, fx = (b[0] - a[0]) / l, fy = (b[1] - a[1]) / l;
    return {x, y, yaw: Math.atan2(fy, fx), fx, fy, ox: -fy * side, oy: fx * side};
  };
  return {at, idx};
};

const COAT: Record<string, [string, string, string, string]> = {鹿毛: ['#6f3d20', '#3d2213', '#8a5230', '#140c08'], 黒鹿毛: ['#3f2718', '#20130c', '#573622', '#0c0806'], 青鹿毛: ['#231811', '#120c08', '#36271c', '#080605'], 栗毛: ['#97501f', '#6b3614', '#b5703a', '#a8642c']};
const CameraRig: React.FC<{c: Cam}> = ({c}) => {
  const {camera} = useThree(); (camera as THREE.PerspectiveCamera).fov = c.fov; camera.position.set(...c.pos); camera.lookAt(...c.target); camera.updateProjectionMatrix(); return null;
};
const Env: React.FC<{env: THREE.Texture}> = ({env}) => {
  const {scene, gl} = useThree();
  useLayoutEffect(() => { const g = new THREE.PMREMGenerator(gl), r = g.fromEquirectangular(env); scene.environment = r.texture; scene.environmentIntensity = .55; return () => { scene.environment = null; r.dispose(); g.dispose(); }; }, [env, gl, scene]);
  return null;
};
// 通った道（帯）
const Trail: React.FC<{pts: P[]; color: string}> = ({pts, color}) => {
  const g = useMemo(() => { const a: number[] = []; for (let i = 1; i < pts.length; i++) { const p = pts[i - 1], q = pts[i], w = .34; const c = [[p, -w], [p, w], [q, -w], [q, w]].map(([r, s]) => { const R = r as P, S = s as number; return [R.x + R.ox * S, .09, -(R.y + R.oy * S)]; }); a.push(...c[0], ...c[1], ...c[2], ...c[1], ...c[3], ...c[2]); } const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(a, 3)); return b; }, [pts]);
  useLayoutEffect(() => () => g.dispose(), [g]);
  return <mesh geometry={g} frustumCulled={false}><meshBasicMaterial color={color} transparent opacity={.8} side={THREE.DoubleSide} depthWrite={false} toneMapped={false} /></mesh>;
};

type Loaded = {sim: Sim; rigs: HorseRig[]; assets: Assets; table: number[][]; release: () => void};
const tex = async (f: string, rep = false) => { const t = await new THREE.TextureLoader().loadAsync(staticFile(f)); t.colorSpace = f.endsWith('_n.jpg') ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 16; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };

export const View: React.FC<{shot: string}> = ({shot}) => {
  const sh = SHOTS[shot], f = useCurrentFrame(), s = f / FPS, t = tAt(sh, s), W = sh.w || 1920, H = 1080;
  const [L, setL] = useState<Loaded | null>(null);
  useLayoutEffect(() => {
    const hold = delayRender('3Dの準備', {timeoutInMilliseconds: 240000}); let done = false, dead = false; const release = () => { if (!done) { done = true; continueRender(hold); } };
    let drop = () => {};
    (async () => {
      const sim = (await (await fetch(staticFile(`sim_${sh.sc}.json`))).json()) as Sim;
      const kit = await loadHorseKit(staticFile('horse.glb'));
      // 角ばった面をなめらかに（同じ位置の点をまとめて法線を作り直す）
      kit.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const g = m.geometry.clone(); for (const a of ['normal', 'uv', 'tangent']) g.deleteAttribute(a); m.geometry = BGU.mergeVertices(g, 1e-4); m.geometry.computeVertexNormals(); });
      const [sky, grass, grassN, env] = await Promise.all([tex('sky.jpg'), tex('grass.jpg', true), tex('grass_n.jpg', true), new HDRLoader().loadAsync(staticFile('env.hdr'))]); env.mapping = THREE.EquirectangularReflectionMapping;
      const rigs = buildField(kit, sim.horses);
      rigs.forEach((r, i) => { const c = COAT[sim.horses[i].coat || '鹿毛'] || COAT.鹿毛; r.model.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; for (const q of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) { const k = ['Main', 'Main_Dark', 'Main_Light', 'Hair'].indexOf(q.name); if (k >= 0) q.color.set(c[k]); q.roughness = k === 3 ? .8 : .42; } }); });
      drop = () => { disposeField(rigs); disposeKit(kit); };
      if (dead) return drop();
      setL({sim, rigs, assets: {sky, env, grass, grassN}, table: cumDistTable(sim.frame), release});
    })().catch((e) => { if (!dead) cancelRender(e); });
    return () => { dead = true; release(); drop(); };
  }, [sh.sc]);
  const S = useMemo(() => (L ? sampler(L.sim) : null), [L]);
  const gate = useMemo(() => (L && S ? L.sim.horses.map((h) => { const p = S.at(h.umaban, -1); return {x: p.x, z: -p.y, yaw: p.yaw}; }) : null), [L, S]);
  const onReady = useCallback(() => L?.release(), [L]);
  if (!L || !S || !gate) return <AbsoluteFill style={{background: '#9fb9cf'}} />;

  const F = L.sim.frame[Math.round(S.idx(t))], k = S.idx(t), k0 = Math.floor(k);
  const ctx: Ctx = {sim: L.sim, t, k, s, at: (u, tt = t) => S.at(u, tt), lead: () => S.at(F.phase === 'ゴール' ? L.sim.horses.find((h) => h.finish === 1)!.umaban : F.rank[0], t), half: !!sh.w};
  const cam = sh.cam(ctx);
  L.rigs.forEach((r, i) => {
    const u = L.sim.horses[i].umaban, p = S.at(u, t), d = mix(L.table[k0][i], L.table[k0 + 1][i], k - k0) + i * 1.37;      // i*1.37＝全頭の脚がそろわないようにずらす
    poseRig(r, p.x, -p.y, p.yaw, gallopTime(d, r.gallop.getClip().duration), t > .05);
    const me = u === sh.hero; r.rider.children.forEach((c, j) => { c.visible = !me || j === 5 || j === 8; });                 // 自分の目線では腕だけ残す
  });
  const pc = new THREE.PerspectiveCamera(cam.fov, W / H, .1, 5000); pc.position.set(...cam.pos); pc.lookAt(...cam.target); pc.updateMatrixWorld(); pc.updateProjectionMatrix();
  const tags = sh.tags.map((u) => { const p = S.at(u, t), v = new THREE.Vector3(p.x, 3.05, -p.y), dist = v.distanceTo(pc.position); v.project(pc); return {u, x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, ok: v.z < 1 && Math.abs(v.x) < .97 && Math.abs(v.y) < .95, dist}; }).filter((q) => q.ok);
  // 名札が重なるときは、後のものを上へずらす
  tags.forEach((q, i) => { for (let n = 0; n < 4; n++) if (tags.slice(0, i).some((o) => Math.abs(o.x - q.x) < 270 && Math.abs(o.y - q.y) < 62)) q.y -= 64; });
  const c0 = sh.hero ? S.at(sh.hero, t) : S.at(F.rank[0], t), span = sh.hero ? 45 : 60;
  const trail = (u: number) => { const o: P[] = []; for (let q = sh.trailFrom!; q < t; q += .2) o.push(S.at(u, q)); o.push(S.at(u, t)); return o; };
  return (
    <AbsoluteFill style={{background: '#9fb9cf'}}>
      <ThreeCanvas width={W} height={H} shadows flat gl={{antialias: false}} camera={{fov: cam.fov, near: .12, far: 5200}}>
        <CameraRig c={cam} /><Env env={L.assets.env} />
        <hemisphereLight args={['#dcebff', '#5a6b3c', .45]} />
        <directionalLight position={[c0.x + 70, 85, -c0.y + 45]} color="#fff1dc" intensity={2.9} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-span} shadow-camera-right={span} shadow-camera-top={span} shadow-camera-bottom={-span} shadow-camera-near={5} shadow-camera-far={300} shadow-bias={-.0003} shadow-normalBias={.03}>
          <object3D attach="target" position={[c0.x, 0, -c0.y]} />
        </directionalLight>
        <ViewScene track={L.sim.track} assets={L.assets} gate={t < 9 ? gate : null} />
        {(sh.trail || []).map((u) => <Trail key={u} pts={trail(u)} color={COL[u]} />)}
        {L.rigs.map((r, i) => <primitive key={i} object={r.root} />)}
        <Post onReady={onReady} />
      </ThreeCanvas>
      <Overlay sh={sh} s={s} F={F} sim={L.sim} tags={tags} W={W} />
    </AbsoluteFill>
  );
};

const FONT = '"BIZ UDPGothic","Yu Gothic","Meiryo",sans-serif';
const SH = '0 2px 10px rgba(0,0,0,.65)';
const Num: React.FC<{u: number; sim: Sim; size: number}> = ({u, sim, size}) => { const h = sim.horses.find((q) => q.umaban === u)!, [b, c] = WAKU[h.waku]; return <span style={{display: 'inline-flex', width: size, height: size, borderRadius: size * .2, background: b, color: c, alignItems: 'center', justifyContent: 'center', fontSize: size * .62, fontWeight: 700, marginRight: size * .28, flex: 'none'}}>{u}</span>; };
const Overlay: React.FC<{sh: Shot; s: number; F: Frame; sim: Sim; tags: {u: number; x: number; y: number; dist: number}[]; W: number}> = ({sh, s, F, sim, tags, W}) => {
  const cap = [...sh.caps].reverse().find((c) => s >= c.at), half = !!sh.w, name = (u: number) => sim.horses.find((h) => h.umaban === u)!.name, over = F.phase === 'ゴール';
  const ring = (sim.track.shapes['芝外'] || sim.track.shapes['芝'])[0], xs = ring.map((q) => q[0]), ys = ring.map((q) => q[1]), x0 = Math.min(...xs), y0 = Math.min(...ys), k = 300 / (Math.max(...xs) - x0), MX = (x: number) => (x - x0) * k + 14, MY = (y: number) => (Math.max(...ys) - y) * k + 14, mh = (Math.max(...ys) - y0) * k + 28;
  const hot = sh.hero ? [sh.hero] : sh.tags;
  return (
    <AbsoluteFill style={{fontFamily: FONT, color: '#fff', fontWeight: 700}}>
      {tags.map((q) => { const z = Math.max(.62, Math.min(1.05, 24 / Math.max(q.dist, 1) + .5)) * (half ? .95 : 1); return <div key={q.u} style={{position: 'absolute', left: q.x, top: q.y, transform: `translate(-50%,-100%) scale(${z})`, transformOrigin: '50% 100%', textAlign: 'center', whiteSpace: 'nowrap'}}><div style={{background: 'rgba(14,18,28,.78)', borderBottom: `5px solid ${COL[q.u]}`, padding: '7px 14px', fontSize: 30, display: 'flex', alignItems: 'center'}}><Num u={q.u} sim={sim} size={34} />{name(q.u)}</div><div style={{width: 3, height: 22, background: COL[q.u], margin: '0 auto'}} /></div>; })}
      {sh.label && <div style={{position: 'absolute', left: half ? 28 : 48, top: half ? 28 : 42, textShadow: SH}}>
        <div style={{fontSize: half ? 42 : 52, lineHeight: 1.2}}>{sh.label}</div>
        {sh.sub && <div style={{fontSize: 32, marginTop: 10, display: 'flex', alignItems: 'center'}}>{sh.hero && <Num u={sh.hero} sim={sim} size={40} />}{sh.sub}</div>}
        {sh.hero && <div style={{marginTop: 14, fontSize: 34}}>{over ? <span style={{fontSize: 72}}>{sim.horses.find((h) => h.umaban === sh.hero)!.finish}<span style={{fontSize: 34}}> 着</span></span> : <><span style={{fontSize: 72}}>{F.rank.indexOf(sh.hero) + 1}</span> 番手</>}</div>}
      </div>}
      {half && <div style={{position: 'absolute', left: 28, top: 88, fontSize: 30, textShadow: SH}}>{over ? 'ゴール' : `残り ${F.rem}m`}</div>}
      {sh.map && <div style={{position: 'absolute', right: 44, top: 40, textAlign: 'right', textShadow: SH}}>
        <svg width={328} height={mh} style={{display: 'block', filter: 'drop-shadow(0 2px 6px rgba(0,0,0,.6))'}}><path d={'M' + ring.map((q) => `${MX(q[0])},${MY(q[1])}`).join('L') + 'Z'} fill="rgba(14,18,28,.35)" stroke="#fff" strokeWidth={5} />
          {F.p.map((q, i) => hot.includes(sim.horses[i].umaban) ? null : <circle key={i} cx={MX(q[0])} cy={MY(q[1])} r={4} fill="#dfe6ee" />)}
          {F.p.map((q, i) => hot.includes(sim.horses[i].umaban) ? <circle key={i} cx={MX(q[0])} cy={MY(q[1])} r={9} fill={COL[sim.horses[i].umaban]} stroke="#10141e" strokeWidth={2} /> : null)}</svg>
        <div style={{fontSize: 36, marginTop: 6}}>{over ? 'ゴール' : `残り ${F.rem}m`}</div></div>}
      {sh.title && <div style={{position: 'absolute', left: 110, top: 300, textShadow: SH, opacity: Math.min(1, s * 2) * (s > 4.9 ? Math.max(0, 1 - (s - 4.9) * 2) : 1)}}>
        <div style={{fontSize: 46}}>12月20日 阪神 芝1600m</div><div style={{fontSize: 104, lineHeight: 1.25}}>朝日杯FS<br />展開は、ふたつある</div><div style={{fontSize: 42, marginTop: 18}}>逃げ馬・中団・ラチ沿い・真上から見比べる</div></div>}
      {cap && <div style={{position: 'absolute', left: 0, right: 0, bottom: 74, display: 'flex', justifyContent: 'center', alignItems: 'center'}}>
        <Img src={staticFile(Math.floor(s * 6) % 2 && s - cap.at < 2.6 ? 'icon_asumeshi_open.png' : 'icon_asumeshi.png')} style={{width: 124, height: 124, borderRadius: 62, border: '5px solid #fff', marginRight: 22}} />
        <div style={{background: 'rgba(14,18,28,.82)', padding: '20px 34px', fontSize: 46, borderRadius: 14}}>{cap.text}</div></div>}
      {!half && <Foot />}
    </AbsoluteFill>);
};
export const Foot: React.FC = () => <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, padding: '9px 24px', background: 'rgba(14,18,28,.72)', fontSize: 22, fontWeight: 400, display: 'flex', justifyContent: 'space-between', fontFamily: FONT, color: '#fff'}}><span>見本：馬番・枠は仮（枠順発表前）。着順とタイムは見本用の計算で、予想の印ではありません</span><span>コース © OpenStreetMap contributors</span></div>;

// 2画面の上にかぶせる帯（透明の1枚絵）・最後のまとめ
const Plate: React.FC<{kind: string}> = ({kind}) => (
  <AbsoluteFill style={{fontFamily: FONT, color: '#fff', fontWeight: 700}}>
    <div style={{position: 'absolute', left: 958, top: 0, width: 4, height: 1080, background: '#fff'}} />
    <div style={{position: 'absolute', left: 0, right: 0, bottom: 74, display: 'flex', justifyContent: 'center', alignItems: 'center'}}><Img src={staticFile('icon_asumeshi.png')} style={{width: 124, height: 124, borderRadius: 62, border: '5px solid #fff', marginRight: 22}} /><div style={{background: 'rgba(14,18,28,.86)', padding: '20px 34px', fontSize: 46, borderRadius: 14}}>{kind === 'top' ? '直線の入口までは、どちらも並びはほぼ同じ' : '展開ひとつで、主役が入れ替わる'}</div></div><Foot />
  </AbsoluteFill>);
const End: React.FC = () => {
  const s = useCurrentFrame() / FPS, col = (t: string, p: string, l: string[], c: string, d: number) => <div style={{width: 780, opacity: Math.min(1, Math.max(0, (s - d) * 2.5))}}><div style={{fontSize: 48, borderBottom: `8px solid ${c}`, paddingBottom: 16}}>{t}</div><div style={{fontSize: 32, margin: '20px 0 26px', fontWeight: 400}}>{p}</div>{l.map((n, i) => <div key={n} style={{fontSize: i ? 44 : 60, marginBottom: 18, color: i ? '#fff' : c}}><span style={{display: 'inline-block', width: 110}}>{i + 1}着</span>{n}</div>)}</div>;
  return <AbsoluteFill style={{background: '#131a28', fontFamily: FONT, color: '#fff', fontWeight: 700}}>
    <div style={{position: 'absolute', left: 130, top: 90, fontSize: 66}}>同じ18頭でも、結果は変わる</div>
    <div style={{position: 'absolute', left: 130, top: 250, right: 130, display: 'flex', justifyContent: 'space-between'}}>{col('楽に逃げた場合', '前半800m 47.7秒（仮）', ['ブラッドバローズ', 'サトノハクマイ', 'ブルージェイ'], COL[9], .3)}{col('先行争いになった場合', '前半800m 45.6秒（仮）', ['レッチュベルク', 'トウシンマジック', 'サトノハクマイ'], COL[16], 1.1)}</div>
    <div style={{position: 'absolute', left: 130, bottom: 100, display: 'flex', alignItems: 'center', fontSize: 50, opacity: Math.min(1, Math.max(0, (s - 2.2) * 2.5))}}><Img src={staticFile('icon_asumeshi.png')} style={{width: 150, height: 150, borderRadius: 75, border: '5px solid #fff', marginRight: 30}} />どちらになるかは、枠順が出てから考える</div><Foot /></AbsoluteFill>;
};

export const ViewsRoot: React.FC = () => (<>
  <Composition id="View" component={View as unknown as React.FC<Record<string, unknown>>} fps={FPS} width={1920} height={1080} durationInFrames={30} defaultProps={{shot: 'sky'}} calculateMetadata={({props}) => { const q = SHOTS[(props as {shot: string}).shot]; return {durationInFrames: Math.round(q.sec * FPS), width: q.w || 1920}; }} />
  <Composition id="Plate" component={Plate as unknown as React.FC<Record<string, unknown>>} fps={FPS} width={1920} height={1080} durationInFrames={1} defaultProps={{kind: 'top'}} />
  <Composition id="End" component={End} fps={FPS} width={1920} height={1080} durationInFrames={FPS * 6} />
</>);

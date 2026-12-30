// 展開の3D「斜め上から追う」カットの試し撮り（2026-12-30）。見本＝斜め上の空撮・低い日差しの長い影・流れる地面・名札と点線
// 動きのぶれは、1コマを sub 個に割って書き出し、あとで ffmpeg の tmix で重ねる（fps＝30×sub）
// 例: npx remotion render src/aerial-index.ts Aerial out.mp4 --public-dir=<public> --props=<props.json> --gl=angle --concurrency=1
import React, {useCallback, useLayoutEffect, useMemo, useState} from 'react';
import * as THREE from 'three';
import {AbsoluteFill, cancelRender, Composition, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import {HDRLoader} from 'three/examples/jsm/loaders/HDRLoader.js';
import * as BGU from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import {cumDistTable, gallopTime, WAKU, Frame, HorseMeta, V3} from '../race3d/logic';
import {buildField, disposeField, disposeKit, HorseRig, loadHorseKit, poseRig} from '../race3d/horses';
import {Assets, Track, ViewScene} from '../race3d/ViewScene';
import {Post} from '../race3d/Post';
import {dressCloth, dressRider, legPoints} from './jockey';

const INTRO = 1.0;
type Sim = {horses: (HorseMeta & {coat?: string})[]; frame: Frame[]; track: Track};
type Tag = {u: number; role: string; color: string; dx: number; dy: number; from?: number};
export type AerialProps = {
  sim: string; sec: number; sub: number; t: [number, number][];
  follow: number[];                       // この馬たちの真ん中を追う
  side: number; ahead: number; h: number; fov: number; lookAhead: number;   // カメラ＝外ラチ側へ side m・前へ ahead m・高さ h m
  sun: [number, number, number];          // 日の向き（内ラチ側へ・前へ・高さ）
  sunAt?: number; tags: Tag[]; label: string; note: string; ui: boolean; silk?: boolean;
};
type P = {x: number; y: number; fx: number; fy: number; ox: number; oy: number; yaw: number};
const mix = (a: number, b: number, w: number) => a + (b - a) * w;
const v3 = (x: number, y: number, h: number): V3 => [x, h, -y];
const COAT: Record<string, [string, string, string, string]> = {鹿毛: ['#6f3d20', '#3d2213', '#8a5230', '#140c08'], 黒鹿毛: ['#3f2718', '#20130c', '#573622', '#0c0806'], 青鹿毛: ['#231811', '#120c08', '#36271c', '#080605'], 栗毛: ['#97501f', '#6b3614', '#b5703a', '#a8642c'], 芦毛: ['#b9bcc0', '#8d9196', '#d8dadd', '#e6e7e9']};
const SILK = ['#d7263d', '#1b6ec2', '#f2c230', '#1f9d55', '#f08a24', '#7b3fb5', '#e85d9a', '#23b5b5', '#f4f4f0', '#222831'];

const sampler = (sim: Sim, fps = 30) => {
  const n = sim.frame.length, idx = (t: number) => Math.max(0, Math.min(n - 1.001, (t + INTRO) * fps));
  const xy = (i: number, t: number) => { const k = idx(t), a = Math.floor(k), w = k - a, p = sim.frame[a].p[i], q = sim.frame[a + 1].p[i]; return [mix(p[0], q[0], w), mix(p[1], q[1], w)]; };
  const side = sim.track.turn === 'right' ? 1 : -1;
  const at = (u: number, t: number): P => {
    const i = sim.horses.findIndex((h) => h.umaban === u), [x, y] = xy(i, t), a = xy(i, t - .25), b = xy(i, t + .25);
    const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, fx = (b[0] - a[0]) / l, fy = (b[1] - a[1]) / l;
    return {x, y, yaw: Math.atan2(fy, fx), fx, fy, ox: -fy * side, oy: fx * side};
  };
  return {at, idx};
};
const tAt = (T: [number, number][], s: number) => { for (let i = 1; i < T.length; i++) if (s <= T[i][0]) return mix(T[i - 1][1], T[i][1], (s - T[i - 1][0]) / (T[i][0] - T[i - 1][0])); return T[T.length - 1][1]; };

const CameraRig: React.FC<{pos: V3; target: V3; fov: number}> = ({pos, target, fov}) => {
  const {camera} = useThree(); (camera as THREE.PerspectiveCamera).fov = fov; camera.position.set(...pos); camera.lookAt(...target); camera.updateProjectionMatrix(); return null;
};
const Env: React.FC<{env: THREE.Texture}> = ({env}) => {
  const {scene, gl} = useThree();
  useLayoutEffect(() => { const g = new THREE.PMREMGenerator(gl), r = g.fromEquirectangular(env); scene.environment = r.texture; scene.environmentIntensity = .34; return () => { scene.environment = null; r.dispose(); g.dispose(); }; }, [env, gl, scene]);
  return null;
};
type Loaded = {sim: Sim; rigs: HorseRig[]; assets: Assets; table: number[][]; release: () => void};
const tex = async (f: string, rep = false) => { const t = await new THREE.TextureLoader().loadAsync(staticFile(f)); t.colorSpace = f.endsWith('_n.jpg') ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 16; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; return t; };

export const Aerial: React.FC<AerialProps> = (pr) => {
  const f = useCurrentFrame(), s = f / (30 * pr.sub), t = tAt(pr.t, s), W = 1920, H = 1080;
  const [L, setL] = useState<Loaded | null>(null);
  const [font] = useState(() => delayRender('字体'));
  useLayoutEffect(() => { Promise.all([['Rounded', 'fonts/MPLUSRounded1c-Black.ttf'], ['Dela', 'fonts/DelaGothicOne-Regular.ttf']].map(async ([n, u]) => { const ff = new FontFace(n, `url(${staticFile(u)})`); await ff.load(); (document.fonts as unknown as {add(f: FontFace): void}).add(ff); })).then(() => continueRender(font)).catch(() => continueRender(font)); }, [font]);
  useLayoutEffect(() => {
    const hold = delayRender('3Dの準備', {timeoutInMilliseconds: 240000}); let done = false, dead = false; const release = () => { if (!done) { done = true; continueRender(hold); } };
    let drop = () => {};
    (async () => {
      const sim = (await (await fetch(staticFile(pr.sim))).json()) as Sim;
      const kit = await loadHorseKit(staticFile('horse.glb'));
      kit.scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const g = m.geometry.clone(); for (const a of ['normal', 'uv', 'tangent']) g.deleteAttribute(a); m.geometry = BGU.mergeVertices(g, 1e-4); m.geometry.computeVertexNormals(); });
      legPoints(kit.scene);
      const [sky, grass, grassN, env] = await Promise.all([tex('sky.jpg'), tex('grass.jpg', true), tex('grass_n.jpg', true), new HDRLoader().loadAsync(staticFile('env.hdr'))]); env.mapping = THREE.EquirectangularReflectionMapping;
      const rigs = buildField(kit, sim.horses);
      rigs.forEach((r, i) => {
        const c = COAT[sim.horses[i].coat || '鹿毛'] || COAT.鹿毛;
        r.model.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; for (const q of (Array.isArray(m.material) ? m.material : [m.material]) as THREE.MeshStandardMaterial[]) { const k = ['Main', 'Main_Dark', 'Main_Light', 'Hair'].indexOf(q.name); if (k >= 0) q.color.set(c[k]); q.roughness = k === 3 ? .85 : .58; q.envMapIntensity = .55; if (k !== 3 && (sim.horses[i].coat || '鹿毛') !== '栗毛') { q.vertexColors = true; q.needsUpdate = true; } } });
        const u = sim.horses[i].umaban; dressRider(r, u, sim.horses[i].waku); dressCloth(r, u);
      });
      drop = () => { disposeField(rigs); disposeKit(kit); };
      if (dead) return drop();
      setL({sim, rigs, assets: {sky, env, grass, grassN}, table: cumDistTable(sim.frame), release});
    })().catch((e) => { if (!dead) cancelRender(e); });
    return () => { dead = true; release(); drop(); };
  }, [pr.sim]);
  const S = useMemo(() => (L ? sampler(L.sim) : null), [L]);
  const onReady = useCallback(() => L?.release(), [L]);
  const tgt = useMemo(() => new THREE.Object3D(), []);   // 光の向き先は場面に直接置く（光の子にすると、光からの相対の位置になって向きが狂う）
  if (!L || !S) return <AbsoluteFill style={{background: '#9fb9cf'}} />;

  const k = S.idx(t), k0 = Math.floor(k), F = L.sim.frame[Math.round(k)];
  const ps = pr.follow.map((u) => S.at(u, t)), n = ps.length, c = ps.reduce((a, p) => ({x: a.x + p.x / n, y: a.y + p.y / n, fx: a.fx + p.fx / n, fy: a.fy + p.fy / n, ox: a.ox + p.ox / n, oy: a.oy + p.oy / n}), {x: 0, y: 0, fx: 0, fy: 0, ox: 0, oy: 0});
  const pos = v3(c.x + c.ox * pr.side + c.fx * pr.ahead, c.y + c.oy * pr.side + c.fy * pr.ahead, pr.h), target = v3(c.x + c.fx * pr.lookAhead, c.y + c.fy * pr.lookAhead, .9);
  L.rigs.forEach((r, i) => { const u = L.sim.horses[i].umaban, p = S.at(u, t), d = mix(L.table[k0][i], L.table[k0 + 1][i], k - k0) + i * 1.37; poseRig(r, p.x, -p.y, p.yaw, gallopTime(d, r.gallop.getClip().duration), t > .05); });
  const pc = new THREE.PerspectiveCamera(pr.fov, W / H, .1, 5000); pc.position.set(...pos); pc.lookAt(...target); pc.updateMatrixWorld(); pc.updateProjectionMatrix();
  // 文字（名札・残りの距離）は、重ねる sub コマのあいだ同じ時刻で描く＝動きのぶれでにじまない（2026-12-30）
  const sU = (Math.floor(f / pr.sub) * pr.sub + (pr.sub - 1) / 2) / (30 * pr.sub), tU = tAt(pr.t, sU), FU = L.sim.frame[Math.round(S.idx(tU))];
  const psU = pr.follow.map((u) => S.at(u, tU)), cU = psU.reduce((a, p) => ({x: a.x + p.x / n, y: a.y + p.y / n, fx: a.fx + p.fx / n, fy: a.fy + p.fy / n, ox: a.ox + p.ox / n, oy: a.oy + p.oy / n}), {x: 0, y: 0, fx: 0, fy: 0, ox: 0, oy: 0});
  const pcU = new THREE.PerspectiveCamera(pr.fov, W / H, .1, 5000); pcU.position.set(...v3(cU.x + cU.ox * pr.side + cU.fx * pr.ahead, cU.y + cU.oy * pr.side + cU.fy * pr.ahead, pr.h)); pcU.lookAt(...v3(cU.x + cU.fx * pr.lookAhead, cU.y + cU.fy * pr.lookAhead, .9)); pcU.updateMatrixWorld(); pcU.updateProjectionMatrix();
  const tags = pr.tags.filter((q) => sU >= (q.from || 0)).map((q) => { const p = S.at(q.u, tU), v = new THREE.Vector3(p.x, 1.1, -p.y).project(pcU); const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * H; return {...q, x, y, dx: Math.max(30 + (q.dx < 0 ? 400 : 0), Math.min(W - 30 - (q.dx < 0 ? 0 : 400), x + q.dx)) - x, dy: Math.max(120 + (q.dy < 0 ? 100 : 0), Math.min(H - 80 - (q.dy < 0 ? 0 : 100), y + q.dy)) - y, a: Math.min(1, (sU - (q.from || 0)) * 4), ok: v.z < 1 && x > 60 && x < W - 60 && y > 130 && y < H - 90}; }).filter((q) => q.ok);
  const sr = S.at(pr.follow[0], pr.sunAt ?? 80), sun = v3(c.x - sr.ox * pr.sun[0] + sr.fx * pr.sun[1], c.y - sr.oy * pr.sun[0] + sr.fy * pr.sun[1], pr.sun[2]);
  const name = (u: number) => L.sim.horses.find((h) => h.umaban === u)!;
  return (
    <AbsoluteFill style={{background: '#9fb9cf'}}>
      <ThreeCanvas width={W} height={H} shadows flat gl={{antialias: false}} camera={{fov: pr.fov, near: .12, far: 5200}}>
        <CameraRig pos={pos} target={target} fov={pr.fov} /><Env env={L.assets.env} />
        <hemisphereLight args={['#e6efff', '#5f7a4a', .7]} />
        <directionalLight target={tgt} position={sun} color="#ffeacc" intensity={4.6} castShadow shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-left={-46} shadow-camera-right={46} shadow-camera-top={46} shadow-camera-bottom={-46} shadow-camera-near={5} shadow-camera-far={420} shadow-bias={-.0003} shadow-normalBias={.03}>
        </directionalLight>
        <primitive object={tgt} position={[c.x, 0, -c.y]} />
        <ViewScene track={L.sim.track} assets={L.assets} gate={null} />
        {L.rigs.map((r, i) => <primitive key={i} object={r.root} />)}
        <Post onReady={onReady} />
      </ThreeCanvas>
      <div style={{position: 'absolute', left: 0, right: 0, top: 0, height: 300, backdropFilter: 'blur(7px)', WebkitMaskImage: 'linear-gradient(#000, transparent)', maskImage: 'linear-gradient(#000, transparent)'}} />
      <div style={{position: 'absolute', left: 0, right: 0, bottom: 0, height: 260, backdropFilter: 'blur(9px)', WebkitMaskImage: 'linear-gradient(transparent, #000)', maskImage: 'linear-gradient(transparent, #000)'}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(255,226,180,.10), rgba(255,226,180,0) 34%, rgba(20,24,40,0) 70%, rgba(20,24,40,.14))'}} />
      {pr.ui ? <AbsoluteFill style={{fontFamily: 'Rounded, sans-serif', color: '#fff'}}>
        <svg width={W} height={H} style={{position: 'absolute', left: 0, top: 0}}>
          {tags.map((q) => <g key={q.u} opacity={q.a}><line x1={q.x} y1={q.y} x2={q.x + q.dx} y2={q.y + q.dy} stroke="#fff" strokeWidth={3} strokeDasharray="3 8" strokeLinecap="round" /><circle cx={q.x} cy={q.y} r={7} fill={q.color} stroke="#fff" strokeWidth={3} /></g>)}
        </svg>
        {tags.map((q) => { const h = name(q.u), [b, fg] = WAKU[h.waku]; return (
          <div key={q.u} style={{position: 'absolute', left: q.x + q.dx, top: q.y + q.dy, transform: `translate(${q.dx < 0 ? '-100%' : '0'}, ${q.dy < 0 ? '-100%' : '0'}) scale(${.85 + .15 * q.a})`, opacity: q.a, background: 'rgba(18,22,34,.92)', borderLeft: `8px solid ${q.color}`, borderRadius: 10, padding: '10px 20px 10px 14px', display: 'flex', alignItems: 'center', whiteSpace: 'nowrap', boxShadow: '0 6px 18px rgba(0,0,0,.35)'}}>
            <span style={{width: 44, height: 44, borderRadius: 8, background: b, color: fg, display: 'inline-flex', alignItems: 'center', justifyContent: 'center', fontSize: 28, marginRight: 14, border: '2px solid rgba(255,255,255,.6)'}}>{q.u}</span>
            <span><div style={{fontSize: 38, lineHeight: 1.15}}>{h.name}</div><div style={{fontSize: 22, color: q.color, lineHeight: 1.3}}>{q.role}</div></span>
          </div>); })}
        <div style={{position: 'absolute', left: 40, top: 34, background: 'rgba(18,22,34,.9)', borderRadius: 12, padding: '10px 22px', fontSize: 34, display: 'flex', alignItems: 'center'}}><span style={{background: '#F6B21B', color: '#1a1a1a', borderRadius: 8, padding: '0 12px', marginRight: 14, fontFamily: 'Dela, sans-serif'}}>Q</span>{pr.label}</div>
        <div style={{position: 'absolute', right: 40, top: 40, fontSize: 34, textShadow: '0 2px 10px rgba(0,0,0,.7)'}}>{FU.phase === 'ゴール' ? 'ゴール' : `残り ${FU.rem}m`}</div>
        <div style={{position: 'absolute', left: 40, bottom: 30, fontSize: 24, opacity: .92, textShadow: '0 2px 8px rgba(0,0,0,.8)'}}>{pr.note}</div>
      </AbsoluteFill> : null}
    </AbsoluteFill>
  );
};

export const AerialRoot: React.FC = () => (
  <Composition id="Aerial" component={Aerial as unknown as React.FC<Record<string, unknown>>} fps={30} width={1920} height={1080} durationInFrames={30}
    defaultProps={{sim: 'sim_A.json', sec: 1, sub: 1, t: [[0, 80], [1, 81]], follow: [1], side: 24, ahead: 8, h: 15, fov: 30, lookAhead: 0, sun: [90, 30, 26], tags: [], label: '', note: '', ui: true} as unknown as Record<string, unknown>}
    calculateMetadata={({props}) => { const p = props as unknown as AerialProps; return {fps: 30 * p.sub, durationInFrames: Math.round(p.sec * 30 * p.sub)}; }} />
);

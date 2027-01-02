// 視点の見本用の景色。Scene.tsx より写実寄り：雲のある空の写真・芝の写真の質感・丸い木・観客・ゲート
import React, {useEffect, useMemo} from 'react';
import * as THREE from 'three';
import {mergeVertices} from 'three/examples/jsm/utils/BufferGeometryUtils.js';

export type Track = {w: number; turn: string; shapes: Record<string, number[][][]>; marks: {u: number; a: number[]; b: number[]}[]; stand: number[][]; poles: {u: number; p: number[]}[]};
export type Assets = {sky: THREE.Texture; env: THREE.Texture; grass: THREE.Texture; grassN: THREE.Texture};
const rnd = (n: number) => { const x = Math.sin(n * 12.9898) * 43758.5453; return x - Math.floor(x); };

const canvasTex = (w: number, h: number, draw: (x: CanvasRenderingContext2D) => void, sx: number, sy = sx) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')!);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(sx, sy); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t;
};
// 大きなむら（近くは芝の写真、遠くはこのむらで単調さを消す）
const patchTex = () => canvasTex(512, 512, (x) => {
  x.clearRect(0, 0, 512, 512);
  for (let i = 0; i < 260; i++) {
    const r = 12 + rnd(i) * 60, px = rnd(i + 11) * 512, py = rnd(i + 23) * 512, c = rnd(i + 5) > 0.5 ? '170,185,90' : '10,45,15';
    for (const ox of [-512, 0, 512]) for (const oy of [-512, 0, 512]) {
      const g = x.createRadialGradient(px + ox, py + oy, 0, px + ox, py + oy, r); g.addColorStop(0, `rgba(${c},0.13)`); g.addColorStop(1, `rgba(${c},0)`);
      x.fillStyle = g; x.fillRect(px + ox - r, py + oy - r, r * 2, r * 2);
    }
  }
}, 1 / 70);
const dirtTex = () => canvasTex(512, 512, (x) => {
  x.fillStyle = '#9a7a5c'; x.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 14000; i++) { x.fillStyle = rnd(i) > 0.5 ? 'rgba(60,42,28,0.22)' : 'rgba(215,190,160,0.16)'; const s = 1 + rnd(i + 3) * 2; x.fillRect(rnd(i + 7) * 512, rnd(i + 13) * 512, s, s); }
}, 1 / 7);
const seatTex = () => canvasTex(1024, 256, (x) => {
  x.fillStyle = '#8f98a3'; x.fillRect(0, 0, 1024, 256);
  for (let r = 0; r < 20; r++) for (let c = 0; c < 170; c++) { const v = rnd(r * 197 + c); if (v < 0.16) continue; x.fillStyle = ['#2b3347', '#e9e4da', '#7c2f33', '#4b5563', '#c9b28a', '#1f2937', '#5b7aa6'][Math.floor(rnd(r * 31 + c * 7) * 7)]; x.fillRect(c * 6 + 1, r * 12.8 + 3, 4, 8); }
}, 1);

const flat = (o: number[][], hole?: number[][]) => {
  const sh = new THREE.Shape(o.map((q) => new THREE.Vector2(q[0], q[1]))); if (hole) sh.holes.push(new THREE.Path(hole.map((q) => new THREE.Vector2(q[0], q[1]))));
  const g = new THREE.ShapeGeometry(sh, 1); g.rotateX(-Math.PI / 2); return g;
};
// 柵：丸みのある横木（断面6角）
const rail = (pts: number[][], y: number, r: number, closed = true) => {
  const c = new THREE.CatmullRomCurve3(pts.map((q) => new THREE.Vector3(q[0], y, -q[1])), closed);
  return new THREE.TubeGeometry(c, pts.length * 2, r, 6, closed);
};
// 点が多角形の中か（引き込み線の上には柵と木を置かない）
const within = (P: number[][], x: number, y: number) => {
  let c = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) if ((P[i][1] > y) !== (P[j][1] > y) && x < (P[j][0] - P[i][0]) * (y - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) c = !c;
  return c;
};
// 輪を、hit に当たる所で切り分ける（当たらなければ輪のまま）
const runs = (R: number[][], hit: (q: number[]) => boolean): {pts: number[][]; closed: boolean}[] => {
  const k = R.findIndex(hit); if (k < 0) return [{pts: R, closed: true}];
  const out: {pts: number[][]; closed: boolean}[] = []; let cur: number[][] = [];
  for (let i = 1; i <= R.length; i++) { const q = R[(k + i) % R.length]; if (hit(q)) { if (cur.length > 1) out.push({pts: cur, closed: false}); cur = []; } else cur.push(q); }
  return out;
};
const Inst: React.FC<{geo: THREE.BufferGeometry; mat: THREE.Material; mats: THREE.Matrix4[]; colors?: string[]; shadow?: boolean}> = ({geo, mat, mats, colors, shadow}) => {
  const m = useMemo(() => {
    const o = new THREE.InstancedMesh(geo, mat, Math.max(1, mats.length)); o.count = mats.length; const c = new THREE.Color();
    mats.forEach((x, i) => { o.setMatrixAt(i, x); if (colors) o.setColorAt(i, c.set(colors[i % colors.length])); });
    o.castShadow = !!shadow; o.receiveShadow = true; o.frustumCulled = false; return o;
  }, [geo, mat, mats, colors, shadow]);
  useEffect(() => () => { m.dispose(); }, [m]);
  return <primitive object={m} />;
};
const M = (x: number, y: number, z: number, s = 1, ry = 0, sy = s) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry), new THREE.Vector3(s, sy, s));
const LEAF = ['#3f6b33', '#4d7a38', '#35592d', '#5b7f3d', '#6d7f3a', '#2f5230'];
const CLOTH = ['#23304a', '#f1efe9', '#8c2f35', '#3c4450', '#d3b98a', '#19202c', '#577bb0', '#6b4a3a', '#b9c2cc', '#2f5a46'];

export const ViewScene: React.FC<{track: Track; assets: Assets; gate: {x: number; z: number; yaw: number}[] | null}> = ({track, assets, gate}) => {
  const e = useMemo(() => {
    const s = track.shapes, T = s['芝外'] || s['芝'], isRing = (v: unknown) => Array.isArray((v as number[][][])[0][0]), all = Object.values(s).filter(isRing).flat(2) as number[][];
    const strip = (k: string) => (s[k] ? flat(s[k] as unknown as number[][]) : null);   // 引き込み線・直線コース（輪でない帯）
    const cx = all.reduce((a, q) => a + q[0], 0) / all.length, cy = all.reduce((a, q) => a + q[1], 0) / all.length;
    const ch = s['chute'] as unknown as number[][] | undefined, onChute = (q: number[]) => !!ch && within(ch, q[0], q[1]);
    const trunks: THREE.Matrix4[] = [], leaves: THREE.Matrix4[] = [];
    T[1].forEach((q, i) => {
      if (i % 2) return;
      const dx = q[0] - cx, dy = q[1] - cy, l = Math.hypot(dx, dy) || 1;
      for (let k = 0; k < 4; k++) {
        const d = 34 + k * 22 + rnd(i * 7 + k) * 18, x = q[0] + dx / l * d + (rnd(i + k * 3) - .5) * 16, y = q[1] + dy / l * d;
        if (onChute([x, y]) || track.stand.some((a) => Math.hypot(a[0] - x, a[1] - y) < 85)) continue;
        const h = .8 + rnd(i * 13 + k) * .8;
        trunks.push(M(x, 0, -y, h));
        for (let j = 0; j < 4; j++) leaves.push(M(x + (rnd(i * 5 + k * 17 + j) - .5) * 4.5 * h, (4.6 + j * 1.25) * h, -y + (rnd(i * 3 + k * 11 + j) - .5) * 4.5 * h, h * (2.9 - j * .35), rnd(i + j) * 6, h * (2.3 - j * .2)));
      }
    });
    // 葉のかたまり：球をでこぼこにする
    const ico = new THREE.IcosahedronGeometry(1, 3); ico.deleteAttribute('normal'); ico.deleteAttribute('uv'); const leafGeo = mergeVertices(ico, 1e-4); /* 点をまとめて、なめらかな面にする */ const P = leafGeo.attributes.position;
    for (let i = 0; i < P.count; i++) { const v = new THREE.Vector3().fromBufferAttribute(P, i); const n = 1 + .22 * Math.sin(v.x * 7 + v.y * 5) * Math.cos(v.z * 8 + v.y * 3); v.multiplyScalar(n); P.setXYZ(i, v.x, v.y, v.z); }
    leafGeo.computeVertexNormals();
    // 観客：外ラチ沿い（直線）。外向き＝ゴールの線の a→b
    const g0 = track.marks.find((m) => m.u === 0)!; let ox = g0.b[0] - g0.a[0], oy = g0.b[1] - g0.a[1]; const ol = Math.hypot(ox, oy); ox /= ol; oy /= ol;
    const body: THREE.Matrix4[] = [], head: THREE.Matrix4[] = []; const S = track.stand;
    for (let i = 0; i < S.length - 1; i++) for (let k = 0; k < 95; k++) {
      const f = rnd(i * 211 + k), d = -43 + Math.pow(rnd(i * 97 + k * 3), 1.6) * 16, x = S[i][0] + (S[i + 1][0] - S[i][0]) * f + ox * d, y = S[i][1] + (S[i + 1][1] - S[i][1]) * f + oy * d, h = .92 + rnd(k * 7 + i) * .16;
      body.push(M(x, .78 * h, -y, h)); head.push(M(x, 1.58 * h, -y, h));
    }
    const posts: THREE.Matrix4[] = []; // 2026-12-21 外回りの輪の内側（T[0]）に柵を立てると、内回りの馬の通り道を横切る（Scene.tsx と同じ直し）。芝は一番内側と一番外側だけ
    const rings = [T[1], s['芝']?.[0] ?? T[0], s['ダート']?.[0], s['ダート']?.[1]].filter(Boolean) as number[][][];
    for (const R of rings) R.forEach((a, i) => { const b = R[(i + 1) % R.length]; for (const f of [0, .5]) { const q = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; if (!onChute(q)) posts.push(M(q[0], .5, -q[1])); } });
    return {
      cx, cy, ox, oy, trunks, leaves, leafGeo, body, head, posts, bodyC: body.map((_, i) => CLOTH[Math.floor(rnd(i + 5) * CLOTH.length)]), leafC: leaves.map((_, i) => LEAF[Math.floor(rnd(Math.floor(i / 4) + 2) * LEAF.length)]),
      turf: flat(T[1], T[0]), chute: strip('chute'), tchute: strip('芝直線'), turfIn: s['芝'] && s['芝'] !== T ? flat(s['芝'][1], s['芝'][0]) : null, dirt: s['ダート'] ? flat(s['ダート'][1], s['ダート'][0]) : null,
      rails: rings.flatMap((r) => runs(r, onChute)).map((r) => rail(r.pts, 1.02, .075, r.closed)), patch: patchTex(), dt: dirtTex(), seat: seatTex(),
      trunkGeo: new THREE.CylinderGeometry(.22, .34, 4.6, 7).translate(0, 2.3, 0), bodyGeo: new THREE.CapsuleGeometry(.23, .9, 3, 8), headGeo: new THREE.SphereGeometry(.13, 8, 6), postGeo: new THREE.CylinderGeometry(.045, .045, 1.0, 6),
      mTrunk: new THREE.MeshStandardMaterial({color: '#57432f', roughness: 1}), mLeaf: new THREE.MeshStandardMaterial({roughness: .95}), mBody: new THREE.MeshStandardMaterial({roughness: .9}), mHead: new THREE.MeshStandardMaterial({color: '#3a2c25', roughness: .8}), mPost: new THREE.MeshStandardMaterial({color: '#f4f6f5', roughness: .5}),
    };
  }, [track]);
  const grassMat = (tile: number, color: string) => { const a = assets.grass.clone(), n = assets.grassN.clone(); for (const t of [a, n]) { t.repeat.set(1 / tile, 1 / tile); t.needsUpdate = true; } return new THREE.MeshStandardMaterial({map: a, normalMap: n, normalScale: new THREE.Vector2(.8, .8), color, roughness: .95, envMapIntensity: .5}); };
  const [mTurf, mField] = useMemo(() => [grassMat(2.6, '#b9d98f'), grassMat(5, '#9fbf7c')], [assets]);
  const g0 = track.marks.find((m) => m.u === 0)!;
  return (
    <>
      <fog attach="fog" args={['#c9d9e6', 260, 1900]} />
      <mesh rotation={[0, 2.2, 0]} renderOrder={-1}><sphereGeometry args={[2600, 48, 32]} /><meshBasicMaterial map={assets.sky} fog={false} side={THREE.BackSide} depthWrite={false} toneMapped={false} color="#ffffff" /></mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -.12, 0]} receiveShadow material={mField}><planeGeometry args={[6000, 6000]} onUpdate={(g) => { const u = g.attributes.uv; if (!g.userData.k) { for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * 6000, u.getY(i) * 6000); g.userData.k = 1; } }} /></mesh>
      {e.turfIn && <mesh geometry={e.turfIn} position={[0, -.04, 0]} receiveShadow material={mTurf} />}
      <mesh geometry={e.turf} receiveShadow material={mTurf} />
      <mesh geometry={e.turf} position={[0, .015, 0]}><meshBasicMaterial map={e.patch} transparent depthWrite={false} polygonOffset polygonOffsetFactor={-2} /></mesh>
      {e.dirt && <mesh geometry={e.dirt} position={[0, .03, 0]} receiveShadow><meshStandardMaterial map={e.dt} roughness={1} envMapIntensity={.4} /></mesh>}
      {e.tchute && <mesh geometry={e.tchute} position={[0, .008, 0]} receiveShadow material={mTurf} />}
      {e.chute && <mesh geometry={e.chute} position={[0, .035, 0]} receiveShadow><meshStandardMaterial map={e.dt} roughness={1} envMapIntensity={.4} /></mesh>}
      {e.rails.map((g, i) => <mesh key={i} geometry={g} castShadow material={e.mPost} />)}
      <Inst geo={e.postGeo} mat={e.mPost} mats={e.posts} />
      <Inst geo={e.trunkGeo} mat={e.mTrunk} mats={e.trunks} />
      <Inst geo={e.leafGeo} mat={e.mLeaf} mats={e.leaves} colors={e.leafC} shadow />
      <Inst geo={e.bodyGeo} mat={e.mBody} mats={e.body} colors={e.bodyC} shadow />
      <Inst geo={e.headGeo} mat={e.mHead} mats={e.head} />
      {track.stand.slice(0, -1).map((a, i) => {
        const b = track.stand[i + 1], mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, len = Math.hypot(b[0] - a[0], b[1] - a[1]) + .3, ang = Math.atan2(e.ox, -e.oy);
        return (
          <group key={'s' + i} position={[mx, 0, -my]} rotation={[0, ang, 0]}>
            <mesh position={[0, 6, 11]} rotation={[-.48, 0, 0]}><boxGeometry args={[len, .5, 25]} /><meshStandardMaterial map={e.seat} roughness={.9} /></mesh>
            <mesh position={[0, 15.5, 22]} rotation={[-.55, 0, 0]}><boxGeometry args={[len, .5, 18]} /><meshStandardMaterial map={e.seat} roughness={.9} /></mesh>
            <mesh position={[0, 11.2, 14]}><boxGeometry args={[len, 1.3, .4]} /><meshStandardMaterial color="#dfe5ea" roughness={.5} /></mesh>
            <mesh position={[0, 25, 19]} rotation={[.06, 0, 0]}><boxGeometry args={[len, .5, 34]} /><meshStandardMaterial color="#e8edf1" roughness={.4} /></mesh>
            <mesh position={[0, 12.5, 32]}><boxGeometry args={[len, 25, 1.5]} /><meshStandardMaterial color="#6f8496" roughness={.25} metalness={.3} /></mesh>
            {i % 2 === 0 && <mesh position={[0, 18, 24]}><boxGeometry args={[.6, 14, .6]} /><meshStandardMaterial color="#cfd6dc" /></mesh>}
          </group>);
      })}
      {track.poles.map((q) => <group key={q.u} position={[q.p[0], 0, -q.p[1]]}>{[0, 1, 2, 3].map((k) => <mesh key={k} position={[0, .45 + k * .8, 0]} castShadow><cylinderGeometry args={[.11, .11, .8, 12]} /><meshStandardMaterial color={k % 2 ? '#ffffff' : '#c62828'} roughness={.4} /></mesh>)}</group>)}
      {(() => {
        const a = new THREE.Vector3(g0.a[0], 0, -g0.a[1]), b = new THREE.Vector3(g0.b[0], 0, -g0.b[1]), m = a.clone().add(b).multiplyScalar(.5), ang = Math.atan2(-(b.z - a.z), b.x - a.x);
        return <group>
          <mesh position={[m.x, .04, m.z]} rotation={[0, ang, 0]}><boxGeometry args={[a.distanceTo(b), .02, .3]} /><meshBasicMaterial color="#f5f5f5" /></mesh>
          <mesh position={[a.x - e.ox * 1.2, 3, a.z + e.oy * 1.2]} castShadow><boxGeometry args={[.3, 6, .3]} /><meshStandardMaterial color="#d7401f" roughness={.4} /></mesh>
          <mesh position={[a.x - e.ox * 1.2, 6.6, a.z + e.oy * 1.2]} rotation={[Math.PI / 2, 0, ang + Math.PI / 2]} castShadow><cylinderGeometry args={[1, 1, .18, 32]} /><meshStandardMaterial color="#d9a93a" metalness={.5} roughness={.35} /></mesh>
        </group>;
      })()}
      {gate && gate.map((g, i) => (
        <group key={'g' + i} position={[g.x, 0, g.z]} rotation={[0, g.yaw + Math.PI / 2, 0]}>
          {[-.6, .6].map((s) => <mesh key={s} position={[s, 1.15, -.3]} castShadow><boxGeometry args={[.07, 2.3, 3]} /><meshStandardMaterial color="#2f6f57" roughness={.5} /></mesh>)}
          <mesh position={[0, 2.75, -.2]} castShadow><boxGeometry args={[1.22, .5, .9]} /><meshStandardMaterial color="#f2f4f3" roughness={.5} /></mesh>
        </group>))}
    </>
  );
};

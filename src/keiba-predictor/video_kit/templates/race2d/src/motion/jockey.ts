// 写実寄りの騎手・ゼッケン・毛色の仕上げ（2026-12-30）。horses.ts の rig の rider／cloth の中身を作り替える
// 向き：前が +Z・上が +Y。原点は鞍（poseRig が毎コマ背中の骨に合わせる）
import * as THREE from 'three';
import {WAKU} from '../race3d/logic';
import {HorseRig} from '../race3d/horses';

const SILK: [string, string][] = [['#c8102e', '#ffffff'], ['#0b3d91', '#f2c230'], ['#f2c230', '#111111'], ['#1f7a3d', '#ffffff'], ['#f4f4f0', '#c8102e'], ['#111111', '#f2c230'], ['#6b2fa0', '#ffffff'], ['#f08a24', '#0b3d91'], ['#e85d9a', '#111111'], ['#2aa9c9', '#ffffff'], ['#7a1f2b', '#f2c230'], ['#f4f4f0', '#0b3d91']];
const Y = new THREE.Vector3(0, 1, 0);
const std = (color: string, roughness = .7, map?: THREE.Texture) => new THREE.MeshStandardMaterial({color, roughness, map, envMapIntensity: .5});
const put = (g: THREE.Object3D, geo: THREE.BufferGeometry, m: THREE.Material, p: number[], s?: number[]) => { const o = new THREE.Mesh(geo, m); o.position.set(p[0], p[1], p[2]); if (s) o.scale.set(s[0], s[1], s[2]); o.castShadow = true; g.add(o); return o; };
// 2点を結ぶ手足
const limb = (g: THREE.Object3D, a: number[], b: number[], r: number, m: THREE.Material, r2 = r) => {
  const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), d = B.clone().sub(A), len = d.length();
  const o = new THREE.Mesh(new THREE.CylinderGeometry(r2, r, len, 14, 1), m); o.position.copy(A).add(B).multiplyScalar(.5); o.quaternion.setFromUnitVectors(Y, d.normalize()); o.castShadow = true; g.add(o);
  for (const [q, rr] of [[A, r], [B, r2]] as [THREE.Vector3, number][]) { const s = new THREE.Mesh(new THREE.SphereGeometry(rr, 12, 10), m); s.position.copy(q); s.castShadow = true; g.add(s); }
};
// 勝負服の柄（胴に巻く）
const silkTex = (u: number) => {
  const [a, b] = SILK[u % SILK.length], c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!; x.fillStyle = a; x.fillRect(0, 0, 256, 256); x.fillStyle = b;
  const k = (u * 7) % 5;
  if (k === 0) for (let i = 0; i < 4; i++) x.fillRect(0, 20 + i * 64, 256, 26);            // 輪
  else if (k === 1) for (let i = 0; i < 6; i++) x.fillRect(8 + i * 43, 0, 16, 256);        // 縦じま
  else if (k === 2) { x.fillRect(0, 96, 256, 64); }                                        // 太い帯
  else if (k === 3) for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { x.beginPath(); x.arc(32 + i * 64, 32 + j * 64, 15, 0, 7); x.fill(); }   // 水玉
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
};
const numTex = (no: number) => {
  const c = document.createElement('canvas'); c.width = 256; c.height = 192; const x = c.getContext('2d')!;
  x.fillStyle = '#16264d'; x.fillRect(0, 0, 256, 192); x.strokeStyle = '#d9b24a'; x.lineWidth = 6; x.strokeRect(6, 6, 244, 180);
  x.fillStyle = '#ffffff'; x.font = 'bold 132px Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(String(no), 128, 104);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
};
const empty = (g: THREE.Group) => { [...g.children].forEach((o) => { const m = o as THREE.Mesh; g.remove(o); if (m.isMesh) { m.geometry.dispose(); (Array.isArray(m.material) ? m.material : [m.material]).forEach((q) => q.dispose()); } }); };

export const dressRider = (r: HorseRig, umaban: number, waku: number) => {
  const g = r.rider; empty(g);
  const [c1, c2] = SILK[umaban % SILK.length], cap = (WAKU[waku] || ['#888'])[0];
  const body = std('#ffffff', .78, silkTex(umaban)), sleeve = std((umaban * 3) % 2 ? c2 : c1, .78), white = std('#f1f0ea', .8), boot = std('#141414', .35), skin = std('#d9a47c', .7), capM = std(cap, .4), dark = std('#1b1b1b', .3);
  // 胴：背中をほぼ水平に倒す。肩幅を出す
  const hip = [0, .40, -.20], sh = [0, .50, .28];
  const t = new THREE.Mesh(new THREE.CapsuleGeometry(.135, .34, 8, 18), body); t.position.set(0, .455, .05); t.quaternion.setFromUnitVectors(Y, new THREE.Vector3(0, sh[1] - hip[1], sh[2] - hip[2]).normalize()); t.scale.set(1.28, 1, .92); t.castShadow = true; g.add(t);
  put(g, new THREE.SphereGeometry(.15, 16, 12), white, [0, .385, -.2], [1.15, .9, 1.05]);          // 尻（白のズボン）
  // 頭：ヘルメット（枠の色）・つば・ゴーグル・あご
  put(g, new THREE.SphereGeometry(.118, 20, 16), capM, [0, .60, .43], [1, .95, 1.12]);
  put(g, new THREE.CylinderGeometry(.09, .1, .018, 18), capM, [0, .575, .555], [1, 1, .9]).rotation.x = .35;
  put(g, new THREE.SphereGeometry(.098, 16, 12), skin, [0, .555, .455]);
  put(g, new THREE.BoxGeometry(.19, .05, .06), dark, [0, .575, .525]).rotation.x = .3;
  put(g, new THREE.CylinderGeometry(.05, .055, .08, 12), skin, [0, .515, .36]).rotation.x = 1.0;   // 首
  for (const s of [1, -1]) {
    limb(g, [.175 * s, .485, .27], [.205 * s, .335, .36], .058, sleeve, .05);                      // 上腕
    limb(g, [.205 * s, .335, .36], [.085 * s, .285, .60], .05, sleeve, .042);                      // 前腕
    put(g, new THREE.SphereGeometry(.048, 12, 10), white, [.085 * s, .28, .63]);                   // 手袋
    limb(g, [.125 * s, .375, -.17], [.245 * s, .265, .17], .085, white, .068);                     // もも
    limb(g, [.245 * s, .265, .17], [.275 * s, .0, -.07], .062, boot, .05);                         // すね（長靴）
    put(g, new THREE.BoxGeometry(.075, .055, .2), boot, [.275 * s, -.045, -.01]).rotation.x = -.15;  // 足
    limb(g, [.2 * s, .2, .0], [.275 * s, -.03, -.02], .012, dark);                                 // あぶみの革
  }
  // 手綱：手から首の上へ
  limb(g, [.085, .28, .63], [.05, .3, 1.02], .009, dark); limb(g, [-.085, .28, .63], [-.05, .3, 1.02], .009, dark);
};
export const dressCloth = (r: HorseRig, umaban: number) => {
  const g = r.cloth; empty(g);
  const m = new THREE.MeshStandardMaterial({map: numTex(umaban), roughness: .9, side: THREE.DoubleSide}), navy = std('#16264d', .9);
  for (const s of [1, -1]) { const o = new THREE.Mesh(new THREE.PlaneGeometry(.5, .34), m); o.position.set(.285 * s, -.1, .0); o.rotation.set(0, s * Math.PI / 2, 0); o.rotateX(-.16 * s * s); g.add(o); }
  put(g, new THREE.CylinderGeometry(.285, .285, .5, 20, 1, true, -Math.PI * .36, Math.PI * .72), navy, [0, -.215, 0]).rotation.set(-Math.PI / 2, 0, 0);   // 背中をまたぐ布
  put(g, new THREE.BoxGeometry(.34, .07, .44), std('#2a1d14', .5), [0, .085, .0]);                 // 鞍
};
// 鹿毛・黒鹿毛・青鹿毛は脚先を黒く（点の高さで色を掛ける）。全頭で共有する形に1回だけ付ける
export const legPoints = (scene: THREE.Object3D) => {
  const all = new THREE.Box3(), ms: THREE.Mesh[] = [];
  scene.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; m.geometry.computeBoundingBox(); all.union(m.geometry.boundingBox!); ms.push(m); });
  const sz = new THREE.Vector3(); all.getSize(sz); const e = [sz.x, sz.y, sz.z], ax = [0, 1, 2].sort((a, b) => e[a] - e[b])[1], lo = all.min.getComponent(ax);   // 高さ＝3辺のまん中の長さの軸
  for (const m of ms) {
    const P = m.geometry.attributes.position, c = new Float32Array(P.count * 3);
    for (let i = 0; i < P.count; i++) { const f = (P.getComponent(i, ax) - lo) / e[ax], w = Math.max(0, Math.min(1, (f - .2) / .16)), v = .14 + .86 * w * w * (3 - 2 * w); c[i * 3] = c[i * 3 + 1] = c[i * 3 + 2] = v; }
    m.geometry.setAttribute('color', new THREE.BufferAttribute(c, 3));
  }
  return {size: e, axis: ax};
};

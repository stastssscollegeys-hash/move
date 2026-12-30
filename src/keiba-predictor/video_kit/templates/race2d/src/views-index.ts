// いろいろな視点の3Dシミュレーション（2026-12-17 朝日杯FSの見本）。既定の Race3DHQ とは別の入口
// 例: npx remotion render src/views-index.ts View out.mp4 --gl=angle --public-dir=<sim_A.json・sim_B.json・素材のフォルダ> --props={"shot":"lead"}
import {registerRoot} from 'remotion';
import {ViewsRoot} from './Race3DViews';
registerRoot(ViewsRoot);

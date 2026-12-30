// 「動く図」の形の本編（2026-12-30）。既定の Race3DHQ とは別の入口
// 例: npx remotion render src/motion-index.ts Motion out.mp4 --public-dir=<台本のフォルダ>/public --props=<台本のフォルダ>/public/props.json --concurrency=1
import {registerRoot} from 'remotion';
import {MotionRoot} from './motion/Root';
registerRoot(MotionRoot);

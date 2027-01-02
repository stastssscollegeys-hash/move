#!/usr/bin/env python3
"""本編の【何も出ていない時間】（白いカードだけ・背景だけ）を拾う（2026-12-30）

  python3 scripts/check/blank_check.py <本編.mp4> [--min 1.5]

画面の真ん中（カードが出る所）に字や絵の輪郭がほとんど無い時間が --min 秒より続いたら ⚠。終了コード 1
→ scripts/video/overlay_windows.py の windows で、馬の映像と短い一言を入れて埋める"""
import subprocess, sys
import numpy as np

f = sys.argv[1]; mn = float(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else 1.5
W, H, R = 640, 360, 5
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'fps={R},scale={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W)[:, 122:245, 40:590].astype(np.int16)  # 上の見出し・年の列と、下の吹き出しを外した所
e = ((np.abs(np.diff(v, axis=2))[:, :-1] > 45) | (np.abs(np.diff(v, axis=1))[:, :, :-1] > 45)).mean(axis=(1, 2)) * 100
if '--debug' in sys.argv: print([(round(i / R, 1), round(float(x), 2)) for i, x in enumerate(e)])
bad = []; st = None
for i, x in enumerate(list(e < .55) + [False]):
    if x and st is None: st = i
    elif not x and st is not None:
        if (i - st) / R >= mn: bad.append((st / R, i / R))
        st = None
for a, b in bad: print(f'⚠ {a:.1f}〜{b:.1f}秒（{b - a:.1f}秒）何も出ていません')
print(f'空白 {len(bad)}か所'); sys.exit(bool(bad))

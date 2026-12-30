# -*- coding: utf-8 -*-
"""cut_poses.py — 緑の背景に4体並べて描かせたキャラの絵を、背景を抜いて1体ずつに切る（「動く図」の形・2026-12-30）
使い方: python cut_poses.py <絵.png> <出力フォルダ> <頭の名前> <名前1,名前2,名前3,名前4>
  例: python cut_poses.py gen/ASU_POSES.png public asu point,shock,think,happy   → public/asu_point.png …
      python cut_poses.py gen/FAN_POSES.png public fan smile,shock,doubt,yes
体と体のあいだに緑のすき間が無いと数が合わずに止まる（描き直す）。
"""
import sys
import numpy as np
from PIL import Image
path, out, pre, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
d = g - np.maximum(r, b)                                   # 緑の強さ
a = np.clip(1 - (d - 40) / 60, 0, 1)
g2 = np.where(d > 0, np.minimum(g, np.maximum(r, b) + a * d * 0.15), g)   # ふちの緑かぶりを抜く
rgba = np.dstack([r, g2, b, a * 255]).astype(np.uint8)
full = Image.fromarray(rgba, "RGBA"); A = rgba[..., 3] > 40; cols = A.sum(0); h, w = A.shape
runs, s = [], None
for x in range(w):
    if cols[x] > 0 and s is None: s = x
    if cols[x] == 0 and s is not None: runs.append((s, x)); s = None
if s is not None: runs.append((s, w))
runs = [q for q in runs if q[1] - q[0] > 60]
assert len(runs) == len(names), f"{len(names)}体のはずが {len(runs)} に分かれた: {runs}"
for (x0, x1), n in zip(runs, names):
    rows = np.where(A[:, x0:x1].sum(1) > 0)[0]
    c = full.crop((max(0, x0 - 6), max(0, rows[0] - 6), min(w, x1 + 6), min(h, rows[-1] + 6)))
    c.save(f"{out}/{pre}_{n}.png"); print(pre, n, c.size)

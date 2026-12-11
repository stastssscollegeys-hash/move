# -*- coding: utf-8 -*-
"""生成画像を1枚のコンタクトシートに並べて目視する（他セッション混入・被写体違いの検出用）。
機械（md5・validate）では検出できないので、必ず目で見る。"""
import sys, pathlib, math
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass
from PIL import Image, ImageDraw

SRC = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[2])
COLS = int(sys.argv[3]) if len(sys.argv) > 3 else 4
CELL = 460
LABEL = 34

files = sorted([p for p in SRC.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
rows = math.ceil(len(files) / COLS)
sheet = Image.new("RGB", (COLS * CELL, rows * (CELL + LABEL)), (24, 24, 26))
d = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB")
    w, h = im.size
    ratio = w / h
    im.thumbnail((CELL - 12, CELL - 12))
    x = (i % COLS) * CELL
    y = (i // COLS) * (CELL + LABEL)
    sheet.paste(im, (x + (CELL - im.size[0]) // 2, y + (CELL - im.size[1]) // 2))
    d.text((x + 8, y + CELL + 8), f"{f.name}  {w}x{h}  {ratio:.2f}", fill=(235, 230, 220))
    print(f"{f.name:20s} {w}x{h}  ratio={ratio:.3f}")
sheet.save(OUT, quality=88)
print("->", OUT, sheet.size)

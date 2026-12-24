#!/usr/bin/env python
"""サムネイルの右上に、小さな札（例「馬券の検証編」）を重ねる（2026-12-23 採用）。

絵は作り直さず、できあがったサムネに札だけを足す。字は必ず合う（画像生成に書かせない）。
  python thumb_badge.py <in.png|jpg> <out.jpg> [--text 馬券の検証編] [--size 50]

- 札: 紺地・金の縁・白い外枠・黄色の極太文字。右上の角から少し内側
- --size は 1280x720 に直したときの字の高さ（px）。50 が採用した大きさ
  （34 は「もうちょい大きく・サムネの中で読めるように」と言われた）
- 出力は 1280x720 の JPG。作ったら幅336pxに縮めて、札の字が読めるか・帽子や文字に重なっていないかを目で見る
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFont

FONTS = [
    "C:/Windows/Fonts/BIZ-UDGothicB.ttc",
    "C:/Windows/Fonts/YuGothB.ttc",
    "C:/Windows/Fonts/meiryob.ttc",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--text", default="馬券の検証編")
    ap.add_argument("--size", type=int, default=50)
    a = ap.parse_args()

    im = Image.open(a.src).convert("RGB")
    # 先に 16:9・1280x720 に整える（はみ出しは中央で切る）
    w, h = im.size
    k = max(1280 / w, 720 / h)
    im = im.resize((round(w * k), round(h * k)), Image.LANCZOS)
    w, h = im.size
    im = im.crop(((w - 1280) // 2, (h - 720) // 2, (w - 1280) // 2 + 1280, (h - 720) // 2 + 720))

    fp = next(p for p in FONTS if os.path.exists(p))
    f = ImageFont.truetype(fp, a.size)
    d = ImageDraw.Draw(im)
    sw = 1
    b = d.textbbox((0, 0), a.text, font=f, stroke_width=sw)
    tw, th = b[2] - b[0], b[3] - b[1]
    px, py = round(a.size * 0.48), round(a.size * 0.26)
    x1 = 1280 - 20
    x0 = x1 - tw - 2 * px
    y0 = 14
    y1 = y0 + th + 2 * py
    r = (y1 - y0) // 2 - 10
    d.rounded_rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], radius=r + 4, fill=(255, 255, 255))
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=(16, 28, 84), outline=(255, 204, 0), width=5)
    d.text((x0 + px - b[0], y0 + py - b[1]), a.text, font=f, fill=(255, 232, 0),
           stroke_width=sw, stroke_fill=(255, 232, 0))
    im.save(a.out, quality=93)
    print("saved", a.out, "badge", (x0, y0, x1, y1))


if __name__ == "__main__":
    main()

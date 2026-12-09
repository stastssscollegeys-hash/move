# -*- coding: utf-8 -*-
"""ChatGPT が画像にはめ込んだ写真は、細部（看板の文字・ゼッケン）が描き直されることがある → 元の写真を同じ位置・同じ傾きで重ね直す。
特徴点の照合（SIFT）で、元の写真が画像のどこに写っているかを求め、その四角に元の写真を貼る。 python paste_photos.py [K01 …]
ChatGPT の出力は images_gpt/ に残す（やり直しは、そこから）。"""
import sys, json, shutil
from pathlib import Path
import numpy as np, cv2
H = Path(__file__).resolve().parent
USED = json.load(open(H / "_photos_used.json", encoding="utf-8")); USED["THUMB"] = ["eq_2023jc"]
rd = lambda p: cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)
for k in (sys.argv[1:] or [k for k, v in USED.items() if v]):
    src = H / "images_gpt" / f"{k}.png"
    if not src.exists():
        if not (H / "images" / f"{k}.png").exists(): continue
        shutil.copy(H / "images" / f"{k}.png", src)
    img = rd(src); out = img.copy(); sift = cv2.SIFT_create(6000)
    kb, db = sift.detectAndCompute(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), None)
    for ph in USED[k]:
        p0 = rd(H / "photos" / f"{ph}.jpg"); ka, da = sift.detectAndCompute(cv2.cvtColor(p0, cv2.COLOR_BGR2GRAY), None)
        good = [m for m, n in cv2.BFMatcher().knnMatch(da, db, k=2) if m.distance < 0.72 * n.distance]
        if len(good) < 25: print(k, ph, "照合できず", len(good)); continue
        M, mask = cv2.findHomography(np.float32([ka[m.queryIdx].pt for m in good]), np.float32([kb[m.trainIdx].pt for m in good]), cv2.RANSAC, 4.0)
        inl = int(mask.sum())
        if M is None or inl < 20: print(k, ph, "照合できず（一致", inl, "）"); continue
        # 画像の中で写真が見えている範囲＝一致した点の外接（元の写真の座標）を少し広げた四角だけ貼る（切り取られている場合に、はみ出さない）
        pts = np.float32([ka[m.queryIdx].pt for m, f in zip(good, mask.ravel()) if f])
        x0, y0 = pts.min(0); x1, y1 = pts.max(0); h, w = p0.shape[:2]
        padx, pady = (x1 - x0) * 0.04, (y1 - y0) * 0.04
        x0, y0, x1, y1 = max(0, x0 - padx), max(0, y0 - pady), min(w, x1 + padx), min(h, y1 + pady)
        m0 = np.zeros((h, w), np.uint8); cv2.rectangle(m0, (int(x0), int(y0)), (int(x1), int(y1)), 255, -1)
        size = (img.shape[1], img.shape[0])
        wp = cv2.warpPerspective(p0, M, size, flags=cv2.INTER_AREA); wm = cv2.warpPerspective(m0, M, size)
        wm = cv2.GaussianBlur(cv2.erode(wm, np.ones((5, 5), np.uint8)), (7, 7), 0).astype(np.float32)[..., None] / 255
        out = (out * (1 - wm) + wp * wm).astype(np.uint8)
        print(k, ph, "一致", inl, "点 ／ 元の写真の", f"x {x0/w:.0%}〜{x1/w:.0%}・y {y0/h:.0%}〜{y1/h:.0%}", "を貼った")
    cv2.imencode(".png", out)[1].tofile(str(H / "images" / f"{k}.png"))

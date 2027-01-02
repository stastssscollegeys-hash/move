# -*- coding: utf-8 -*-
"""render.py: 章の動画を約50秒ぶん（1500コマ）ずつ音なしで書き出し、最後につなぐ（1回を10分以内に収めるため。声は finish.py が入れる）
  python ep01/render.py c        → 章c の、まだ無い部分を1つだけ書き出す（全部そろったらつないで out/ep01_c.mp4）
  python ep01/render.py c --redo → 章c を最初から作り直す"""
import json, os, subprocess, sys, glob
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
tag = sys.argv[1]; N = 1500
frames = json.load(open(f"ep01/public/timeline_{tag}.json", encoding="utf-8"))["frames"]
os.makedirs("out/parts", exist_ok=True)
if "--redo" in sys.argv:
    for p in glob.glob(f"out/parts/{tag}_*.mp4") + [f"out/ep01_{tag}.mp4"]:
        if os.path.exists(p): os.remove(p)
if os.path.exists(f"out/ep01_{tag}.mp4"): print("もうある", f"out/ep01_{tag}.mp4", "（作り直すなら --redo）"); sys.exit(0)
parts = [(a, min(a + N, frames) - 1) for a in range(0, frames, N)]
for k, (a, b) in enumerate(parts):
    p = f"out/parts/{tag}_{k}.mp4"
    if os.path.exists(p): continue
    tmp = p + ".tmp.mp4"
    r = subprocess.run(f"npx remotion render src/ep01{tag}.tsx Ep01{tag.upper()} {tmp} --public-dir=ep01/public --frames={a}-{b} --muted --concurrency=2 --crf=23 --log=error", shell=True)
    if r.returncode or not os.path.exists(tmp): print("失敗", p); sys.exit(1)
    os.replace(tmp, p); print("できた", p, f"（{k + 1}/{len(parts)}）")
    if k < len(parts) - 1: sys.exit(0)
open("out/parts/_l.txt", "w").write("".join(f"file '{tag}_{k}.mp4'\n" for k in range(len(parts))))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "out/parts/_l.txt", "-c", "copy", f"out/ep01_{tag}.mp4"], check=True)
for k in range(len(parts)): os.remove(f"out/parts/{tag}_{k}.mp4")
os.remove("out/parts/_l.txt"); print("完成", f"out/ep01_{tag}.mp4")

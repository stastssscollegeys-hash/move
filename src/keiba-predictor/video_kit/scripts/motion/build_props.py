# -*- coding: utf-8 -*-
"""build_props.py — 「動く図」の形の動画（templates/race2d/src/motion）に渡す時刻表を作る（2026-12-30）
台本（scenes に view・step・cues・pose がある）と audio/ の声から、
  public/voice.wav（声を1本につないだもの）と public/props.json（せりふ・画面の切り替え・step の時刻・声の大きさ）を書く。
使い方: python scripts/motion/build_props.py <script.json> [--viewdata viewdata.json] [--bgm 曲.mp3] [--fps 30]
書き出し: cd templates/race2d && npx remotion render src/motion-index.ts Motion <out.mp4> --public-dir=<台本のフォルダ>/public --props=<台本のフォルダ>/public/props.json --concurrency=1
"""
import argparse, json, shutil, sys, wave
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--viewdata", default=""); ap.add_argument("--bgm", default="")
ap.add_argument("--fps", type=int, default=30); ap.add_argument("--head", type=float, default=0.35); ap.add_argument("--tail", type=float, default=1.2)
a = ap.parse_args()
sp = Path(a.script).resolve(); base = sp.parent; tag = sp.name.replace("script_", "").replace(".json", "")
S = json.load(open(sp, encoding="utf-8")); pub = base / "public"; pub.mkdir(exist_ok=True)
FPS = a.fps; SR = None; parts = []; t = a.head; lines = []
for s in S["scenes"]:
    w = wave.open(str(base / "audio" / f"{tag}_{s['id']:02d}.wav")); sr = w.getframerate(); assert w.getnchannels() == 1 and w.getsampwidth() == 2
    SR = SR or sr; assert sr == SR
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16); d = len(x) / SR
    lines.append({"id": s["id"], "speaker": s["speaker"], "text": s["subtitle"][0] if len(s["subtitle"]) == 1 else "".join(s["subtitle"]),
                  "from": round(t * FPS), "to": round((t + d) * FPS), "view": s["view"], "step": s.get("step", 0), "cues": s.get("cues", []), "pose": s.get("pose", {})})
    parts.append((t, x)); t += d + float(s.get("pause") or 0.4)
total = t + a.tail; N = int(total * SR) + 1
mix = np.zeros(N, dtype=np.int16)
for t0, x in parts:
    i = int(t0 * SR); mix[i:i + len(x)] = x
w = wave.open(str(pub / "voice.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(mix.tobytes()); w.close()
frames = int(round(total * FPS))
# 声の大きさ（1コマごと・0〜1）＝話している側の絵を弾ませる
hop = SR // FPS; amp = []
for k in range(frames):
    seg = mix[k * hop:(k + 1) * hop].astype(np.float32)
    amp.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
mx = np.percentile(amp, 98) or 1.0; amp = [round(min(1.0, v / mx), 2) for v in amp]
# 画面のまとまり（同じ view が続くあいだ）と、step が進む時刻
segs = []
for ln in lines:
    if not segs or segs[-1]["view"] != ln["view"]:
        segs.append({"view": ln["view"], "from": max(0, ln["from"] - 6), "steps": []})
    st = segs[-1]["steps"]; k = ln["step"]; st.append([k, ln["from"]])
    for c in ln["cues"]:
        k += 1; st.append([k, round(ln["from"] + (ln["to"] - ln["from"]) * c)])
for i, sg in enumerate(segs): sg["to"] = segs[i + 1]["from"] if i + 1 < len(segs) else frames
segs[0]["from"] = 0
id2from = {ln["id"]: ln["from"] for ln in lines}
chap = sorted(([max(0, id2from[int(k)] - 6), v] for k, v in S.get("chapter_at", {}).items()))
P = {"fps": FPS, "frames": frames, "w": 1920, "h": 1080, "chapters": S.get("chapters", []), "chapterAt": chap, "lines": lines, "segs": segs, "amp": amp,
     "data": json.load(open(a.viewdata, encoding="utf-8")) if a.viewdata else {}, "bgm": ""}
if a.bgm:
    shutil.copyfile(a.bgm, pub / "bgm.mp3"); P["bgm"] = "bgm.mp3"
json.dump(P, open(pub / "props.json", "w", encoding="utf-8"), ensure_ascii=False)
print(f"{frames}コマ（{total:.1f}秒）・せりふ{len(lines)}・画面{len(segs)} → {pub / 'props.json'}")
for sg in segs: print(f"  {sg['from']/FPS:6.1f}s {sg['view']:8s} steps {[(k, round(f/FPS,1)) for k,f in sg['steps']]}")

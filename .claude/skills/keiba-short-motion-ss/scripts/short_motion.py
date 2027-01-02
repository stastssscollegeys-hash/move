# -*- coding: utf-8 -*-
"""short_motion.py（2027-01-01）: 縦のショート「図が主役の形」の時刻表を作って書き出す。
画面の部品は src/keiba-predictor/video_kit/templates/race2d/src/motion/ShortFocus.tsx（これまでの縦の動くショートの骨組み＋調べた動き）。
調べた内容: docs/keiba_video_reference/リサーチ_ショートの傾向_20270101.md

使い方: python short_motion.py <spec.json> [--props]     （--props＝時刻表だけ作る。書き出しは前面で1〜3分）
        python short_motion.py <spec.json> --still 120    （120コマ目の止め絵を _still/ に）
spec.json:
 {"out": "xx_short.mp4", "assets": "<本編の motion_xx/public>（アスメシくん・聞き役・書体・背景）", "bgm": "bgm.mp3（assets の中の名前）",
  "short": {"t1": "小さい行", "t2": "大きい行（9字くらいまで）", "note": "※データの出どころ", "bandColor": "#2F7FD6", "bandColor2": "#174E96", "bg": "BG_kt.jpg",
            "end": {"l1": "1を超える馬の", "l2": "<r>見つけ方</r>は？", "btn": "答えは本編で", "sub": "チャンネル登録・高評価もお願いします"}},
  "views": {"pA": {"items": [ … ]}},        … 図の部品。種類は下
  "scenes": [{"wav": "声.wav", "speaker": "asumeshi"|"fan", "view": "pA", "step": 0, "cues": [0.5], "phr": ["短い句", "短い句"], "pose": {"asumeshi": "point", "fan": "smile"},
              "t2": "ここから大きい行を替える（任意）", "pause": 0.12, "end": true（最後の場面＝終わりのカード）}]}
 step と cues: その場面の頭で step になり、cues の割合の所で1つずつ進む。部品は "s" の step になった時に出る。
 部品: label（t）／burst（t・color・size）／num（cap・to・unit・dp・color・c=丸で囲む step）／bars（max・rows[{cap,v,color,s,big}]）／stamp（t）／react（t・side）
      ／q（cap・ans・s2=めくる step）／swap（no・yes・s2）／formula（toks[{t,s,op,color,wide}]）／duo（cards[{cap,val,dir,s}]）
"""
import json, os, re, shutil, subprocess, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
FPS = 30; SR = 48000
R2D = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../../src/keiba-predictor/video_kit/templates/race2d"))
wd = lambda t: sum(0.55 if ord(c) < 0x2E80 else 1.0 for c in re.sub(r"</?[yr]>", "", t)) + 0.8

def wav_read(p):
    t = p + "._48k.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-af", "loudnorm=I=-15:TP=-2:LRA=11", "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", t], check=True)
    with wave.open(t) as w: a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).copy()
    os.remove(t); return a

def main():
    sp = os.path.abspath(sys.argv[1]); S = json.load(open(sp, encoding="utf-8")); base = os.path.dirname(sp); pub = os.path.join(base, "public")
    if not os.path.exists(pub): shutil.copytree(S["assets"], pub, ignore=shutil.ignore_patterns("props.json", "voice.wav", "ref_*", "ending_*"))
    t = 0.12; parts = []; lines = []; segs = []; t2s = [{"from": 0, "t": S["short"]["t2"]}]; end_from = None
    for s in S["scenes"]:
        x = wav_read(s["wav"]); d = len(x) / SR; a, b = round(t * FPS), round((t + d) * FPS)
        ws = [wd(q) for q in s["phr"]]; tot = sum(ws); acc = 0; phr = []
        for q, w in zip(s["phr"], ws):
            phr.append({"t": q, "from": round(a + (b - a) * acc / tot), "to": round(a + (b - a) * (acc + w) / tot)}); acc += w
        lines.append({"speaker": s["speaker"], "from": a, "to": b, "phr": phr, "pose": s.get("pose", {})})
        if s.get("t2"): t2s.append({"from": max(0, a - 3), "t": s["t2"]})
        if s.get("end"): end_from = max(0, a - 4)
        else:
            if not segs or segs[-1]["view"] != s["view"]: segs.append({"view": s["view"], "from": max(0, a - 4), "steps": []})
            k = s.get("step", 0); st = segs[-1]["steps"]; st.append([k, a])
            for c in s.get("cues", []): k += 1; st.append([k, round(a + (b - a) * c)])
        parts.append((t, x)); t += d + float(s.get("pause", 0.12))
    total = t + (1.6 if end_from is not None else 0.5); frames = round(total * FPS)
    for i, sg in enumerate(segs): sg["to"] = segs[i + 1]["from"] if i + 1 < len(segs) else frames
    segs[0]["from"] = 0
    mix = np.zeros(int(total * SR) + 1, dtype=np.int16)
    for t0, x in parts: i = int(t0 * SR); mix[i:i + len(x)] = x
    with wave.open(os.path.join(pub, "voice.wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(mix.tobytes())
    hop = SR // FPS; amp = [float(np.sqrt((mix[k * hop:(k + 1) * hop].astype(np.float32) ** 2).mean())) for k in range(frames)]
    mx = np.percentile(amp, 98) or 1.0; amp = [round(min(1.0, v / mx), 2) for v in amp]
    sh = dict(S["short"]); sh["t2s"] = t2s; sh["endFrom"] = end_from if end_from is not None else 10 ** 9; sh.setdefault("end", {"l1": "", "l2": "", "btn": "答えは本編で", "sub": ""})
    P = {"fps": FPS, "frames": frames, "w": 1080, "h": 1920, "lines": lines, "segs": segs, "amp": amp, "data": S["views"], "bgm": S.get("bgm", ""), "short": sh}
    pj = os.path.join(pub, "props.json"); json.dump(P, open(pj, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{frames}コマ（{total:.1f}秒）・せりふ{len(lines)}・画面{len(segs)}")
    for sg in segs: print(f"  {sg['from'] / FPS:5.1f}s {sg['view']:6s} steps {[(k, round(f / FPS, 1)) for k, f in sg['steps']]}")
    # 何も動かない時間（部品が出る・句が替わる・画面が替わる、のどれも無い）を測る
    ev = sorted({f for sg in segs for _, f in sg["steps"]} | {q["from"] for l in lines for q in l["phr"]} | {x["from"] for x in t2s})
    gaps = [(a / FPS, (b - a) / FPS) for a, b in zip(ev, ev[1:]) if b - a > 2.0 * FPS]
    print("  動きの間が2秒をこえる所:", [f"{a:.1f}s〜（{g:.1f}秒）" for a, g in gaps] or "なし")
    if "--props" in sys.argv: return
    rc = os.path.join(R2D, "node_modules", "@remotion", "cli", "remotion-cli.js"); cmd0 = ["node", rc]
    if "--still" in sys.argv:
        os.makedirs(os.path.join(base, "_still"), exist_ok=True)
        for n in sys.argv[sys.argv.index("--still") + 1:]:
            o = os.path.join(base, "_still", f"f{int(n):04d}.jpg")
            subprocess.run(cmd0 + ["still", "src/motion-index.ts", "ShortFocus", o, f"--frame={n}", "--image-format=jpeg", "--scale=0.5", f"--public-dir={pub}", f"--props={pj}", "--log=error"], cwd=R2D, check=True); print("止め絵", o)
        return
    out = os.path.join(base, S["out"])
    subprocess.run(cmd0 + ["render", "src/motion-index.ts", "ShortFocus", out, f"--public-dir={pub}", f"--props={pj}", "--concurrency=2", "--crf=18", "--log=error"], cwd=R2D, check=True)
    print("できました", out)

if __name__ == "__main__": main()

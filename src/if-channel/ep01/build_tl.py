# 行ごとの声の前後の無音を削ってつなぎ、public/voice_<tag>.wav と public/timeline_<tag>.json（行ごとの開始・終了のコマ）を作る
#   python build_tl.py <tag> [行番号=間の秒 ...]   例: python build_tl.py b 9=0.9 25=1.2   （台本の "gaps": {"9": 0.9} にも書ける）
# 声を探す順:
#   1. cv_map.json にある行 → _raw/cv_NN.wav をつなぐ（語りの前置き＋キャラの声。make_cv.py 参照）。timeline に "q"＝キャラの声が始まるコマ
#   2. _raw/<tag>_NN.wav（まとめ読みを split_chunks.py で切ったもの）
#   3. audio/<tag>_NN.wav（1行ずつ作ったもの）
#   どれも無い行は、字数から見積もった長さの無音（画面の確認用）
import json, wave, array, sys, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
tag = sys.argv[1]
s = json.load(open(f"script_{tag}.json", encoding="utf-8"))
GAP = {int(k): float(v) for k, v in s.get("gaps", {}).items()}
GAP.update({int(a.split("=")[0]): float(a.split("=")[1]) for a in sys.argv[2:]})
CV = json.load(open("cv_map.json", encoding="utf-8")).get(tag, {}) if os.path.exists("cv_map.json") else {}
FPS, SR = 30, 24000

def load(fn):
    w = wave.open(fn); assert w.getframerate() == SR and w.getnchannels() == 1, fn
    a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
    i = 0
    while i < len(a) and abs(a[i]) < 300: i += 1
    j = len(a)
    while j > i and abs(a[j - 1]) < 300: j -= 1
    return a[max(0, i - 480):min(len(a), j + 720)]

out = array.array("h"); tl = []; t = 0.4; out.extend([0] * int(SR * t))
last = s["scenes"][-1]["id"]
for sc in s["scenes"]:
    lid, text = sc["id"], sc["narration"]
    a, q, ph = None, None, False
    parts = ["_raw/cv_%02d.wav" % n for n in CV.get(str(lid), [])]
    if parts and all(os.path.exists(p) for p in parts):
        a = array.array("h")
        for k, p in enumerate(parts):
            if k: a.extend([0] * int(SR * 0.22)); q = round((t + len(a) / SR) * FPS)
            a.extend(load(p))
        if len(parts) == 1: q = round(t * FPS)
    else:
        for fn in ("_raw/%s_%02d.wav" % (tag, lid), "audio/%s_%02d.wav" % (tag, lid)):
            if os.path.exists(fn): a = load(fn); break
    if a is None:
        a = array.array("h", [0] * int(SR * max(1.0, len(text) / 4.8))); ph = True
    d = len(a) / SR
    g = GAP.get(lid, 1.0 if lid == last else (0.55 if lid + 1 in s.get("chapters", []) else 0.3))
    e = {"id": lid, "text": text, "start": round(t * FPS), "end": round((t + d) * FPS), "cps": round(len(text) / d, 1)}
    if q is not None: e["q"] = q
    if ph: e["placeholder"] = True
    if parts and q is None: e["cv_missing"] = True
    tl.append(e)
    out.extend(a); out.extend([0] * int(SR * g)); t += d + g
ww = wave.open(f"public/voice_{tag}.wav", "wb"); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(SR); ww.writeframes(out.tobytes()); ww.close()
json.dump({"frames": round(t * FPS) + 6, "lines": tl}, open(f"public/timeline_{tag}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(tag, "total", round(t, 1), "s", "／声がまだ無い行:", sum(1 for x in tl if x.get("placeholder")), "／キャラの声がまだの行:", sum(1 for x in tl if x.get("cv_missing")))
for x in tl:
    flag = " ★速い" if x["cps"] > 7.5 else (" ★遅い" if x["cps"] < 2.8 else "")
    print(x["id"], x["start"], x["end"], x["cps"], x["text"][:22] + flag)

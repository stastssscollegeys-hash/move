# -*- coding: utf-8 -*-
"""make_cv.py: 主要キャラ（あなた・おかみさん）のせりふを、語りとは別の声で作るための台本 script_cv.json を作る。
・WHO に「章の記号+行番号: 話し手」を書く。行が丸ごとせりふならその行全体、
  「あなたは言います。「…」」の形なら、最初の「 より前を語り、かぎかっこの中をキャラの声にする。
・小さな役（銀行員・テレビなど）はここに書かない＝語りが読み分ける。
出力: script_cv.json（tts_chunks.js が話し手ごとにまとめて読む）と cv_map.json（どの行がどの部品でできているか。build_tl.py が使う）
使い方: python make_cv.py → node tts_chunks.js script_cv.json --byimage=0 → python split_chunks.py script_cv.json → python build_tl.py <章>"""
import json, os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
WHO = {
    "a14": "okami", "a21": "okami", "b9": "you", "b10": "okami", "b24": "okami", "c11": "okami",
    "d4": "you", "d14": "okami", "d15": "you", "e13": "okami", "f13": "okami", "f14": "you",
    "g13": "okami", "g14": "you", "g15": "okami", "g16": "you", "h5": "you", "i5": "okami", "i15": "okami",
}
nar = json.load(open("script_a.json", encoding="utf-8"))["speakers"]["narrator"]
speakers = {
    "narrator": nar,
    "you": {"voice": "Achird", "style": "25歳のごく普通の男性。少し頼りなく、人がよい。調子に乗りやすい。アニメの登場人物のせりふとして、気持ちをのせて自然に話す。大げさにしすぎない"},
    "okami": {"voice": "Gacrux", "style": "下町の定食屋を一人で切り盛りする50代のおかみさん。さばさばして、ぶっきらぼうだが情がある。低めの落ち着いた声で、短く言い切る。アニメの登場人物のせりふとして自然に話す"},
}
scenes, cmap, n = [], {}, 0
for key, who in WHO.items():
    tag, lid = key[0], int(key[1:])
    text = next(x["narration"] for x in json.load(open(f"script_{tag}.json", encoding="utf-8"))["scenes"] if x["id"] == lid)
    i = text.find("「")
    parts = [(who, text.strip("「」"))] if i <= 0 else [("narrator", text[:i]), (who, text[i:].strip("「」"))]
    ids = []
    for sp, t in parts:
        n += 1; ids.append(n)
        scenes.append({"id": n, "speaker": sp, "narration": t, "image": "x"})
    cmap.setdefault(tag, {})[str(lid)] = ids
json.dump({"speakers": speakers, "scenes": scenes}, open("script_cv.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(cmap, open("cv_map.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for s in scenes: print(s["id"], s["speaker"], s["narration"])

# -*- coding: utf-8 -*-
"""【見本】レースの作業フォルダに写して、NAMES（馬番順）・waku・SC（ラップと脚質の有利不利）・race を書き換えて使う
朝日杯FS 3Dシミュレーションの見本（2026-12-17）: 2通りの展開の位置データを作る
馬番・枠は仮（枠順発表前・五十音順）。着順は見本用の簡単な計算＝独自指数の差＋脚質の有利不利。予想の印ではない"""
import json, subprocess, sys
from pathlib import Path
W = Path(__file__).resolve().parent
KIT = Path("C:/Users/User/dev/move/src/keiba-predictor/video_kit/scripts/race2d")
NAMES = "イッペイ カレンハウ サトノハクマイ シェフザーデ ティフォシ ディープリメンバー トウシンマジック ニシノフランケン ブラッドバローズ ブルージェイ ブレイクソロ ホウキフジ ボーデコール ラスゲアード レゾルーティオ レッチュベルク レッドレヴェリー ロンドンガーズ".split()
S = {h["name"]: h for h in json.loads((W.parent / "research/score_afs.json").read_text(encoding="utf-8"))}
waku = lambda u: (u + 1) // 2 if u <= 12 else (7 if u <= 15 else 8)
def style(pr): return 1 if pr < .115 else 2 if pr < .30 else 3 if pr < .60 else 4
SC = {
  # 展開A: ブラッドバローズが楽に逃げる（前半ゆっくり） / 展開B: 先行争いで前半が速い。ラップはどちらも見本用の仮
  "A": dict(laps=[12.5, 11.2, 11.8, 12.2, 11.9, 11.3, 10.9, 11.6], pen={1: 0.0, 2: .10, 3: .30, 4: .55}, duel=False),
  "B": dict(laps=[12.2, 10.6, 11.2, 11.6, 11.7, 11.6, 11.7, 12.2], pen={1: .65, 2: .28, 3: 0.0, 4: .10}, duel=True),
}
for k, c in SC.items():
    hs = []
    for i, n in enumerate(NAMES, 1):
        s = S[n]; st = style(s["pr"])
        if c["duel"] and n in ("レゾルーティオ", "ラスゲアード"): st = 1
        hs.append(dict(umaban=i, waku=waku(i), name=n, style=st, mark=None, _t=(70 - s["score"]) * .045 + c["pen"][st]))
    # 道中の並び＝近走の4コーナーの位置（頭数に対する割合）の順。馬番順にすると中団の馬が後ろへ行ってしまう
    LEN, laps = 2.4, c["laps"]; T, L3 = sum(laps), sum(laps[-3:]); v = 200 / (T / len(laps))
    g = 0.0; prev = None
    for k2, h in enumerate(sorted(hs, key=lambda h: (h["style"], S[h["name"]]["pr"]))):
        if k2: g += LEN * (0.8 if h["style"] == prev else 1.6)
        prev = h["style"]; h["g6"] = g * .8 / v; h["pos"] = k2 + 1
    o = sorted(hs, key=lambda h: h["_t"]); gF = 0.0; order = [h["umaban"] for h in o]
    for r, h in enumerate(o):
        if r: gF += max(.03, h["_t"] - o[r - 1]["_t"])
        h.update(finish=r + 1, time=round(T + gF, 2), last3f=round(L3 + gF - h["g6"], 2), corners={"1c": None, "2c": None, "3c": h["pos"], "4c": h["pos"]})
    print(k, [(h["name"], h["pos"], h["last3f"]) for h in o][:8])
    for h in hs:
        for q in ("_t", "g6", "pos"): h.pop(q)
    race = dict(name="朝日杯FS", date="2026-12-20", venue="阪神", surface="芝", distance=1600, course="阪神_芝外", laps=laps, runners=18)
    f = W / "data" / f"pred_{k}.json"
    f.write_text(json.dumps(dict(source="sim", mode="prediction", race=race, horses=hs, prediction=dict(order=order[:5])), ensure_ascii=False), encoding="utf-8")
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True)
    out = W / "public" / f"sim_{k}.json"
    # ゲート1枠の幅を 1.45→1.2m に（阪神の18頭で外の馬が外ラチを越えるため）。元の道具は変えず、写しを使う
    src = (KIT / "build_frames.py").read_text(encoding="utf-8"); assert src.count("GATE = 1.45 / LANE") == 1
    src = src.replace("GATE = 1.45 / LANE", "GATE = 1.2 / LANE").replace("Path(__file__).resolve().parent", f"Path({str(KIT)!r})")
    nb = W / "data" / "build_frames_narrow.py"; nb.write_text(src, encoding="utf-8")
    run(nb, W / "data" / f"pred_{k}.json", out, "--w", 1920, "--h", 1080, "--fast", 1, "--slow", 1, "--final", 1)
    d = json.loads(out.read_text(encoding="utf-8"))
    for h in d["horses"]: h["coat"] = S[h["name"]]["coat"]
    out.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    ph = {}
    for i, fr in enumerate(d["frame"]): ph.setdefault(fr["phase"], (round(i / 30 - 1, 1), fr["rem"]))
    print(k, len(d["frame"]), ph, "着順", [NAMES[u - 1] for u in order[:6]])

#!/usr/bin/env python3
"""「〇〇だけ買い続けたら」シリーズの数え方（アスメシ競馬・大林さんのシリーズ・2026-12-18）
対象: 1996-01〜データの最後 の JRA（venue_code 01〜10・障害も含む）。単勝・複勝は1点100円。
取消・除外（確定着順なし・人気なし）は数えない。
 ① 騎手ごと（騎乗1000回以上）: 勝率・単勝/複勝の回収率・1万円ずつ買ったときの収支
    ＋ 一番大きい当たり1回を外した単勝の回収率（大当たり1回に支えられていないかを見る）
 ② 注目の騎手の年ごと（JOCKEYS に名前の一部を書く）
 ③ G1（grade_cd A）だけ: 人気ごと・全頭・1番人気単勝の年ごと・1-2-3番人気の3連単1点
使い方: OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_dake.py
出力: results_dake.json
"""
import json, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない
JOCKEYS = ["ルメール", "川田", "武豊", "戸崎", "デムーロ"]
JRA = {f"{i:02d}" for i in range(1, 11)}

races = {}
for l in open(f"{D}/races.jsonl"):
    d = json.loads(l)
    if d["venue_code"] in JRA and d["race_id"][:4] >= "1996":
        races[d["race_id"]] = (d["grade_cd"], d["race_name"])


def parse(s):
    m = {}
    for x in (s or "").split("|"):
        p = x.split(":")
        if len(p) >= 2 and p[0].strip("0") and p[1].strip("0"):
            m[p[0]] = m.get(p[0], 0) + int(p[1])
    return m


pay = {}
for l in open(f"{D}/payoffs.jsonl"):
    d = json.loads(l)
    if d["race_id"] in races:
        pay[d["race_id"]] = (parse(d.get("tansho")), parse(d.get("fukusho")), parse(d.get("sanrentan")))

J = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0])  # n, 勝, 単勝払戻, 3着内, 複勝払戻, 最大の単勝払戻
JY = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))
JN = {}
G1 = collections.defaultdict(list)
for l in open(f"{D}/horses.jsonl"):
    rid = l[13:29]
    if rid not in races or rid not in pay:
        continue
    h = json.loads(l)
    j = h["kakutei_jyuni"]
    if j in ("00", "", None) or not (h["ninki"] or "").strip("0"):
        continue
    tan, fuku, _ = pay[rid]
    ub = h["umaban"]
    t = tan.get(ub, 0) if j == "01" else 0
    f = fuku.get(ub, 0)
    k = h["kisyu_cd"]
    JN[k] = (h["kisyu"] or "").replace("　", "")
    a = J[k]; a[0] += 1; a[1] += j == "01"; a[2] += t; a[3] += int(j) <= 3; a[4] += f; a[5] = max(a[5], t)
    y = JY[k][rid[:4]]; y[0] += 1; y[1] += j == "01"; y[2] += t; y[3] += f
    if races[rid][0] == "A":
        G1[rid].append((int(h["ninki"]), ub, int(j), t, f))

res = {"jockeys": [], "jockey_years": {}, "g1": {}}
for k, a in J.items():
    if a[0] >= 1000:
        res["jockeys"].append({"name": JN[k], "n": a[0], "勝率%": round(a[1] / a[0] * 100, 1),
                               "単勝回収%": round(a[2] / a[0], 1), "大当たり1回を外すと%": round((a[2] - a[5]) / a[0], 1),
                               "複勝回収%": round(a[4] / a[0], 1), "1万円ずつの単勝収支": round((a[2] / 100 - a[0]) * 10000)})
res["jockeys"].sort(key=lambda x: -x["n"])
for k in JY:
    if any(s in JN[k] for s in JOCKEYS):
        res["jockey_years"][JN[k]] = {y: {"n": a[0], "勝": a[1], "単勝回収%": round(a[2] / a[0], 1), "複勝回収%": round(a[3] / a[0], 1)}
                                      for y, a in sorted(JY[k].items())}

byN = collections.defaultdict(lambda: [0, 0, 0, 0])
byY = collections.defaultdict(lambda: [0, 0])
tri = [0, 0, 0]
for rid, hs in G1.items():
    for nk, ub, j, t, f in hs:
        a = byN[min(nk, 10)]; a[0] += 1; a[1] += j == 1; a[2] += t; a[3] += f
        if nk == 1:
            byY[rid[:4]][0] += 1; byY[rid[:4]][1] += t
    top = {nk: ub for nk, ub, *_ in hs}
    if all(i in top for i in (1, 2, 3)):
        r = pay[rid][2].get(top[1] + top[2] + top[3], 0)
        tri[0] += 1; tri[1] += r > 0; tri[2] += r
allN = [sum(a[i] for a in byN.values()) for i in range(4)]
res["g1"] = {
    "レース数": len(G1),
    "人気ごと": {("10番人気以下" if n == 10 else f"{n}番人気"): {"n": a[0], "勝率%": round(a[1] / a[0] * 100, 1), "単勝回収%": round(a[2] / a[0], 1), "複勝回収%": round(a[3] / a[0], 1)} for n, a in sorted(byN.items())},
    "全頭": {"n": allN[0], "単勝回収%": round(allN[2] / allN[0], 1), "複勝回収%": round(allN[3] / allN[0], 1)},
    "1番人気の単勝_年ごと": {y: {"n": a[0], "単勝回収%": round(a[1] / a[0], 1)} for y, a in sorted(byY.items())},
    "3連単_1-2-3番人気の1点": {"n": tri[0], "当たり": tri[1], "回収%": round(tri[2] / tri[0], 1)},
}
json.dump(res, open(os.path.join(OUT, "results_dake.json"), "w"), ensure_ascii=False, indent=1)
print("JRAのレース", len(races), "G1", len(G1), "→", os.path.join(OUT, "results_dake.json"))

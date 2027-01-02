#!/usr/bin/env python3
"""危ないサインの数ごとに、1番人気の3着内率と、そのときの買い方（2番人気の複勝・2〜4番人気の馬連ボックス・1番人気からの流し）を数える。
サイン＝①6歳以上 ②3勝クラス・オープン・重賞 ③半年以上の休み明け ④芝ダ替わり ⑤前走6着以下（analyze_fav.py と同じ決め方）。出力 results_signs.json"""
import json, collections, os, datetime as dt
from itertools import combinations
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "analyze_fav.py")).read().split("CLS = ")[0])
um = {}
for l in open(f"{D}/payoffs.jsonl"):
    d = json.loads(l)
    if d["race_id"] in races and d.get("umaren"):
        m = {}
        for x in d["umaren"].split("|"):
            p = x.split(":")
            if len(p) >= 2 and p[0].strip("0") and p[1].strip("0"):
                a, b = int(p[0][:2]), int(p[0][2:4]); m[(min(a, b), max(a, b))] = int(p[1])
        if len(m) == 1:
            um[d["race_id"]] = m
def date(r):
    x = races[r]; return dt.date(int(x["year"]), int(x["month"]), int(x["day"]))
A = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
def add(k, per, cost, ret):
    for p in ("全体", per):
        a = A[k][p]; a[0] += cost; a[1] += ret
T = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
for rid in sorted(races):
    if rid[:4] < "2016" or rid not in pay or rid not in um:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    if len(hs) < 8:
        continue
    byn = {int(h["ninki"]): h for h in hs}
    if set(byn) != set(range(1, len(hs) + 1)):
        continue
    h = byn[1]; r = races[rid]; tan, fuku = pay[rid]
    if not fuku:
        continue
    lst = hist[h["ketto_num"]]; i = lst.index(rid) if rid in lst else -1
    sg = 0
    sg += int(h["barei"]) >= 6
    sg += r["jyoken_cd5"] in ("016", "999") or r["grade_cd"] in ("A", "B", "C")
    if i > 0:
        pv = lst[i - 1]; ph = next(x for x in by[pv] if x["ketto_num"] == h["ketto_num"]); pr = races[pv]
        sg += (date(rid) - date(pv)).days > 182
        sg += (int(pr["track_cd"]) < 23) != (int(r["track_cd"]) < 23)
        sg += int(ph["kakutei_jyuni"]) >= 6
    k = "サイン0" if sg == 0 else "サイン1" if sg == 1 else "サイン2以上"
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    top3 = int(int(h["kakutei_jyuni"]) <= 3)
    for p in ("全体", per):
        t = T[k][p]; t[0] += 1; t[1] += top3
    u = um[rid]; U = lambda a, b: u.get((min(a, b), max(a, b)), 0)
    n = {x: int(byn[x]["umaban"]) for x in range(1, 6)}
    add(f"{k}｜1番人気の複勝", per, 100, fuku.get(n[1], 0))
    add(f"{k}｜2番人気の複勝", per, 100, fuku.get(n[2], 0))
    add(f"{k}｜馬連 2〜4番人気ボックス（3点）", per, 300, U(n[2], n[3]) + U(n[2], n[4]) + U(n[3], n[4]))
    add(f"{k}｜馬連 1番人気→2〜4番人気（3点）", per, 300, U(n[1], n[2]) + U(n[1], n[3]) + U(n[1], n[4]))
    add(f"{k}｜馬連 2番人気→1,3,4番人気（3点）", per, 300, U(n[2], n[1]) + U(n[2], n[3]) + U(n[2], n[4]))
res = {"top3": {k: {p: {"n": v[0], "top3_pct": round(100 * v[1] / v[0], 1)} for p, v in d.items()} for k, d in T.items()},
       "bets": {k: {p: round(100 * v[1] / v[0], 1) for p, v in d.items()} for k, d in A.items()}}
json.dump(res, open(os.path.join(OUT, "results_signs.json"), "w"), ensure_ascii=False, indent=1)
for k, d in sorted(res["top3"].items()):
    print(k, d)
for k, d in sorted(res["bets"].items()):
    print(f"{k:40s}", d)

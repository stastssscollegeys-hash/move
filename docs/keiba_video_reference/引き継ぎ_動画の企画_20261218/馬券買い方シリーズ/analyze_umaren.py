#!/usr/bin/env python3
"""馬連の買い方を過去10年で数える（アスメシ競馬【馬券 買い方】シリーズ・2026-12-08）
対象: 2016-01〜2026-03 の JRA 平地（障害を除く・8頭以上・同着で払い戻しが2件以上のレースは外す）。
人気・単勝オッズは確定値。1点100円。前7年(2016-2022)と後3年(2023-)に分けて続くかも見る。
出力: results_umaren.json
"""
import json, collections, os, sys
from itertools import combinations
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない

races = {}
for l in open(f"{D}/races.jsonl"):
    d = json.loads(l)
    if d["race_id"][:4] < "2016" or d["race_id"][:8] >= "20260401":
        continue
    tc = d["track_cd"]
    if not tc or int(tc) >= 51:
        continue
    races[d["race_id"]] = d
by = collections.defaultdict(list)
for l in open(f"{D}/horses.jsonl"):
    if l[13:17] < "2016":
        continue
    d = json.loads(l)
    if d["race_id"] in races:
        by[d["race_id"]].append(d)
pay = {}
for l in open(f"{D}/payoffs.jsonl"):
    d = json.loads(l)
    if d["race_id"] not in races or not d.get("umaren"):
        continue
    u = {}
    for x in d["umaren"].split("|"):
        p = x.split(":")
        if len(p) >= 2 and p[0].strip("0") and p[1].strip("0"):
            a, b = int(p[0][:2]), int(p[0][2:4])
            u[(min(a, b), max(a, b))] = int(p[1])
    if len(u) == 1:
        pay[d["race_id"]] = u


class Acc:
    def __init__(s):
        s.cost = 0; s.ret = 0; s.n = 0; s.hit = 0; s.pays = []
    def add(s, cost, ret):
        s.cost += cost; s.ret += ret; s.n += 1
        if ret:
            s.hit += 1; s.pays.append(ret)
    def out(s):
        if not s.n:
            return None
        ps = sorted(s.pays)
        return {"races": s.n, "points_per_race": round(s.cost / 100 / s.n, 1), "hit_pct": round(100 * s.hit / s.n, 1),
                "return_pct": round(100 * s.ret / s.cost, 1), "median_pay": ps[len(ps) // 2] if ps else 0}

A = collections.defaultdict(lambda: collections.defaultdict(Acc))  # name -> period -> Acc
def add(name, rid, tickets, u):
    ret = sum(u.get((min(a, b), max(a, b)), 0) for a, b in tickets)
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    for p in ("全体", per):
        A[name][p].add(100 * len(tickets), ret)

def band(o):
    for lo, hi, n in ((0, 1.5, "1.0〜1.5倍"), (1.5, 2.0, "1.5〜2.0倍"), (2.0, 3.0, "2.0〜3.0倍"), (3.0, 4.0, "3.0〜4.0倍"), (4.0, 999, "4.0倍以上")):
        if lo <= o < hi:
            return n

nr = 0
for rid in sorted(pay):
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    if len(hs) < 8:
        continue
    nr += 1
    u = pay[rid]
    byn = {int(h["ninki"]): int(h["umaban"]) for h in hs}
    if set(byn) != set(range(1, len(hs) + 1)):
        continue
    tan1 = next(int(h["odds"]) / 10 for h in hs if int(h["ninki"]) == 1)
    bd = band(tan1)
    N = len(hs)
    # 人気の組（1点）
    for i in range(1, 10):
        for j in range(i + 1, 13):
            if i in byn and j in byn:
                add(f"組 {i}-{j}", rid, [(byn[i], byn[j])], u)
                add(f"組 {i}-{j}｜1番人気{bd}", rid, [(byn[i], byn[j])], u)
    # 全部の組（控除の確認）
    add("全部の組", rid, list(combinations(byn.values(), 2)), u)
    # 1番人気から流し
    for k in (2, 3, 4, 5, 6):
        t = [(byn[1], byn[x]) for x in range(2, k + 2) if x in byn]
        add(f"1番人気から2〜{k+1}番人気へ流し（{k}点）", rid, t, u)
        add(f"1番人気から2〜{k+1}番人気へ流し（{k}点）｜1番人気{bd}", rid, t, u)
    # ボックス
    for k in (3, 4, 5):
        t = list(combinations([byn[x] for x in range(1, k + 1)], 2))
        add(f"1〜{k}番人気ボックス（{len(t)}点）", rid, t, u)
        add(f"1〜{k}番人気ボックス（{len(t)}点）｜1番人気{bd}", rid, t, u)
    # 1番人気から穴へ（6番人気以下全部・8番人気以下全部）
    for lo in (6, 8):
        t = [(byn[1], byn[x]) for x in range(lo, N + 1) if x in byn]
        if t:
            add(f"1番人気から{lo}番人気以下の全部へ", rid, t, u)
    # 人気の組の中で1番人気が来なかった：2-3
res = {k: {p: a.out() for p, a in v.items()} for k, v in A.items()}
json.dump({"races": nr, "rows": res}, open(os.path.join(OUT, "results_umaren.json"), "w"), ensure_ascii=False, indent=1)
print("races", nr)
def show(k):
    r = res.get(k)
    if r:
        print(f"{k:42s}", " ".join(f"{p}:{r[p]['return_pct']}%/的{r[p]['hit_pct']}%/{r[p]['races']}R" for p in ("全体", "前7年", "後3年") if r.get(p)))
show("全部の組")
for i in range(1, 5):
    for j in range(i + 1, 8):
        show(f"組 {i}-{j}")
for k in (2, 3, 4, 5, 6):
    show(f"1番人気から2〜{k+1}番人気へ流し（{k}点）")
for k in (3, 4, 5):
    show(f"1〜{k}番人気ボックス（{ {3:3,4:6,5:10}[k] }点）")
show("1番人気から6番人気以下の全部へ"); show("1番人気から8番人気以下の全部へ")
for bd in ("1.0〜1.5倍", "1.5〜2.0倍", "2.0〜3.0倍", "3.0〜4.0倍", "4.0倍以上"):
    print("--", bd)
    for k in ("組 1-2", "組 1-3", "組 1-4", "組 2-3", "1番人気から2〜4番人気へ流し（3点）", "1〜3番人気ボックス（3点）", "1〜4番人気ボックス（6点）"):
        show(f"{k}｜1番人気{bd}")

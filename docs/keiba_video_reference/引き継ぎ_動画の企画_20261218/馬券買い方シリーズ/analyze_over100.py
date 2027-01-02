#!/usr/bin/env python3
"""回収率100%を超える買い方は本当にあるのか（アスメシ競馬【馬券 買い方】シリーズ・2026-12-08）
対象: 2016-01〜2026-03 の JRA 平地・8頭以上。確定の人気。1点100円。
7券種×人気の組（単勝・複勝 1〜18番人気／ワイド・馬連 1〜10番人気の2頭／馬単 1〜8番人気の順番つき2頭／3連複 1〜8番人気の3頭／3連単 1〜7番人気の順番つき3頭）を全部、
「条件なし」と「1番人気の単勝オッズ5段階」で数える。前7年(2016-2022)で100%を超えた買い方が、後3年(2023-)も超えたかを見る。
払い戻しの読み込みは 同じフォルダの analyze_aibet.py の load_pay（3連複の欄が空の期間の分け方も同じ）。出力: results_over100.json
"""
import json, os, sys, collections, random
from itertools import combinations, permutations
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_aibet import load_pay
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない
races = {}
for l in open(f"{D}/races.jsonl"):
    if l[13:17] < "2016":
        continue
    d = json.loads(l); tc = d["track_cd"]
    if d["race_id"][:8] >= "20260401" or not tc or int(tc) >= 51:
        continue
    races[d["race_id"]] = d
by = collections.defaultdict(list)
for l in open(f"{D}/horses.jsonl"):
    if l[13:17] < "2016":
        continue
    d = json.loads(l)
    if d["race_id"] in races:
        by[d["race_id"]].append(d)
pay = load_pay()
z = lambda x: str(x).zfill(2)
PAT = []
for i in range(1, 19):
    PAT.append(("単勝", f"{i}番人気", (i,))); PAT.append(("複勝", f"{i}番人気", (i,)))
for a, b in combinations(range(1, 11), 2):
    PAT.append(("ワイド", f"{a}-{b}", (a, b))); PAT.append(("馬連", f"{a}-{b}", (a, b)))
for a, b in permutations(range(1, 9), 2):
    PAT.append(("馬単", f"{a}→{b}", (a, b)))
for c in combinations(range(1, 9), 3):
    PAT.append(("3連複", "-".join(map(str, c)), c))
for c in permutations(range(1, 8), 3):
    PAT.append(("3連単", "→".join(map(str, c)), c))
KEY = {"単勝": "tansho", "複勝": "fukusho", "ワイド": "wide", "馬連": "umaren", "馬単": "umatan", "3連複": "sanrenpuku", "3連単": "sanrentan"}
def band(o):
    return "1.5倍未満" if o < 1.5 else "1.5〜2倍" if o < 2 else "2〜3倍" if o < 3 else "3〜4倍" if o < 4 else "4倍以上"
# acc[(券種,組,条件)][期間] = [レース数, 当たり, 払い戻し]
acc = collections.defaultdict(lambda: {"前7年": [0, 0, 0], "後3年": [0, 0, 0]})
per_year = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
nr = 0
for rid in sorted(races):
    if rid not in pay:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    if len(hs) < 8:
        continue
    byn = {int(h["ninki"]): int(h["umaban"]) for h in hs}
    if set(byn) != set(range(1, len(hs) + 1)):
        continue
    nr += 1
    p = pay[rid]; per = "前7年" if rid[:4] <= "2022" else "後3年"
    bd = band(next(int(h["odds"]) / 10 for h in hs if int(h["ninki"]) == 1))
    for k, name, c in PAT:
        if max(c) > len(hs):
            continue
        u = [byn[x] for x in c]
        if k in ("単勝", "複勝"):
            key = z(u[0])
        elif k in ("ワイド", "馬連", "3連複"):
            key = "".join(sorted(z(x) for x in u))
        else:
            key = "".join(z(x) for x in u)
        r = p[KEY[k]].get(key, 0)
        for cond in ("条件なし", bd):
            a = acc[(k, name, cond)][per]; a[0] += 1; a[1] += r > 0; a[2] += r
        if k in ("3連単",) or (k, name) in (("複勝", "1番人気"),):
            y = per_year[(k, name)][rid[:4]]; y[0] += 1; y[1] += r
rows = []
for (k, name, cond), v in acc.items():
    f, b = v["前7年"], v["後3年"]; n = f[0] + b[0]
    if not n:
        continue
    rows.append({"券種": k, "組": name, "条件": cond, "races": n, "hits": f[1] + b[1], "ret": round((f[2] + b[2]) / n, 1),
                 "front_races": f[0], "front_hits": f[1], "front_ret": round(f[2] / f[0], 1) if f[0] else None,
                 "back_races": b[0], "back_hits": b[1], "back_ret": round(b[2] / b[0], 1) if b[0] else None})
json.dump({"races": nr, "patterns": len(PAT), "rows": rows,
           "per_year": {f"{k}|{n}": {y: round(v[1] / v[0], 1) for y, v in sorted(d.items())} for (k, n), d in per_year.items()}},
          open(os.path.join(OUT, "results_over100.json"), "w"), ensure_ascii=False, indent=1)
print("races", nr, "patterns", len(PAT), "rows", len(rows))
for cond_set, label in ((["条件なし"], "条件なし"), (["1.5倍未満", "1.5〜2倍", "2〜3倍", "3〜4倍", "4倍以上"], "オッズ5段階")):
    R = [r for r in rows if r["条件"] in cond_set and r["front_races"] and r["back_races"]]
    over_all = [r for r in R if r["ret"] > 100]
    f100 = [r for r in R if r["front_ret"] > 100]
    keep = [r for r in f100 if r["back_ret"] > 100]
    f150 = [r for r in R if r["front_ret"] >= 150]
    keep150 = [r for r in f150 if r["back_ret"] >= 100]
    print(f"== {label}: 買い方 {len(R)} 通り / 10年で100%超え {len(over_all)} / 前7年で100%超え {len(f100)} → 後3年も100%超え {len(keep)} ／ 前7年150%以上 {len(f150)} → 後3年100%超え {len(keep150)}")
    import statistics
    if f100:
        print("   前7年100%超えの、後3年の回収率の中央値", statistics.median(r["back_ret"] for r in f100), "平均", round(sum(r["back_ret"] for r in f100) / len(f100), 1))
        print("   前7年100%超えの、前7年の当たり回数の中央値", statistics.median(r["front_hits"] for r in f100))
    for r in sorted(keep, key=lambda r: -r["races"])[:15]:
        print("   続いた:", r["券種"], r["組"], r["条件"], f"前{r['front_ret']}%({r['front_hits']}回/{r['front_races']}R) 後{r['back_ret']}%({r['back_hits']}回/{r['back_races']}R)")
    for r in sorted(f100, key=lambda r: -r["front_ret"])[:8]:
        print("   前7年の上位:", r["券種"], r["組"], r["条件"], f"前{r['front_ret']}%({r['front_hits']}回) → 後{r['back_ret']}%({r['back_hits']}回)")

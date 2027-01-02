#!/usr/bin/env python3
"""やってはいけない買い方ワースト（アスメシ競馬【馬券 買い方】シリーズ・2026-12-08）
対象: 2016-01〜2026-03 の JRA 平地・8頭以上。確定の人気。1点100円。前7年(2016-2022)と後3年(2023-)。
よくある「点数の多い買い方」「大穴狙い」を数える。単勝・複勝の人気別は analyze_over100.py と同じ数え方（同じ OUT_DIR に results_over100.json があれば人気別も出す）。
払い戻しは 同じフォルダの analyze_aibet.py の load_pay。出力: results_worst.json"""
import json, os, sys, collections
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
srt = lambda xs: "".join(sorted(z(x) for x in xs))
A = collections.defaultdict(lambda: {"前7年": [0, 0, 0, 0], "後3年": [0, 0, 0, 0]})  # races, cost, ret, hit_races
def add(name, per, tk, p):
    ret = 0
    for k, key in tk:
        ret += p[k].get(key, 0)
    a = A[name][per]; a[0] += 1; a[1] += 100 * len(tk); a[2] += ret; a[3] += ret > 0
nr = 0
for rid in sorted(races):
    if rid not in pay:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    N = len(hs)
    if N < 8:
        continue
    byn = {int(h["ninki"]): int(h["umaban"]) for h in hs}
    if set(byn) != set(range(1, N + 1)):
        continue
    nr += 1; p = pay[rid]; per = "前7年" if rid[:4] <= "2022" else "後3年"
    al = [byn[i] for i in range(1, N + 1)]; f1 = byn[1]
    tan1 = next(int(h["odds"]) / 10 for h in hs if int(h["ninki"]) == 1)
    add("単勝 全頭（1頭100円ずつ）", per, [("tansho", z(x)) for x in al], p)
    add("複勝 10番人気以下を全部", per, [("fukusho", z(byn[i])) for i in range(10, N + 1)], p) if N >= 10 else None
    add("単勝 10番人気以下を全部", per, [("tansho", z(byn[i])) for i in range(10, N + 1)], p) if N >= 10 else None
    add("馬連 1番人気から全頭へ流し", per, [("umaren", srt([f1, x])) for x in al[1:]], p)
    add("ワイド 6番人気以下どうし全部", per, [("wide", srt(c)) for c in combinations(al[5:], 2)], p)
    add("馬連 6番人気以下どうし全部", per, [("umaren", srt(c)) for c in combinations(al[5:], 2)], p)
    for k in (4, 5, 6):
        add(f"3連単 1〜{k}番人気ボックス（{len(list(permutations(range(k), 3)))}点）", per, [("sanrentan", "".join(z(x) for x in c)) for c in permutations(al[:k], 3)], p)
        add(f"3連複 1〜{k}番人気ボックス（{len(list(combinations(range(k), 3)))}点）", per, [("sanrenpuku", srt(c)) for c in combinations(al[:k], 3)], p)
    add("3連単 1番人気1着固定・2〜3着は全頭", per, [("sanrentan", z(f1) + z(a) + z(b)) for a, b in permutations(al[1:], 2)], p)
    add("3連複 1番人気軸・相手は全頭", per, [("sanrenpuku", srt([f1, a, b])) for a, b in combinations(al[1:], 2)], p)
    add("3連単 1番人気→2番人気→3番人気の1点", per, [("sanrentan", "".join(z(x) for x in al[:3]))], p)
    add("3連単 10番人気以下を1頭入れた1〜3番人気との組（大穴入り）", per, [("sanrentan", "".join(z(x) for x in c)) for big in al[9:] for c in permutations([big, al[0], al[1]], 3)], p) if N >= 10 else None
    if tan1 >= 4:
        add("混戦（1番人気4倍以上）の1番人気の単勝", per, [("tansho", z(f1))], p)
    add("1番人気の単勝（全体）", per, [("tansho", z(f1))], p)
    add("1番人気の複勝（全体）", per, [("fukusho", z(f1))], p)
    if tan1 < 1.5:
        add("1.5倍未満の1番人気の複勝", per, [("fukusho", z(f1))], p)
rows = []
for k, v in A.items():
    f, b = v["前7年"], v["後3年"]
    rows.append({"買い方": k, "races": f[0] + b[0], "points_per_race": round((f[1] + b[1]) / 100 / max(1, f[0] + b[0]), 1),
                 "ret": round(100 * (f[2] + b[2]) / (f[1] + b[1]), 1), "race_hit": round(100 * (f[3] + b[3]) / (f[0] + b[0]), 1),
                 "front": round(100 * f[2] / f[1], 1) if f[1] else None, "back": round(100 * b[2] / b[1], 1) if b[1] else None})
json.dump({"races": nr, "rows": rows}, open(os.path.join(OUT, "results_worst.json"), "w"), ensure_ascii=False, indent=1)
print("races", nr)
for r in sorted(rows, key=lambda r: r["ret"]):
    print(f"{r['買い方']:44s} {r['ret']:6.1f}%  的中(レース){r['race_hit']:5.1f}%  点数{r['points_per_race']:6.1f}  前{r['front']} 後{r['back']}  {r['races']}R")
R = json.load(open(os.path.join(OUT, "results_over100.json")))["rows"]
for k in ("単勝", "複勝"):
    X = sorted([r for r in R if r["券種"] == k and r["条件"] == "条件なし"], key=lambda r: int(r["組"].split("番")[0]))
    print(k, [(r["組"], r["ret"], r["hits"]) for r in X])

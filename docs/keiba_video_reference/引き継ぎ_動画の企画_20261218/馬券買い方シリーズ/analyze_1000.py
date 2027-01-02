#!/usr/bin/env python3
"""1レース1000円、どう分けると一番損をしにくいか（アスメシ競馬【馬券 買い方】シリーズ・2026-12-08）
1000円＝100円ずつ10点まで、という縛りの中で配分を比べる。対象: 2016-01〜2026-03 の JRA 平地・8頭以上（全レースと重賞だけ）。
確定の人気・オッズ。前7年(2016-2022)と後3年(2023-)。「見送り」を含む配分は、買ったレースの数と、手元に残る金額も出す。
払い戻しは同じフォルダの analyze_aibet.py の load_pay。出力: OUT_DIR（なければ今いるフォルダ）/results_1000.json"""
import json, os, sys, collections
from itertools import combinations, permutations
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_aibet import load_pay
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())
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
def plans(n, tan1):
    """n[i]＝i番人気の馬番。返り値＝{配分名: [(券種, 鍵, 金額), ...]}（合計1000円・見送りは空）"""
    P = {}
    P["単勝 1番人気に1000円"] = [("tansho", z(n[1]), 1000)]
    P["複勝 1番人気に1000円"] = [("fukusho", z(n[1]), 1000)]
    P["馬連 1-2番人気に1000円"] = [("umaren", srt([n[1], n[2]]), 1000)]
    P["馬連 1番人気→2〜4番人気（400・300・300）"] = [("umaren", srt([n[1], n[2]]), 400), ("umaren", srt([n[1], n[3]]), 300), ("umaren", srt([n[1], n[4]]), 300)]
    P["馬連 1〜5番人気ボックス（10点×100）"] = [("umaren", srt(c), 100) for c in combinations([n[i] for i in range(1, 6)], 2)]
    P["ワイド 1〜5番人気ボックス（10点×100）"] = [("wide", srt(c), 100) for c in combinations([n[i] for i in range(1, 6)], 2)]
    P["3連複 1〜5番人気ボックス（10点×100）"] = [("sanrenpuku", srt(c), 100) for c in combinations([n[i] for i in range(1, 6)], 3)]
    P["3連単 1〜3番人気ボックス6点＋1→2→3に厚め"] = [("sanrentan", "".join(z(x) for x in c), 100 + (400 if c == (n[1], n[2], n[3]) else 0)) for c in permutations([n[1], n[2], n[3]], 3)]
    P["土台：複勝1番人気700＋馬連1→2〜4番人気 各100"] = [("fukusho", z(n[1]), 700)] + [("umaren", srt([n[1], n[k]]), 100) for k in (2, 3, 4)]
    # 見送りを入れた配分（1番人気のオッズで決める）
    if tan1 < 2.0:
        P["オッズで決める：2倍未満なら土台・2〜4倍は複勝1番人気・4倍以上は見送り"] = P["土台：複勝1番人気700＋馬連1→2〜4番人気 各100"]
    elif tan1 < 4.0:
        P["オッズで決める：2倍未満なら土台・2〜4倍は複勝1番人気・4倍以上は見送り"] = P["複勝 1番人気に1000円"]
    else:
        P["オッズで決める：2倍未満なら土台・2〜4倍は複勝1番人気・4倍以上は見送り"] = []
    P["1.5倍未満のときだけ 複勝1番人気に1000円（ほかは見送り）"] = P["複勝 1番人気に1000円"] if tan1 < 1.5 else []
    return P
acc = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))  # (範囲, 配分) -> 期間 -> [買ったレース, 投資, 払い戻し, 当たったレース]
year = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
nr = collections.Counter()
for rid in sorted(races):
    if rid not in pay:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    N = len(hs)
    if N < 8:
        continue
    n = {int(h["ninki"]): int(h["umaban"]) for h in hs}
    if set(n) != set(range(1, N + 1)):
        continue
    p = pay[rid]; tan1 = next(int(h["odds"]) / 10 for h in hs if int(h["ninki"]) == 1)
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    scopes = ["全レース"] + (["重賞"] if races[rid]["grade_cd"] in ("A", "B", "C") else [])
    for sc in scopes:
        nr[sc] += 1
    for name, tk in plans(n, tan1).items():
        cost = sum(a for _, _, a in tk); ret = sum(p[k].get(key, 0) * a // 100 for k, key, a in tk)
        for sc in scopes:
            for pp in ("全体", per):
                a = acc[(sc, name)][pp]
                if cost:
                    a[0] += 1; a[1] += cost; a[2] += ret; a[3] += ret > 0
            if sc == "重賞":
                y = year[name][rid[:4]]; y[0] += cost; y[1] += ret
rows = []
for (sc, name), v in acc.items():
    r = {"範囲": sc, "配分": name}
    for pp, a in v.items():
        r[pp] = {"bought": a[0], "cost": a[1], "ret": a[2], "ret_pct": round(100 * a[2] / a[1], 1) if a[1] else None, "hit_pct": round(100 * a[3] / a[0], 1) if a[0] else None, "loss_yen": a[1] - a[2]}
    rows.append(r)
json.dump({"races": dict(nr), "rows": rows, "graded_per_year": {k: {y: {"cost": c, "ret": r_} for y, (c, r_) in d.items()} for k, d in year.items()}},
          open(os.path.join(OUT, "results_1000.json"), "w"), ensure_ascii=False, indent=1)
print(dict(nr))
for sc in ("全レース", "重賞"):
    print("==", sc)
    for r in sorted([r for r in rows if r["範囲"] == sc], key=lambda r: -(r["全体"]["ret_pct"] or 0)):
        g = r["全体"]; f = r.get("前7年", {}); b = r.get("後3年", {})
        print(f"  {r['配分']:52s} {g['ret_pct']:6.1f}% 的中{g['hit_pct']:5.1f}% 買った{g['bought']:6d}R 投資{g['cost']:>11,}円 損{g['loss_yen']:>10,}円 | 前{f.get('ret_pct')} 後{b.get('ret_pct')}")

#!/usr/bin/env python3
"""穴を当てられるようになった5つの理由（アスメシ競馬【馬券 買い方】シリーズ・2026-12-10）
対象: 2016-01〜2026-03 の JRA 平地・8頭以上・確定の人気。穴＝6番人気以下（スキルの決まり）。
数えるもの（10年分・前7年 2016-2022 と後3年 2023- に分けて続くかも見る）
 A 穴の人気別の3着内率・複勝と単勝の回収率（穴だけで勝とうとすると？）
 B 1番人気のオッズ・頭数別に「穴が1頭でも3着以内に来たレース」の割合と、穴1頭あたりの3着内率（どのレースで穴を狙うか）
 C 前の走で負けた穴の「負け方」別の3着内率（勝ち馬との差・上がり3ハロンの順位）
出力: results_ana.json（OUT_DIR か今いるフォルダ）
"""
import sys, json, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())
races = {}
for l in open(f"{D}/races.jsonl"):
    if l[13:17] < "2014":
        continue
    d = json.loads(l)
    tc = d["track_cd"]
    if d["race_id"][:8] >= "20260401" or not tc or int(tc) >= 51:
        continue
    races[d["race_id"]] = d
by = collections.defaultdict(list)
for l in open(f"{D}/horses.jsonl"):
    if l[13:17] < "2014":
        continue
    d = json.loads(l)
    if d["race_id"] in races:
        by[d["race_id"]].append(d)
pay = {}
def parse(s):
    m = {}
    for x in (s or "").split("|"):
        p = x.split(":")
        if len(p) >= 2 and p[0].strip("0") and p[1].strip("0"):
            m[int(p[0])] = int(p[1])
    return m
for l in open(f"{D}/payoffs.jsonl"):
    d = json.loads(l)
    if d["race_id"] in races:
        pay[d["race_id"]] = (parse(d.get("tansho")), parse(d.get("fukusho")))
hist = collections.defaultdict(list)
for rid in sorted(by):
    for h in by[rid]:
        if h["kakutei_jyuni"] not in ("00", ""):
            hist[h["ketto_num"]].append(rid)
# 前の走の上がり3ハロンの順位（同じレースの中で速い順・0 は除く）
l3rank = {}
def agari_rank(rid):
    if rid in l3rank:
        return l3rank[rid]
    xs = [(int(h["haron_l3"]), h["ketto_num"]) for h in by[rid] if h["haron_l3"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    xs.sort(); m = {}
    for i, (v, k) in enumerate(xs):
        m[k] = 1 + sum(1 for w, _ in xs if w < v)
    l3rank[rid] = m
    return m
A = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))  # 馬ごと: n, top3, fuku, tan
R = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))      # レースごと: n, 穴が来た
def addh(c, rid, top3, f, t):
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    for p in ("全体", per):
        a = A[c][p]; a[0] += 1; a[1] += top3; a[2] += f; a[3] += t
def addr(c, rid, hit):
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    for p in ("全体", per):
        a = R[c][p]; a[0] += 1; a[1] += hit
n = 0
for rid in sorted(races):
    if rid[:4] < "2016" or rid not in pay:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    if len(hs) < 8:
        continue
    tan, fuku = pay[rid]
    if not fuku or sorted(int(h["ninki"]) for h in hs) != list(range(1, len(hs) + 1)):
        continue
    n += 1
    f1 = next(h for h in hs if int(h["ninki"]) == 1)
    o = int(f1["odds"]) / 10
    band = "1.5倍未満" if o < 1.5 else "1.5〜2倍" if o < 2 else "2〜3倍" if o < 3 else "3〜4倍" if o < 4 else "4倍以上"
    N = len(hs); nb = "8〜10頭" if N <= 10 else "11〜14頭" if N <= 14 else "15頭以上"
    ana = [h for h in hs if int(h["ninki"]) >= 6]
    hit = int(any(int(h["kakutei_jyuni"]) <= 3 for h in ana))
    for c in ("全体", "1番人気 " + band, "頭数 " + nb, "重賞" if races[rid]["grade_cd"] in ("A", "B", "C") else "重賞以外"):
        addr(c, rid, hit)
    for h in hs:
        nk = int(h["ninki"]); ub = int(h["umaban"]); top3 = int(int(h["kakutei_jyuni"]) <= 3)
        f, t = fuku.get(ub, 0), tan.get(ub, 0)
        addh(f"人気 {nk if nk <= 9 else '10以下' if nk >= 10 else nk}", rid, top3, f, t)
        if nk < 6:
            continue
        addh("穴 全体", rid, top3, f, t)
        addh("穴 1番人気 " + band, rid, top3, f, t)
        addh("穴 頭数 " + nb, rid, top3, f, t)
        lst = hist[h["ketto_num"]]
        i = lst.index(rid) if rid in lst else -1
        if i <= 0:
            continue
        pv = lst[i - 1]; ph = next(x for x in by[pv] if x["ketto_num"] == h["ketto_num"])
        pj = int(ph["kakutei_jyuni"])
        if pj <= 3:
            addh("穴 前走 3着以内", rid, top3, f, t); continue
        if pj <= 5:
            addh("穴 前走 4〜5着", rid, top3, f, t); continue
        addh("穴 前走 6着以下（全部）", rid, top3, f, t)
        td = ph["time_diff"].strip(); s = None
        if td and td[1:].isdigit():
            s = int(td[1:]) / 10 * (-1 if td[0] == "-" else 1)
            addh("穴 前走6着以下 勝ち馬との差 " + ("0.5秒以内" if s <= 0.5 else "0.6〜1.0秒" if s <= 1.0 else "1.1〜2.0秒" if s <= 2.0 else "2.1秒以上"), rid, top3, f, t)
        ar = agari_rank(pv).get(h["ketto_num"])
        if ar:
            addh("穴 前走6着以下 上がり " + ("1〜3位" if ar <= 3 else "4〜6位" if ar <= 6 else "7位以下"), rid, top3, f, t)
            if s is not None and s <= 1.0 and ar <= 3:
                addh("穴 前走6着以下 差1.0秒以内かつ上がり1〜3位", rid, top3, f, t)
res = {"races": n, "horses": {}, "races_hit": {}}
for c, v in A.items():
    res["horses"][c] = {p: {"n": a[0], "top3_pct": round(100 * a[1] / a[0], 1), "fuku_ret": round(a[2] / a[0], 1), "tan_ret": round(a[3] / a[0], 1)} for p, a in v.items() if a[0]}
for c, v in R.items():
    res["races_hit"][c] = {p: {"n": a[0], "hit_pct": round(100 * a[1] / a[0], 1)} for p, a in v.items() if a[0]}
json.dump(res, open(os.path.join(OUT, "results_ana.json"), "w"), ensure_ascii=False, indent=1)
print("races", n)
for c in sorted(res["horses"]):
    r = res["horses"][c]; g = r["全体"]
    print(f"{c:36s} {g['n']:7d}頭 3着内{g['top3_pct']:5.1f}% 複{g['fuku_ret']:5.1f}% 単{g['tan_ret']:5.1f}% | 前7 3内{r.get('前7年',{}).get('top3_pct','-')} 複{r.get('前7年',{}).get('fuku_ret','-')} | 後3 3内{r.get('後3年',{}).get('top3_pct','-')} 複{r.get('後3年',{}).get('fuku_ret','-')}")
for c in sorted(res["races_hit"]):
    r = res["races_hit"][c]; g = r["全体"]
    print(f"[レース] {c:24s} {g['n']:6d}R 穴が来た{g['hit_pct']:5.1f}% | 前7 {r.get('前7年',{}).get('hit_pct','-')} | 後3 {r.get('後3年',{}).get('hit_pct','-')}")

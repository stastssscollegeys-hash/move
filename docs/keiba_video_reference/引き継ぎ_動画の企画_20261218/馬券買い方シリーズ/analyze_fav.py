#!/usr/bin/env python3
"""危ない1番人気の見分け方（アスメシ競馬【馬券 買い方】シリーズ・2026-12-08）
対象: 2016-01〜2026-03 の JRA 平地・8頭以上。確定の1番人気について、レース前に分かる条件ごとに
3着内率・複勝の回収率・単勝の回収率を数える。条件は前の走までの記録と当日の発表（馬体重）だけで作る。
前7年(2016-2022)と後3年(2023-)に分けて続くかも見る。出力: results_fav.json
"""
import sys, json, collections, os, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D  # データの場所＝_paths.py（KEIBA_KP で変えられる）
OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない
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
for l in open(f"{D}/payoffs.jsonl"):
    d = json.loads(l)
    if d["race_id"] not in races:
        continue
    def parse(s):
        m = {}
        for x in (s or "").split("|"):
            p = x.split(":")
            if len(p) >= 2 and p[0].strip("0") and p[1].strip("0"):
                m[int(p[0])] = int(p[1])
        return m
    pay[d["race_id"]] = (parse(d.get("tansho")), parse(d.get("fukusho")))
hist = collections.defaultdict(list)
for rid in sorted(by):
    for h in by[rid]:
        if h["kakutei_jyuni"] not in ("00", ""):
            hist[h["ketto_num"]].append(rid)
def date(r):
    x = races[r]; return dt.date(int(x["year"]), int(x["month"]), int(x["day"]))
CLS = {"701": "新馬", "703": "未勝利", "005": "1勝クラス", "010": "2勝クラス", "016": "3勝クラス", "999": "オープン"}
A = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0, 0, 0]))  # cond -> period -> [n, top3, fuku_ret, tan_ret]
def add(cond, rid, top3, f, t):
    per = "前7年" if rid[:4] <= "2022" else "後3年"
    for p in ("全体", per):
        a = A[cond][p]; a[0] += 1; a[1] += top3; a[2] += f; a[3] += t
n = 0
for rid in sorted(races):
    if rid[:4] < "2016" or rid not in pay:
        continue
    hs = [h for h in by[rid] if h["ninki"].strip("0") and h["kakutei_jyuni"] not in ("00", "")]
    if len(hs) < 8:
        continue
    f1s = [h for h in hs if int(h["ninki"]) == 1]
    if len(f1s) != 1:
        continue
    h = f1s[0]; r = races[rid]; tan, fuku = pay[rid]
    if not fuku:
        continue
    n += 1
    ub = int(h["umaban"]); top3 = int(int(h["kakutei_jyuni"]) <= 3)
    f, t = fuku.get(ub, 0), tan.get(ub, 0)
    C = ["全体"]
    o = int(h["odds"]) / 10
    C.append("オッズ " + ("1.5倍未満" if o < 1.5 else "1.5〜2倍" if o < 2 else "2〜3倍" if o < 3 else "3〜4倍" if o < 4 else "4倍以上"))
    N = len(hs); C.append("頭数 " + ("8〜10頭" if N <= 10 else "11〜14頭" if N <= 14 else "15頭以上"))
    turf = int(r["track_cd"]) < 23; C.append("芝" if turf else "ダート")
    if r["grade_cd"] in ("A", "B", "C"):
        C.append("重賞")
    C.append("クラス " + CLS.get(r["jyoken_cd5"], "その他"))
    w = int(h["waku"]); C.append("枠 " + ("1〜2枠" if w <= 2 else "7〜8枠" if w >= 7 else "3〜6枠"))
    age = int(h["barei"]); C.append("年齢 " + ("2歳" if age == 2 else "3歳" if age == 3 else "4歳" if age == 4 else "5歳" if age == 5 else "6歳以上"))
    if h["sex_cd"] == "2":
        C.append("牝馬")
    if h["zogen_sa"].strip() and h["zogen_sa"].strip().isdigit():
        z = int(h["zogen_sa"]) * (-1 if h["zogen_fugo"] == "-" else 1)
        C.append("馬体重 " + ("+10kg以上" if z >= 10 else "-10kg以下" if z <= -10 else "±8kg以内"))
    lst = hist[h["ketto_num"]]
    i = lst.index(rid) if rid in lst else -1
    if i == 0:
        C.append("前走 初出走")
    elif i > 0:
        pv = lst[i - 1]; ph = next(x for x in by[pv] if x["ketto_num"] == h["ketto_num"]); pr = races[pv]
        pj = int(ph["kakutei_jyuni"])
        C.append("前走 " + ("1着" if pj == 1 else "2〜3着" if pj <= 3 else "4〜5着" if pj <= 5 else "6着以下"))
        if ph["ninki"].strip("0"):
            pn = int(ph["ninki"])
            if pn == 1 and pj >= 4:
                C.append("前走 1番人気で4着以下")
        gap = (date(rid) - date(pv)).days
        C.append("間隔 " + ("中1週以内" if gap <= 14 else "中2〜8週" if gap <= 63 else "9〜26週（休み明け）" if gap <= 182 else "半年以上（長い休み明け）"))
        dd = int(r["distance"]) - int(pr["distance"])
        C.append("距離 " + ("400m以上延長" if dd >= 400 else "400m以上短縮" if dd <= -400 else "同じくらい"))
        if (int(pr["track_cd"]) < 23) != turf:
            C.append("芝ダ替わり")
        C.append("騎手 " + ("乗り替わり" if ph["kisyu_cd"] != h["kisyu_cd"] else "同じ騎手"))
        fd = int(h["futan"]) - int(ph["futan"])
        if fd >= 20:
            C.append("斤量 2kg以上増")
        if pr["grade_cd"] == "A":
            C.append("前走 G1")
    for c in C:
        add(c, rid, top3, f, t)
res = {}
for c, v in A.items():
    res[c] = {p: {"n": a[0], "top3_pct": round(100 * a[1] / a[0], 1), "fuku_ret": round(a[2] / a[0], 1), "tan_ret": round(a[3] / a[0], 1)} for p, a in v.items() if a[0]}
json.dump({"races": n, "rows": res}, open(os.path.join(OUT, "results_fav.json"), "w"), ensure_ascii=False, indent=1)
print("races", n)
for c in sorted(res, key=lambda c: res[c]["全体"]["fuku_ret"]):
    r = res[c]; g = r["全体"]
    print(f"{c:28s} {g['n']:6d}R 3着内{g['top3_pct']:5.1f}% 複{g['fuku_ret']:5.1f}% 単{g['tan_ret']:5.1f}% | 前7 複{r.get('前7年',{}).get('fuku_ret','-')} 3内{r.get('前7年',{}).get('top3_pct','-')} | 後3 複{r.get('後3年',{}).get('fuku_ret','-')} 3内{r.get('後3年',{}).get('top3_pct','-')}")

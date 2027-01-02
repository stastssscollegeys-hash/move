#!/usr/bin/env python3
"""「重賞を数える」シリーズの数え方（アスメシ競馬・3つ目のシリーズ・2026-12-20）
見本＝ヨルの競馬の重賞の回（その重賞と同じ条件の過去のレースを数えて、出走馬に当てはめる）。
対象: JRA（venue_code 01〜10）。単勝・複勝は1点100円。取消・除外は数えない。
 ① 本番（RACE に名前を書いた重賞）だけ: 人気・枠・年齢・性別・前走のレース・前走の着順・
    前走の4コーナーの位置・前走からの距離の変わり・勝ち馬の4コーナーの位置
 ② 同じコース（場・芝ダ・距離が同じ）の全部のレース: 内枠/外枠 × 前走で前に行ったか
    （見本の「前に行く馬は外枠で苦しむ」を、自分たちのデータで確かめる形）
どの表も n（頭数）・勝ち・3着以内・単勝/複勝の回収率と、単勝の一番大きい当たり1回を外した回収率を出す。
使い方: RACE=有馬記念 OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_juushou.py
        （RACE は races.jsonl の race_name と完全一致。FROM=2010 で始まりの年を変えられる・既定 1996）
出力: results_juushou_<RACE>.json
"""
import json, collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import D
OUT = os.environ.get("OUT_DIR", os.getcwd())
RACE = os.environ.get("RACE", "有馬記念")
FROM = os.environ.get("FROM", "1996")
JRA = {f"{i:02d}" for i in range(1, 11)}

races = {}
for l in open(f"{D}/races.jsonl"):
    d = json.loads(l)
    races[d["race_id"]] = (d["race_name"], d["venue_code"], d["track_cd"][:1], d["distance"], d["year"] + d["month"] + d["day"])
target = {r for r, v in races.items() if v[0] == RACE and v[1] in JRA and r[:4] >= FROM}
if not target:
    sys.exit(f"{RACE} が見つかりません（race_name と完全一致で書く）")
course = collections.Counter((races[r][1], races[r][2], races[r][3]) for r in target).most_common(1)[0][0]
same = {r for r, v in races.items() if (v[1], v[2], v[3]) == course and r[:4] >= FROM}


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
    if d["race_id"] in same:
        pay[d["race_id"]] = (parse(d.get("tansho")), parse(d.get("fukusho")))

# 馬ごとの成績を時系列に（前走を引くため）。全部の場（地方・海外を含む）から前走を取る
hist = collections.defaultdict(list)
rows = []
for l in open(f"{D}/horses.jsonl"):
    rid = l[13:29]
    if rid not in races:
        continue
    h = json.loads(l)
    j = h["kakutei_jyuni"]
    if j in ("00", "", None):
        continue
    c4 = int(h["jyuni_4c"] or 0)  # 軽い版に jyuni_3c が無いので4コーナーだけ（直線のコースは 0＝数えない）
    hist[h["ketto_num"]].append((races[rid][4], rid, int(j), c4, races[rid][3]))
    if rid in same and rid in pay and (h["ninki"] or "").strip("0"):
        tan, fuku = pay[rid]
        t = tan.get(h["umaban"], 0) if j == "01" else 0
        rows.append(dict(rid=rid, ket=h["ketto_num"], j=int(j), t=t, f=fuku.get(h["umaban"], 0), ninki=int(h["ninki"]),
                         waku=int(h["waku"]), umaban=int(h["umaban"]), age=int(h["barei"]), sex=h["sex_cd"], c4=c4,
                         tosu=0, name=h["bamei"]))
for k in hist:
    hist[k].sort()
tosu = collections.Counter(r["rid"] for r in rows)
for r in rows:
    r["tosu"] = tosu[r["rid"]]
    prev = None
    for x in hist[r["ket"]]:
        if x[1] == r["rid"]:
            break
        prev = x
    r["prev"] = prev


def agg(rs):
    n = len(rs)
    if not n:
        return None
    w = sum(r["j"] == 1 for r in rs); p3 = sum(r["j"] <= 3 for r in rs)
    T = sum(r["t"] for r in rs); F = sum(r["f"] for r in rs); mx = max(r["t"] for r in rs)
    return {"n": n, "勝": w, "3着内": p3, "勝率%": round(w / n * 100, 1), "3着内率%": round(p3 / n * 100, 1),
            "単勝回収%": round(T / n, 1), "大当たり1回を外すと%": round((T - mx) / n, 1), "複勝回収%": round(F / n, 1)}


def table(rs, key):
    g = collections.defaultdict(list)
    for r in rs:
        k = key(r)
        if k is not None:
            g[k].append(r)
    return {str(k): agg(v) for k, v in sorted(g.items(), key=lambda x: str(x[0]))}


def front(r):  # 前走の4コーナーが4番手以内
    return None if not r["prev"] or not r["prev"][3] else ("前走4角4番手以内" if r["prev"][3] <= 4 else "前走4角5番手以下")


def inout(r):  # 内枠＝馬番が頭数の前半
    return "内（前半の馬番）" if r["umaban"] <= r["tosu"] / 2 else "外（後半の馬番）"


def dist_change(r):
    if not r["prev"]:
        return None
    a, b = int(r["prev"][4]), int(races[r["rid"]][3])
    return "延長" if b > a else ("短縮" if b < a else "同じ距離")


def prev_rank(r):
    if not r["prev"]:
        return None
    j = r["prev"][2]
    return "1着" if j == 1 else "2〜3着" if j <= 3 else "4〜5着" if j <= 5 else "6〜9着" if j <= 9 else "10着以下"


T = [r for r in rows if r["rid"] in target]
pr = collections.Counter(races[r["prev"][1]][0] or "（名前なし）" for r in T if r["prev"])
top_prev = {k for k, _ in pr.most_common(8)}
res = {
    "race": RACE, "from": FROM, "races": len(target), "years": sorted(r[:4] for r in target),
    "course": {"venue": course[0], "芝1ダ2": course[1], "distance": course[2], "same_course_races": len({r["rid"] for r in rows})},
    "本番": {
        "全体": agg(T),
        "人気": table(T, lambda r: r["ninki"] if r["ninki"] <= 9 else "10番人気以下"),
        "枠": table(T, lambda r: r["waku"]),
        "内外": table(T, inout),
        "年齢": table(T, lambda r: r["age"] if r["age"] <= 6 else "7歳以上"),
        "性別(1牡2牝3セ)": table(T, lambda r: r["sex"]),
        "前走のレース(多い8つ)": table(T, lambda r: (races[r["prev"][1]][0] or "（名前なし）") if r["prev"] and (races[r["prev"][1]][0] or "（名前なし）") in top_prev else ("その他" if r["prev"] else None)),
        "前走の着順": table(T, prev_rank),
        "前走の4角": table(T, front),
        "距離の変わり": table(T, dist_change),
        "内外×前走の4角": table(T, lambda r: f"{inout(r)}・{front(r)}" if front(r) else None),
        "勝ち馬": sorted([{"年": r["rid"][:4], "馬": r["name"], "人気": r["ninki"], "枠": r["waku"], "4角": r["c4"],
                         "前走": races[r["prev"][1]][0] if r["prev"] else None, "前走着": r["prev"][2] if r["prev"] else None}
                        for r in T if r["j"] == 1], key=lambda x: x["年"]),
    },
    "同じコースの全部": {
        "全体": agg(rows),
        "内外×前走の4角": table(rows, lambda r: f"{inout(r)}・{front(r)}" if front(r) else None),
        "枠": table(rows, lambda r: r["waku"]),
    },
}
os.makedirs(OUT, exist_ok=True)
p = os.path.join(OUT, f"results_juushou_{RACE}.json")
json.dump(res, open(p, "w"), ensure_ascii=False, indent=1)
print(p)

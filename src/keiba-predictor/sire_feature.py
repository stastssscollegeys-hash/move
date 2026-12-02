# -*- coding: utf-8 -*-
"""
sire_feature.py — 週ごとの「種牡馬特集」の材料を10年分から作る（2026-12-02 新規・1本目はキズナ産駒・チャンピオンズCの週）
========================================================================================
course_feature.py（コース特集）の種牡馬版。1頭の種牡馬の産駒が「どの条件で、全体の平均よりどれだけ走るか」を出す。
どの切り口も「その種牡馬の産駒」と「同じ条件の全馬」を並べる（産駒だけの数字では、良いのか悪いのか分からない）。
  ①芝とダート  ②年ごと  ③距離  ④競馬場  ⑤クラス  ⑥年齢・性  ⑦馬場状態  ⑧4コーナーの位置  ⑨馬体重  ⑩人気ごと（単勝回収）
  ⑪母の父  ⑫同じ条件のほかの種牡馬との順位  ⑬重賞・オープンの成績  ⑭産駒の賞金上位（勝ち数）  ⑮指定した馬の全成績
⚠ 4コーナーの位置は結果の値。JRAのレースだけ（地方・海外は入らない）。単勝回収率は件数が少ないと偶然が大きい（n を必ず併記）。
⑯ 総合（芝とダートをまたぐ: 条件ごとの勝率順・重賞の勝ち・G1・主な子・いま走っている子）
出力: 競馬予想レポート/種牡馬特集/{種牡馬}.md と .json（--surf 芝 のときは {種牡馬}_芝.md と .json）
使い方: python sire_feature.py --sire キズナ [--surf ダ] [--venue 中京 --dist 1800] [--horses 馬名1,馬名2,…]
"""
from __future__ import annotations
import argparse, collections, json, re, sys
from pathlib import Path
from course_feature import load, Agg, table, c4band, C4, bwband, BW, cls_of, BASE

sys.stdout.reconfigure(encoding="utf-8")
OUT = BASE / "種牡馬特集"
CLS = ["新馬", "未勝利", "1勝クラス", "2勝クラス", "3勝クラス", "オープン・重賞"]


def dband(r):
    m = r["m"]
    return "〜1200m" if m <= 1200 else "1300〜1400m" if m <= 1400 else "1600〜1700m" if m <= 1700 else "1800〜1900m" if m <= 1900 else "2000m〜"
DB = ["〜1200m", "1300〜1400m", "1600〜1700m", "1800〜1900m", "2000m〜"]


def age(r):
    a = "".join(c for c in str(r.get("性齢") or "") if c.isdigit())
    return (a + "歳" if int(a) < 6 else "6歳以上") if a else None


def sex(r):
    s = str(r.get("性齢") or "")[:1]
    return {"牡": "牡馬", "牝": "牝馬", "セ": "せん馬", "騙": "せん馬"}.get(s)


def popband(r):
    p = int(r["人気"])
    return "1番人気" if p == 1 else "2〜3番人気" if p <= 3 else "4〜5番人気" if p <= 5 else "6〜9番人気" if p <= 9 else "10番人気以下"
PB = ["1番人気", "2〜3番人気", "4〜5番人気", "6〜9番人気", "10番人気以下"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--sire", required=True); ap.add_argument("--surf", default="ダ")
    ap.add_argument("--venue", default="中京"); ap.add_argument("--dist", type=int, default=1800); ap.add_argument("--horses", default="")
    ap.add_argument("--recent", default="20250101", help="「いま走っている子」と数える最後の出走日の下限")
    a = ap.parse_args()
    rows, races = load()
    S, SIRE = a.surf, a.sire
    sname = "ダート" if S == "ダ" else "芝"
    mine = [r for r in rows if r.get("父") == SIRE]
    L = [f"# 種牡馬特集の材料: {SIRE}（{sname}を中心に）", f"{min(r['date'] for r in mine)}〜{max(r['date'] for r in mine)}・産駒 {len(set(r.get('horse_id') or r['馬名'] for r in mine))}頭・{len(mine)}走", "",
         "⚠ どの表も「産駒 ｜ 同じ条件の全馬」。4コーナーの位置は結果の値。JRAだけ。単回は件数が少ないと偶然が大きい。", ""]
    J = {}

    def sec(title, key, pool, keyf, order=None, minn=20, sort=None, top=None):
        """pool（全馬）を keyf で分け、産駒と全馬を並べる"""
        L.append(f"## {title}"); J[key] = {}
        tm = dict(table([r for r in pool if r.get("父") == SIRE], keyf, order=order, minn=minn, sort=sort, top=top))
        ta = dict(table(pool, keyf))
        for k in tm:
            L.append(f"- {k}: {tm[k].row()} ｜ 全馬 {ta[k].row()}"); J[key][str(k)] = dict(sire=tm[k].d(), all=ta[k].d())
        L.append("")

    surf = [r for r in rows if r["surf"] == S]
    sec("①芝とダート", "surf", rows, lambda r: {"芝": "芝", "ダ": "ダート"}.get(r["surf"]), order=["芝", "ダート"])
    sec(f"②年ごと（{sname}）", "year", surf, lambda r: r["date"][:4], order=[str(y) for y in range(2016, 2027)])
    sec(f"②b 年ごと（{sname}・オープンと重賞）", "year_op", [r for r in surf if cls_of(r.get("条件")) == "オープン・重賞"], lambda r: r["date"][:4], order=[str(y) for y in range(2016, 2027)], minn=5)
    sec(f"③距離（{sname}）", "dist", surf, dband, order=DB)
    sec(f"③b 距離（{sname}・2023年〜）", "dist_rec", [r for r in surf if r["date"] >= "20230101"], dband, order=DB)
    sec(f"④競馬場（{sname}）", "venue", surf, lambda r: r["競馬場"], sort="top3")
    sec(f"④b 競馬場（{sname}1700〜1900m）", "venue_mid", [r for r in surf if 1700 <= r["m"] <= 1900], lambda r: r["競馬場"], sort="top3")
    sec(f"⑤クラス（{sname}）", "cls", surf, lambda r: cls_of(r.get("条件")), order=CLS)
    sec(f"⑥年齢（{sname}）", "age", surf, age, order=["2歳", "3歳", "4歳", "5歳", "6歳以上"])
    sec(f"⑥b 性（{sname}）", "sex", surf, sex, order=["牡馬", "牝馬", "せん馬"])
    sec(f"⑦馬場状態（{sname}）", "going", surf, lambda r: r.get("馬場状態") or None, order=["良", "稍重", "重", "不良"])
    sec(f"⑧4コーナーの位置（{sname}・結果の値）", "c4", surf, c4band, order=C4)
    sec(f"⑨馬体重（{sname}）", "bw", surf, bwband, order=BW)
    sec(f"⑩人気ごと（{sname}）", "pop", surf, popband, order=PB)
    sec(f"⑩b 人気ごと（{sname}1700〜1900m）", "pop_mid", [r for r in surf if 1700 <= r["m"] <= 1900], popband, order=PB)
    sec(f"⑪母の父（{sname}・40走以上・3着内率順）", "bms", surf, lambda r: r.get("母父") or None, minn=40, sort="top3", top=12)
    sec(f"⑪b 前走からの間隔（{sname}）", "gap", surf, lambda r: None if r.get("中日数") in (None, "") else ("〜20日" if int(r["中日数"]) <= 20 else "21〜41日" if int(r["中日数"]) <= 41 else "42〜90日" if int(r["中日数"]) <= 90 else "91日〜"), order=["〜20日", "21〜41日", "42〜90日", "91日〜"])

    # 指定のコース
    V, M = a.venue, a.dist
    cs = [r for r in surf if r["競馬場"] == V and r["m"] == M]
    sec(f"★{V}{sname}{M}m（通算）", "course", cs, lambda r: "通算", minn=1)
    sec(f"★{V}{sname}{M}m（年ごと）", "course_year", cs, lambda r: r["date"][:4], minn=5)
    sec(f"★{V}{sname}{M}m（クラス）", "course_cls", cs, lambda r: cls_of(r.get("条件")), order=CLS, minn=5)
    sec(f"★{V}{sname}{M}m（人気）", "course_pop", cs, popband, order=PB, minn=5)
    sec(f"★{V}{sname}{M}m（4コーナーの位置）", "course_c4", cs, c4band, order=C4, minn=5)

    # ⑫ ほかの種牡馬との順位
    def rank(title, key, pool, minn):
        tb = table(pool, lambda r: r.get("父") or None, minn=minn)
        L.append(f"## {title}（{minn}走以上・{len(tb)}頭）"); J[key] = {}
        for nm, f in (("勝率", lambda g: g.w / g.n), ("3着内率", lambda g: g.p / g.n), ("単勝回収率", lambda g: g.ret / g.n), ("勝ち数", lambda g: g.w)):
            o = sorted(tb, key=lambda kv: -f(kv[1]))
            pos = next((i + 1 for i, (k, _) in enumerate(o) if k == SIRE), None)
            L.append(f"- {nm}: {SIRE}は{pos}位／上位8頭 " + "、".join(f"{k}（{g.row()}）" for k, g in o[:8]))
            J[key][nm] = dict(pos=pos, of=len(tb), top=[dict(sire=k, **g.d(), wins=g.w) for k, g in o[:10]])
        L.append("")
    rec = [r for r in surf if r["date"] >= "20230101"]
    rank(f"⑫種牡馬の順位: {sname}全体（2023年〜）", "rank_all", rec, 300)
    rank(f"⑫種牡馬の順位: {sname}1700〜1900m（2023年〜）", "rank_mid", [r for r in rec if 1700 <= r["m"] <= 1900], 150)
    rank(f"⑫種牡馬の順位: {sname}のオープン・重賞（2023年〜）", "rank_op", [r for r in rec if cls_of(r.get("条件")) == "オープン・重賞"], 40)
    rank(f"⑫種牡馬の順位: {V}{sname}{M}m（2023年〜）", "rank_course", [r for r in rec if r["競馬場"] == V and r["m"] == M], 40)

    # ⑬ オープン・重賞の3着内
    ms = [r for r in mine if r["surf"] == S]
    op = sorted([r for r in ms if cls_of(r.get("条件")) == "オープン・重賞" and r["着順int"] <= 3 and r.get("レース名")], key=lambda r: r["date"])
    L.append(f"## ⑬{sname}のオープン・重賞で3着以内（{len(op)}回・新しい順に60）")
    J["op_top3"] = []
    for r in op[::-1][:60]:
        L.append(f"- {r['date']} {r['レース名']}（{r['競馬場']}{r['距離']}・{r.get('馬場状態')}）{r['馬名']} {r['着順int']}着 {r['人気']}番人気 通過{r.get('コーナー通過')}")
        J["op_top3"].append(dict(date=r["date"], race=r["レース名"], venue=r["競馬場"], dist=r["距離"], horse=r["馬名"], pos=r["着順int"], pop=int(r["人気"])))
    L.append("")

    # ⑭ 産駒ごと（そのsurfの勝ち数順）
    by = collections.defaultdict(list)
    for r in ms: by[r["馬名"]].append(r)
    hs = sorted(by.items(), key=lambda kv: (-sum(1 for r in kv[1] if r["着順int"] == 1), -len(kv[1])))[:25]
    L.append(f"## ⑭産駒ごと（{sname}の勝ち数順・JRAだけ）"); J["horses_top"] = []
    for nm, rs in hs:
        w = sum(1 for r in rs if r["着順int"] == 1); p = sum(1 for r in rs if r["着順int"] <= 3)
        L.append(f"- {nm}: {len(rs)}走 {w}勝 3着内{p}回（母の父 {rs[-1].get('母父')}・{rs[-1].get('性齢')}・最後 {rs[-1]['date']}）")
        J["horses_top"].append(dict(horse=nm, n=len(rs), wins=w, top3=p, bms=rs[-1].get("母父")))
    L.append("")

    # ⑮ 指定した馬
    if a.horses:
        L.append("## ⑮指定した馬の全成績（JRAだけ）"); J["horses"] = {}
        for nm in [h.strip() for h in a.horses.split(",") if h.strip()]:
            rs = sorted([r for r in rows if r["馬名"] == nm], key=lambda r: r["date"])
            L.append(f"### {nm}（父{rs[-1].get('父') if rs else '?'}・母の父{rs[-1].get('母父') if rs else '?'}・{len(rs)}走）")
            J["horses"][nm] = []
            for r in rs:
                L.append(f"- {r['date']} {r['レース名'] or cls_of(r.get('条件'))} {r['競馬場']}{r['距離']}・{r.get('馬場状態')} {r['着順int']}着（{r['人気']}人気・{r['n']}頭・通過{r.get('コーナー通過')}・上がり{r.get('後3F')}・{r.get('馬体重')}・{r.get('騎手')}）")
                J["horses"][nm].append(dict(date=r["date"], race=r["レース名"] or cls_of(r.get("条件")), venue=r["競馬場"], dist=r["距離"], going=r.get("馬場状態"), pos=r["着順int"], pop=int(r["人気"]), n=r["n"], pas=r.get("コーナー通過"), bw=r.get("馬体重")))
            L.append("")

    # ⑯ 総合（芝・ダートをまたぐ・2026-12-02 追加: 1本の学習用の特集にするため）
    def grade(r):
        m = re.match(r"(G[123])\b", str(r.get("条件") or "")); return m.group(1) if m else None
    sd = lambda r: {"芝": "芝", "ダ": "ダート"}.get(r["surf"])
    sec("⑯a 芝・ダート×距離（勝率順）", "all_dist", rows, lambda r: sd(r) and f"{sd(r)} {dband(r)}", minn=100, sort="win")
    sec("⑯b 芝・ダート×競馬場（勝率順・150走以上）", "all_venue", rows, lambda r: sd(r) and f"{r['競馬場']} {sd(r)}", minn=150, sort="win")
    sec("⑯c コースごと（勝率順・60走以上・上位15）", "all_course", rows, lambda r: sd(r) and f"{r['競馬場']}{sd(r)}{r['m']}m", minn=60, sort="win", top=15)
    sec("⑯c2 コースごと（3着内率順・60走以上・上位15）", "all_course_top3", rows, lambda r: sd(r) and f"{r['競馬場']}{sd(r)}{r['m']}m", minn=60, sort="top3", top=15)
    sec("⑯d 重賞の格ごと", "grade", [r for r in rows if grade(r)], lambda r: f"{sd(r)} {grade(r)}", minn=1)
    sec("⑯e クラス（芝・ダート合計）", "all_cls", rows, lambda r: cls_of(r.get("条件")), order=CLS)
    sec("⑯f 年齢（芝・ダート合計）", "all_age", rows, age, order=["2歳", "3歳", "4歳", "5歳", "6歳以上"])
    sec("⑯g 性（芝・ダート合計）", "all_sex", rows, sex, order=["牡馬", "牝馬", "せん馬"])
    sec("⑯h 4コーナーの位置（芝・ダート合計・結果の値）", "all_c4", rows, c4band, order=C4)
    sec("⑯i 馬体重（芝・ダート合計）", "all_bw", rows, bwband, order=BW)
    sec("⑯j 年ごと（芝・ダート合計）", "all_year", rows, lambda r: r["date"][:4], order=[str(y) for y in range(2016, 2027)])
    sec("⑯j2 馬場状態（ダート）", "going_dirt", [r for r in rows if r["surf"] == "ダ"], lambda r: r.get("馬場状態") or None, order=["良", "稍重", "重", "不良"])
    sec("⑯j3 馬場状態（芝）", "going_turf", [r for r in rows if r["surf"] == "芝"], lambda r: r.get("馬場状態") or None, order=["良", "稍重", "重", "不良"])
    sec("⑯p 芝の距離（mごと・100走以上）", "turf_m", [r for r in rows if r["surf"] == "芝"], lambda r: f"{r['m']}m", minn=100, sort="win")
    kon = lambda r: "根幹距離（1200・1600・2000・2400m）" if r["m"] in (1200, 1600, 2000, 2400) else "非根幹距離（1400・1800・2200・2500mなど）"
    sec("⑯p2 芝の根幹距離と非根幹距離（1400m以上）", "turf_kon", [r for r in rows if r["surf"] == "芝" and r["m"] >= 1400], kon, minn=1)
    sec("⑯p3 芝の根幹距離と非根幹距離（重賞）", "turf_kon_g", [r for r in rows if r["surf"] == "芝" and grade(r)], kon, minn=1)
    gw = sorted([r for r in mine if grade(r) and r["着順int"] == 1], key=lambda r: r["date"])
    L.append(f"## ⑯k 重賞の勝ち（中央だけ・{len(gw)}勝）"); J["graded_wins"] = []
    for r in gw:
        L.append(f"- {r['date']} {grade(r)} {r['レース名']}（{r['競馬場']}{r['距離']}）{r['馬名']} {r['人気']}番人気")
        J["graded_wins"].append(dict(date=r["date"], grade=grade(r), race=r["レース名"], venue=r["競馬場"], dist=r["距離"], horse=r["馬名"], pop=int(r["人気"])))
    L.append("")
    g1 = sorted([r for r in mine if grade(r) == "G1" and r["着順int"] <= 3], key=lambda r: r["date"])
    L.append(f"## ⑯l G1で3着以内（中央だけ・{len(g1)}回／G1出走 {sum(1 for r in mine if grade(r) == 'G1')}回）"); J["g1_top3"] = []
    for r in g1:
        L.append(f"- {r['date']} {r['レース名']}（{r['競馬場']}{r['距離']}）{r['馬名']} {r['着順int']}着 {r['人気']}番人気")
        J["g1_top3"].append(dict(date=r["date"], race=r["レース名"], venue=r["競馬場"], dist=r["距離"], horse=r["馬名"], pos=r["着順int"], pop=int(r["人気"])))
    L.append("")
    cnt = collections.Counter(r["レース名"] for r in gw)
    L.append("## ⑯m 重賞ごとの勝ち数（2勝以上）: " + "、".join(f"{k} {v}勝" for k, v in cnt.most_common() if v >= 2)); L.append("")
    J["graded_by_race"] = dict(cnt.most_common())
    gd = collections.Counter(f"{sd(r)} {dband(r)}" for r in gw); gv = collections.Counter(r["競馬場"] for r in gw)
    L.append("## ⑯m2 重賞の勝ちの内訳: 距離 " + "、".join(f"{k} {v}勝" for k, v in gd.most_common()) + "／競馬場 " + "、".join(f"{k} {v}勝" for k, v in gv.most_common())); L.append("")
    J["graded_by_dist"] = dict(gd.most_common()); J["graded_by_venue"] = dict(gv.most_common())
    ba = collections.defaultdict(list)
    for r in mine: ba[r["馬名"]].append(r)
    def card(nm, rs):
        rs = sorted(rs, key=lambda r: r["date"]); gs = [r for r in rs if grade(r)]
        return dict(horse=nm, sexage=rs[-1].get("性齢"), bms=rs[-1].get("母父"), stable=rs[-1].get("厩舎"), n=len(rs), wins=sum(r["着順int"] == 1 for r in rs), top3=sum(r["着順int"] <= 3 for r in rs),
                    turf=sum(r["surf"] == "芝" for r in rs), dirt=sum(r["surf"] == "ダ" for r in rs), last=rs[-1]["date"],
                    g_wins=[f"{r['date'][:4]}年 {r['レース名']}（{grade(r)}）" for r in gs if r["着順int"] == 1],
                    g1_place=[f"{r['date'][:4]}年 {r['レース名']} {r['着順int']}着" for r in gs if grade(r) == "G1" and 2 <= r["着順int"] <= 3],
                    g_place=sum(1 for r in gs if 2 <= r["着順int"] <= 3))
    cards = [card(nm, rs) for nm, rs in ba.items()]
    key = lambda c: (-sum(3 if "G1" in g else 2 if "G2" in g else 1 for g in c["g_wins"]) - 0.5 * len(c["g1_place"]) - 0.1 * c["g_place"], -c["wins"])
    for title, k, cs in (("⑯n 主な子（重賞の実績順・全期間）", "stars_all", sorted(cards, key=key)[:30]), (f"⑯o いま走っている主な子（最後の出走が{a.recent}以降・重賞の実績順）", "stars_now", sorted([c for c in cards if c["last"] >= a.recent], key=key)[:30])):
        L.append(f"## {title}"); J[k] = cs
        for c in cs:
            L.append(f"- {c['horse']}（{c['sexage']}・母の父 {c['bms']}・{c['n']}走{c['wins']}勝・芝{c['turf']}走 ダート{c['dirt']}走・最後 {c['last']}）重賞勝ち: {'、'.join(c['g_wins']) or 'なし'}／G1の2・3着: {'、'.join(c['g1_place']) or 'なし'}／重賞2・3着 {c['g_place']}回")
        L.append("")
    J["meta"] = dict(first=min(r["date"] for r in mine), last=max(r["date"] for r in mine), horses=len(set(r.get("horse_id") or r["馬名"] for r in mine)), runs=len(mine),
                     wins=sum(r["着順int"] == 1 for r in mine), winners=len(set(r["馬名"] for r in mine if r["着順int"] == 1)), graded_wins=len(gw), g1_wins=sum(1 for r in gw if grade(r) == "G1"), graded_winners=len(set(r["馬名"] for r in gw)))
    L.append(f"## 全体: {J['meta']}"); L.append("")

    OUT.mkdir(exist_ok=True)
    tag = "" if S == "ダ" else "_芝"
    (OUT / f"{SIRE}{tag}.md").write_text("\n".join(L), encoding="utf-8")
    (OUT / f"{SIRE}{tag}.json").write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()

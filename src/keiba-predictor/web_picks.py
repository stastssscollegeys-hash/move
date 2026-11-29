# -*- coding: utf-8 -*-
"""web_picks.py — 当日朝の「期待値の取れる注目レース」選び・印・買い目の比較（2026-11-08 新設・Web版）

流れ（SKILL §3f）: web_live.py（当日朝に再実行）→ このスクリプト → web_facts/web_recent/course_profile → build_picks2_{日付}.py → 画像 → 下書き
  python web_picks.py --date 20261108 --rank                 # 全レースを ◎の「モデル÷市場」順に並べる（発走 --after 以降）
  python web_picks.py --date 20261108 --race 福島7 東京12 …  # 印と、印と一致する買い目の候補を実オッズで比べる
出力: 標準出力と {OUT}/{日付}_web_picks.json（印・候補の買い目・採用）

印の付け方（SKILL §2）: ◎=勝つ確率8%以上で最も割安／○▲=5%以上で割安な順／1〜3番人気で印のない馬は必ず△（印なしで切らない）。
買い目の採用: 印の馬だけで組んだ候補（ワイド◎流し・◎流し+相手同士・印BOX・馬連◎流し・3連複など）と web_frontier の自動候補から、
  的中率35%以上・最小戻り1倍以上（ガミなし）の中で期待回収率（モデル）が最大。無ければ下限を30%に下げる。採用は印と買い目の馬が一致するものだけ。
検査（2026-11-14）: 採用が全点◎がらみなら警告と次点（印同士の組を含む形）を出す。入れ替えるかは人が決める。
  △同士のワイドを含む形は採用しない（他に形が無いときだけ）。保険は「◎流し＋○-▲」の1点が基本（mark_pair_test.py・SKILL §2「印と組の成績」）。
  印の付け方は変えない（mark_rule_test.py で10通り比べて現行が回収率最良。休み明けを◎から外しても良くならない）。
注意: 朝のオッズは薄い。期待回収率が1を大きく超える組は歪みの可能性。投稿には「朝のオッズで計算・発走までに変わる」と書く。
"""
import argparse
import itertools
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
import web_frontier as F
import web_live as WL


# 2026-11-26 試行 v5.4-A1（ユーザー指示「予想の方法まで根本から見直す」・docs/keiba_method_review_20261126.md）
#   Web版7日・206Rで、◎（割安さ1位）は 勝22%・3着内44%。モデル確率1位（P）は 勝33%・3着内62%。◎とPが別の馬の124Rでは ◎の3着内は32%だけ。
#   → 割安でも「来る見込みがPの7割に届かない馬」は軸にしない（◎＝P にして、割安な馬は○に下げる）。割安さの順は○▲に残す。
#   🔴 同日夜に10年で検証: ◎単勝 91.4%→84.9%・ワイド◎流し 88.7%→84.7%（的中 44.5%→53.7%）＝回収率は下がる。既定は以前の付け方（v53）のまま。
#   KEIBA_AXIS=p70 でこの付け方（当たる頻度を上げたいとき用・二軸と同じ扱い）。前向き台帳は N1・N2・NW で p70 を数え続ける。
AXIS_MIN = 0.70


def marks_of_v53(race):
    hs = sorted([h for h in race["horses"] if h.get("odds")], key=lambda h: h["odds"])
    for i, h in enumerate(hs):
        h["pop"] = i + 1
    ratio = lambda h: h["p_model"] / h["p_market"]
    c = [h for h in hs if h["p_model"] >= .08]
    if not c:
        return hs, []
    hon = max(c, key=ratio)
    rest = sorted([h for h in hs if h["p_model"] >= .05 and h is not hon], key=lambda h: -ratio(h))
    marks = [("◎", hon)] + list(zip(("○", "▲"), rest[:2]))
    used = {h["uma"] for _, h in marks}
    for h in hs[:3]:
        if h["uma"] not in used:
            marks.append(("△", h)); used.add(h["uma"])
    return hs, marks



def value_ratio(race):
    """レースの「割安さ」＝以前の◎（確率8%以上で最も割安な馬）のモデル÷市場。買う強さ（見送り／通常／単勝本線）はこの数字で決める"""
    hs, mk = marks_of_v53(race)
    return (mk[0][1]["p_model"] / mk[0][1]["p_market"]) if mk else 0.0


def marks_of(race, axis=None):
    import os
    axis = axis or os.environ.get("KEIBA_AXIS", "v53")     # 2026-11-26 夜: 10年25,440Rで p70 は回収率が約4pt下がる（mark_rule_test.py K）→ 既定は以前の付け方に戻した。KEIBA_AXIS=p70 で「当たる頻度を上げる形」
    hs, mk = marks_of_v53(race)
    if not mk or axis == "v53":
        return hs, mk
    hon = mk[0][1]; P = max(hs, key=lambda h: h.get("p_model") or 0)
    if P is hon or hon["p_model"] >= AXIS_MIN * P["p_model"]:
        return hs, mk
    ratio = lambda h: h["p_model"] / h["p_market"]
    rest = [hon] + sorted([h for h in hs if h["p_model"] >= .05 and h is not hon and h is not P], key=lambda h: -ratio(h))
    marks = [("◎", P)] + list(zip(("○", "▲"), rest[:2]))
    used = {h["uma"] for _, h in marks}
    for h in hs[:3]:
        if h["uma"] not in used:
            marks.append(("△", h)); used.add(h["uma"])
    return hs, marks


def rank(d, after):
    rows = []
    for k, r in d.items():
        if r["start"] < after or not r["horses"]:
            continue
        hs, mk = marks_of(r)
        if not mk:
            continue
        h = mk[0][1]
        rows.append((value_ratio(r), k, r, h, sum(x.get("new", False) for x in hs)))   # 2026-11-26: 強さは「レースの割安さ」（以前の◎の比）で決める
    rows.sort(key=lambda x: -x[0])
    for ra, k, r, h, nn in rows:
        print(f"{k:5} {r['start']:>5} {r['title'][:14]:14} {r['dist']:7} {r['n']:2}頭 新馬{nn:2} ◎{h['uma']}{h['name'][:8]} {h['pop']}人 {h['odds']}倍 "
              f"勝{h['p_model']*100:.1f}%/市{h['p_market']*100:.1f}% 比{ra:.2f} " + ("★単勝本線" if ra >= 1.30 else "通常" if ra >= 1.15 else "×見送り"))


def evaluate(k, r):
    hs, marks = marks_of(r)
    M = [h["uma"] for _, h in marks]
    H = M[0]
    o = [u for u in M if u != H]
    ex = {"ワイド◎流し": [("ワイド", (H, x)) for x in o],
          "ワイド印BOX": [("ワイド", c) for c in itertools.combinations(M, 2)],
          "馬連◎流し": [("馬連", (H, x)) for x in o],
          "3連複◎軸": [("3連複", (H,) + c) for c in itertools.combinations(o, 2)]}
    if len(M) <= 5:
        ex["3連複印BOX"] = [("3連複", c) for c in itertools.combinations(M, 3)]
    if len(o) >= 2:
        ex["馬連◎流し+ワイド◎流し"] = ex["馬連◎流し"] + ex["ワイド◎流し"]
    if len(o) >= 3:                                            # 2026-11-14: 保険は○-▲の1点（mark_pair_test: ◎流し88.7%→＋○-▲で87.3%・何か当たる44→54%）
        ex["ワイド◎流し+○▲"] = ex["ワイド◎流し"] + [("ワイド", (o[0], o[1]))]
    for a in itertools.combinations(o, 3):                    # ◎流し＋相手3頭どうしのワイド（11/8 福島7・8・11で採用）
        ex["ワイド◎流し+相手(" + ",".join(map(str, a)) + ")"] = ex["ワイド◎流し"] + [("ワイド", c) for c in itertools.combinations(a, 2)]
    for ax in o:                                               # 軸を本命と決めない（K13）: 3着内の見込みが高い印の馬を軸に印へ馬連
        ex[f"馬連{ax}軸→印"] = [("馬連", (ax, x)) for x in M if x != ax]
    best, rows, t3, order = F.run(r, extra=ex, verbose=False)
    idx = {h["uma"]: i for i, h in enumerate(r["horses"])}
    Ms = set(M)
    ok = lambda x: {u for _, c, _ in x["pts"] for u in c} == Ms
    pick = None
    D = {h["uma"] for m, h in marks if m == "△"}               # △＝1〜3番人気で割安でない馬
    dd = lambda x: any(t == "ワイド" and set(c) <= D for t, c, _ in x["pts"])   # △同士のワイド（10年で回収71.6%・前後半とも最下位）
    for lo, nodd in ((0.35, True), (0.30, True), (0.35, False), (0.30, False)):
        good = [x for x in rows if ok(x) and x["hit"] >= lo and x["minret"] >= 1.0 and not (nodd and dd(x))]
        if good:
            pick = max(good, key=lambda x: x["evp"]); break
    print("■", k, r["title"], r["start"], r["dist"], r["baba"], f"{r['n']}頭")
    for mk, h in marks:
        print(f"  {mk} {h['uma']:2} {h['name'][:10]:10} {h['pop']}人 {h['odds']:5}倍 勝{h['p_model']*100:4.1f}%/市{h['p_market']*100:4.1f}% "
              f"比{h['p_model']/h['p_market']:.2f} 3着内{t3[idx[h['uma']]]*100:3.0f}% {h['jockey']}/{h['trainer']}")
    for x in sorted([x for x in rows if ok(x)], key=lambda x: -x["evp"])[:6]:
        print("   %-24s %2d点 %6d円 的中%5.1f%% 期待(モデル)%.2f 期待(市場)%.2f 最小戻り%.2f" % (x["name"], len(x["pts"]), x["tot"], x["hit"] * 100, x["evp"], x["evq"], x["minret"]))
    if pick:
        print("  → 採用:", pick["name"], " / ".join(f"{t}{'-'.join(map(str, c))} {s}円" for t, c, s in pick["pts"]),
              f"| 的中{pick['hit']*100:.0f}% 期待{pick['evp']:.2f} 最小{pick['minret']:.1f}倍")
        if all(H in c for _, c, _ in pick["pts"]):             # 2026-11-14: 全点が◎がらみ＝◎が飛ぶと全滅（福島6R ○1着▲3着で0円）
            alt = [x for x in rows if ok(x) and x["minret"] >= 1.0 and any(H not in c for _, c, _ in x["pts"])]
            print("  ⚠ 全点が◎がらみ（◎が3着を外すと全滅）。印同士の組を含む次点:")
            for x in sorted(alt, key=lambda x: -x["evp"])[:3]:
                print("     %-24s %2d点 的中%5.1f%% 期待(モデル)%.2f 最小戻り%.2f" % (x["name"], len(x["pts"]), x["hit"] * 100, x["evp"], x["minret"]))
    else:
        print("  → 採用なし（的中30%以上・ガミなしの形が無い）＝注目レースから外す候補")
    return dict(race={kk: r[kk] for kk in r if kk != "horses"},
                marks=[dict(mark=m, uma=h["uma"], name=h["name"], pop=h["pop"], odds=h["odds"], p_model=h["p_model"], p_market=h["p_market"],
                            top3=round(float(t3[idx[h["uma"]]]), 3), jockey=h["jockey"], trainer=h["trainer"]) for m, h in marks],
                pick=pick and dict(name=pick["name"], pts=pick["pts"], tot=pick["tot"], hit=pick["hit"], evp=pick["evp"], evq=pick["evq"], minret=pick["minret"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--rank", action="store_true")
    ap.add_argument("--after", default="12:00", help="--rank でこの時刻以降の発走だけ")
    ap.add_argument("--race", nargs="*", default=[])
    a = ap.parse_args()
    d = json.load(open(WL.OUT / f"{a.date}_web_probs.json", encoding="utf-8"))
    print("オッズ取得:", d.get("made_at"))
    if a.rank:
        rank(d["races"], a.after)
    out = {}
    for k in a.race:
        out[k] = evaluate(k, d["races"][k]); print()
    if out:
        p = WL.OUT / f"{a.date}_web_picks.json"
        json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
        print("保存:", p)


if __name__ == "__main__":
    main()


# ───── 穴党版の「穴の期待度」（2026-11-28 改訂・SKILL §3m／§0d）─────
# 10年・全馬（odds_band_baseline_test.py）: 割安さ1.30以上×単勝15〜50倍 118.6%／×5〜15倍 107.0%／×50倍以上 71.4%
#   1.15〜1.30 は 90〜96%／1.00〜1.15 は 83〜88%（50倍以上は77%）／単勝100倍以上は全体で49%
# → 期待度は「割安さ」と「単勝オッズの帯」の両方で決める。割安さ1.15未満は5まで・予算2,000円まで。単勝100倍以上は軸にしない。
def ana_level(ratio, odds, p_model=None, flag_score=0.0):
    """穴◎の（期待度1〜10, 予算, 一言）。ratio＝モデル確率÷市場確率、odds＝単勝、p_model＝勝つ確率（0〜1）、flag_score＝web_hypo_flags の合計（同点のときだけ使う）"""
    if ratio >= 1.30:
        lv = 10 if (ratio >= 1.50 and 15 <= odds < 50) else 9 if 15 <= odds < 50 else 8 if odds < 15 else 5
    elif ratio >= 1.15:
        lv = 7 if odds < 50 else 5
    elif ratio >= 1.00:
        lv = 5 if odds < 50 else 4
    elif ratio >= 0.95:
        lv = 4
    elif ratio >= 0.90:
        lv = 3
    elif ratio >= 0.80:
        lv = 2
    else:
        lv = 1
    if p_model is not None and p_model < .02:
        lv = max(1, lv - 1)
    if lv == 5 and flag_score >= .10 and ratio >= 1.05 and odds < 50:      # 目印が買い側に2つ分以上＋割安さ1.05以上なら6（予算は3,000円）
        lv = 6
    bud = {10: 5000, 9: 5000, 8: 5000, 7: 4000, 6: 3000, 5: 2000, 4: 2000, 3: 1000, 2: 1000, 1: 1000}[lv]
    note = ("本命級の穴です（10年の検証で、この帯は単勝が100%を超えています）。" if lv >= 8 else
            "人気よりは来そうと出ています。本命級の穴（8以上）ではありません。" if lv >= 6 else
            "期待度5は「人気どおりで、得も損もない線」です。金額は小さくしています。" if lv == 5 else
            "今回は参考です（狙える穴が少ないレース）。金額を小さくしています。")
    return lv, bud, note


def ana_candidates(horses, exclude=()):
    """穴◎の候補（6番人気以下・勝つ確率2%以上・単勝100倍未満）を割安さの高い順に。horses は marks_of が返す形（pop・odds・p_model・p_market 入り）"""
    c = [h for h in horses if h["uma"] not in exclude and h.get("pop", 0) >= 6 and h["p_model"] >= .02 and (h.get("odds") or 999) < 100]
    return sorted(c, key=lambda h: -h["p_model"] / h["p_market"])


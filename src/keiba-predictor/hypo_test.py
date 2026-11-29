# -*- coding: utf-8 -*-
"""hypo_test.py — ネットで言われる「買いの目印・消しの目印」を、10年の全出走でまとめて測る（2026-11-28 新設）

きっかけ: 2026-11-28 ユーザー指示「的中率・回収率の高い人が何に着目しているかを広く集めて、予想と買い目に反映する」。
測り方: 目印に当てはまる馬を全部100円ずつ買ったとして、単勝回収率・複勝回収率と、
  「勝った数 ÷ オッズから見込まれる勝ち数」（=A/E。1.00なら人気どおり。市場が見落としていれば1より大きい）を、前半（〜2022）／後半（2023〜）で出す。
  基準線は全馬の単勝 約73%・複勝 約73%（人気薄を含む全馬）／オッズ帯ごとの基準線は odds_band_baseline_test.py。
読み方: 🔴 目印の多くは市場が織り込み済み（A/E≒1）。「前半・後半とも A/E が同じ向きに5%以上ずれ、各1,000頭以上」のものだけを候補と呼ぶ。
  候補＝すぐ採用ではない。確率のモデルに入れるなら ev_engine.py --walk、買い目に使うなら前向き台帳で確かめる（SKILL §2）。
  前走の情報は、その馬の1つ前の出走（JRAだけ）。脚質は通過順から付け直す（最初のコーナー2番手以内＝逃げ）。
  python hypo_test.py            # 全部
  python hypo_test.py 短縮 騎手    # 名前に含む目印だけ
"""
import collections, json, re, sys

sys.stdout.reconfigure(encoding="utf-8")
import combo_backtest as C
import ev_engine as E

OUT = E.DB / "hypo_test_results.json"
FOREIGN = re.compile(r"[A-Za-zＡ-Ｚ]\.|ルメール|デムーロ|モレイラ|レーン|ムーア|マーカンド|ビュイック|スミヨン|バルザローナ|ドイル|キング|プーシャン|シュタルケ|マーフィー")


def f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def bw(s):
    m = re.match(r"(\d+)\(([+-]?\d+)\)", str(s or ""))
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def corners(s):
    try:
        return [int(x) for x in str(s or "").split("-") if x.strip().isdigit()]
    except ValueError:
        return []


def cls(r):
    c = str(r.get("条件") or "") + str(r.get("レース名") or "")
    for k, v in (("新馬", 0), ("未勝利", 1), ("1勝", 2), ("500万", 2), ("2勝", 3), ("1000万", 3), ("3勝", 4), ("1600万", 4)):
        if k in c:
            return v
    return 5


def prep():
    rows = E.load_rows()
    byrace = collections.defaultdict(list)
    for r in rows:
        byrace[r["race_id"]].append(r)
    for rid, L in byrace.items():
        ts = [E.sec(x.get("タイム")) for x in L if str(x.get("着順int") or "") == "1"]
        wt = ts[0] if ts and ts[0] else None
        n = len(L)
        t2 = sorted(E.sec(x.get("タイム")) for x in L if E.sec(x.get("タイム")))
        w2 = (t2[1] - t2[0]) if len(t2) >= 2 else None       # 1着と2着のタイム差
        f3, b3 = f(L[0].get("前3F_レース")), f(L[0].get("後3F_レース"))
        for x in L:
            x["_w2"] = w2; x["_pace"] = (f3 - b3) if (f3 and b3) else None   # マイナス＝前半が速い
            t = E.sec(x.get("タイム"))
            x["_td"] = (t - wt) if (t and wt) else None
            x["_n"] = n
            x["_fin"] = int(x["着順int"]) if str(x.get("着順int") or "").isdigit() else None
            x["_pop"] = int(x["人気"]) if str(x.get("人気") or "").isdigit() else None
            x["_odds"] = f(x.get("単勝オッズ"))
            x["_m"] = E.meters(x.get("距離")); x["_s"] = E.surf(x.get("距離"))
            c = corners(x.get("コーナー通過")); x["_c1"] = c[0] if c else None; x["_c4"] = c[-1] if c else None
            x["_w"], x["_dw"] = bw(x.get("馬体重")); x["_kin"] = f(x.get("斤量_kg")); x["_cls"] = cls(x)
            x["_l3r"] = int(x["後3F順位"]) if str(x.get("後3F順位") or "").isdigit() else None
            x["_age"] = int(re.sub(r"\D", "", str(x.get("性齢") or "0")) or 0); x["_sex"] = str(x.get("性齢") or " ")[0]
    byh = collections.defaultdict(list)
    for r in rows:
        if r.get("horse_id"):
            byh[r["horse_id"]].append(r)
    for L in byh.values():
        L.sort(key=lambda x: x["date"])
        for i, x in enumerate(L):
            x["_p"] = L[i - 1] if i else None; x["_pp"] = L[i - 2] if i >= 2 else None; x["_k"] = i
            x["_nx"] = L[i + 1] if i + 1 < len(L) else None
            past = [y for y in L[max(0, i - 5):i] if y.get("_odds") and y.get("_fin")]
            x["_res"] = sum((y["_fin"] == 1) - 0.8 / y["_odds"] for y in past) if len(past) >= 3 else None       # 近5走の「勝ち − オッズから見込まれる勝ち」
            x["_res3"] = sum((y["_fin"] <= 3) - min(1.0, 2.4 / y["_odds"]) for y in past) if len(past) >= 3 else None  # 3着内版（見込みは粗い近似）
            x["_avgf"] = sum(y["_fin"] for y in past) / len(past) if len(past) >= 3 else None
            x["_gap"] = sum((y["_pop"] - y["_fin"]) / y["_n"] for y in past if y.get("_pop")) / len(past) if len(past) >= 3 else None  # （人気−着順）÷頭数 の平均
    for r in rows:                                   # レースレベル: 前走で一緒に走った馬の、その後の次走（今回の日付より前）の3着内率
        r["_lv"] = None; p = r.get("_p")
        if not p:
            continue
        nx = [y["_nx"] for y in byrace[p["race_id"]] if y is not p and y.get("_nx") and y["_nx"]["date"] < r["date"] and y["_nx"].get("_fin")]
        if len(nx) >= 5:
            r["_lv"] = sum(y["_fin"] <= 3 for y in nx) / len(nx)
            r["_lvw"] = sum(y["_fin"] == 1 for y in nx)
    return [r for r in rows if r["date"] >= "20170101" and r.get("_odds") and r.get("_fin")]


def P(r, k, d=None):
    p = r.get("_p")
    return p.get(k, d) if p else d


def days(r):
    p = r.get("_p")
    return (E._day(r["date"]) - E._day(p["date"])).days if p else None


H = {
    # ── 前走との違い
    "距離短縮 200m以上": lambda r: P(r, "_m") and r["_m"] and P(r, "_m") - r["_m"] >= 200 and P(r, "_s") == r["_s"],
    "距離短縮 400m以上": lambda r: P(r, "_m") and r["_m"] and P(r, "_m") - r["_m"] >= 400 and P(r, "_s") == r["_s"],
    "距離延長 200m以上": lambda r: P(r, "_m") and r["_m"] and r["_m"] - P(r, "_m") >= 200 and P(r, "_s") == r["_s"],
    "距離短縮×前走で4角3番手以内から負け": lambda r: P(r, "_m") and r["_m"] and P(r, "_m") - r["_m"] >= 200 and (P(r, "_c4") or 99) <= 3 and (P(r, "_fin") or 0) >= 4,
    "距離延長×前走上がり3位以内で負け": lambda r: P(r, "_m") and r["_m"] and r["_m"] - P(r, "_m") >= 200 and (P(r, "_l3r") or 99) <= 3 and (P(r, "_fin") or 0) >= 4,
    "芝→ダート": lambda r: P(r, "_s") == "芝" and r["_s"] == "ダ",
    "ダート→芝": lambda r: P(r, "_s") == "ダ" and r["_s"] == "芝",
    "同じ競馬場・同じ距離で前走3着内": lambda r: r.get("_p") and P(r, "競馬場") == r["競馬場"] and P(r, "距離") == r["距離"] and (P(r, "_fin") or 99) <= 3,
    # ── 間隔
    "連闘（中7日以内）": lambda r: days(r) is not None and days(r) <= 8,
    "中2週以内（9〜15日）": lambda r: days(r) is not None and 9 <= days(r) <= 15,
    "休み明け 90〜179日": lambda r: days(r) is not None and 90 <= days(r) < 180,
    "休み明け 180日以上": lambda r: days(r) is not None and days(r) >= 180,
    "叩き2戦目（前走が90日以上の休み明け）": lambda r: r.get("_p") and days(r) < 60 and r["_p"].get("_p") and (E._day(r["_p"]["date"]) - E._day(r["_p"]["_p"]["date"])).days >= 90,
    "叩き2戦目×前走6着以下": lambda r: r.get("_p") and days(r) < 60 and r["_p"].get("_p") and (E._day(r["_p"]["date"]) - E._day(r["_p"]["_p"]["date"])).days >= 90 and (P(r, "_fin") or 0) >= 6,
    # ── 前走の内容
    "前走1着（昇級初戦を含む）": lambda r: P(r, "_fin") == 1,
    "前走1着×クラスが上がった": lambda r: P(r, "_fin") == 1 and r["_cls"] > (P(r, "_cls") or 9),
    "前走2着": lambda r: P(r, "_fin") == 2,
    "前走 0.3秒以内の負け": lambda r: (P(r, "_fin") or 0) >= 2 and P(r, "_td") is not None and P(r, "_td") <= 0.3,
    "前走 2.0秒以上の大敗": lambda r: P(r, "_td") is not None and P(r, "_td") >= 2.0,
    "前走 10着以下": lambda r: (P(r, "_fin") or 0) >= 10,
    "前走1番人気で4着以下": lambda r: P(r, "_pop") == 1 and (P(r, "_fin") or 0) >= 4,
    "前走3番人気以内で6着以下": lambda r: (P(r, "_pop") or 99) <= 3 and (P(r, "_fin") or 0) >= 6,
    "前走10番人気以下で3着内": lambda r: (P(r, "_pop") or 0) >= 10 and (P(r, "_fin") or 99) <= 3,
    "前走 上がり最速で4着以下": lambda r: P(r, "_l3r") == 1 and (P(r, "_fin") or 0) >= 4,
    "前走 上がり最速": lambda r: P(r, "_l3r") == 1,
    "前走 逃げ（最初のコーナー2番手以内）で6着以下": lambda r: (P(r, "_c1") or 99) <= 2 and (P(r, "_fin") or 0) >= 6,
    "前走 4角先頭で負け": lambda r: P(r, "_c4") == 1 and (P(r, "_fin") or 0) >= 2,
    "前走 4角10番手以下から5着内": lambda r: (P(r, "_c4") or 0) >= 10 and (P(r, "_fin") or 99) <= 5,
    "前走 重・不良で6着以下→今回 良": lambda r: P(r, "馬場状態") in ("重", "不良") and (P(r, "_fin") or 0) >= 6 and r.get("馬場状態") == "良",
    "前走 16頭以上の外枠（7・8枠）で6着以下": lambda r: (P(r, "_n") or 0) >= 16 and str(P(r, "枠")) in ("7", "8") and (P(r, "_fin") or 0) >= 6,
    "2走前3着内→前走6着以下（一度の凡走）": lambda r: r.get("_pp") and (r["_pp"].get("_fin") or 99) <= 3 and (P(r, "_fin") or 0) >= 6,
    "2連勝中": lambda r: r.get("_pp") and r["_pp"].get("_fin") == 1 and P(r, "_fin") == 1,
    # ── レースレベル・人気超えの履歴（2026-11-28 リサーチの候補）
    "前走のレベル高（相手の次走3着内 40%以上）": lambda r: r.get("_lv") is not None and r["_lv"] >= .40,
    "前走のレベル高×前走4〜9着": lambda r: r.get("_lv") is not None and r["_lv"] >= .40 and 4 <= (P(r, "_fin") or 0) <= 9,
    "前走のレベル低（相手の次走3着内 10%以下）": lambda r: r.get("_lv") is not None and r["_lv"] <= .10,
    "前走のレベル低×前走3着内": lambda r: r.get("_lv") is not None and r["_lv"] <= .10 and (P(r, "_fin") or 99) <= 3,
    "前走の相手から次走の勝ち馬が2頭以上": lambda r: r.get("_lv") is not None and r.get("_lvw", 0) >= 2,
    "近5走 人気より勝っている（残差+0.3以上）": lambda r: r.get("_res") is not None and r["_res"] >= .3,
    "近5走 人気ほど勝っていない（残差-0.5以下）": lambda r: r.get("_res") is not None and r["_res"] <= -.5,
    "近5走 人気より着順が上（平均+0.1以上）": lambda r: r.get("_gap") is not None and r["_gap"] >= .1,
    "近5走 人気より着順が下（平均-0.2以下）": lambda r: r.get("_gap") is not None and r["_gap"] <= -.2,
    "近5走 3着内が人気より多い（+0.8以上）": lambda r: r.get("_res3") is not None and r["_res3"] >= .8,
    "近5走 3着内が人気より少ない（-0.8以下）": lambda r: r.get("_res3") is not None and r["_res3"] <= -.8,
    # ── 実戦家の言い分から（2026-11-28 リサーチ2本目）
    "近5走の平均着順が9着以下": lambda r: r.get("_avgf") is not None and r["_avgf"] >= 9,
    "近5走の平均着順が9着以下×単勝30倍未満": lambda r: r.get("_avgf") is not None and r["_avgf"] >= 9 and r["_odds"] < 30,
    "近5走の平均着順が3着以内": lambda r: r.get("_avgf") is not None and r["_avgf"] <= 3,
    "前走 タイム差なしで1着（接戦勝ち）": lambda r: P(r, "_fin") == 1 and P(r, "_w2") is not None and P(r, "_w2") <= 0.0,
    "前走 0.5秒以上の差で1着（楽勝）": lambda r: P(r, "_fin") == 1 and P(r, "_w2") is not None and P(r, "_w2") >= 0.5,
    "前走 1800m以上・前半が速い流れを逃げて負け": lambda r: (P(r, "_m") or 0) >= 1800 and (P(r, "_c1") or 99) <= 2 and P(r, "_pace") is not None and P(r, "_pace") <= -1.0 and (P(r, "_fin") or 0) >= 4,
    "前走 前半が速い流れ（前後半差-1.5秒以上）で先行して負け": lambda r: (P(r, "_c1") or 99) <= 4 and P(r, "_pace") is not None and P(r, "_pace") <= -1.5 and (P(r, "_fin") or 0) >= 4,
    "前走 遅い流れ（前後半差+1.5秒以上）で後ろから負け": lambda r: (P(r, "_c4") or 0) >= 8 and P(r, "_pace") is not None and P(r, "_pace") >= 1.5 and (P(r, "_fin") or 0) >= 4,
    "6歳以上×1勝クラス": lambda r: r["_age"] >= 6 and r["_cls"] == 2,
    "6歳以上（全クラス）": lambda r: r["_age"] >= 6,
    "間隔 40〜50日（1か月半）": lambda r: days(r) is not None and 40 <= days(r) <= 50,
    "間隔 21〜35日（中3〜4週）": lambda r: days(r) is not None and 21 <= days(r) <= 35,
    "馬体重+10〜19kg×新馬・未勝利": lambda r: r["_dw"] is not None and 10 <= r["_dw"] <= 19 and r["_cls"] <= 1 and r.get("_p"),
    "3勝クラス以上の6番人気以下": lambda r: r["_cls"] >= 4 and (r["_pop"] or 0) >= 6,
    "新馬〜2勝クラスの6番人気以下": lambda r: r["_cls"] <= 3 and (r["_pop"] or 0) >= 6,
    "連闘×同じ騎手": lambda r: days(r) is not None and days(r) <= 8 and P(r, "騎手") == r.get("騎手"),
    "単勝1.5〜1.9倍": lambda r: 1.5 <= r["_odds"] < 2.0,
    "単勝1.0〜1.4倍": lambda r: r["_odds"] < 1.5,
    # ── 騎手
    "乗り替わり": lambda r: r.get("_p") and P(r, "騎手") != r.get("騎手"),
    "同じ騎手で続戦": lambda r: r.get("_p") and P(r, "騎手") == r.get("騎手"),
    "外国人騎手": lambda r: bool(FOREIGN.search(str(r.get("騎手") or ""))),
    "外国人騎手へ乗り替わり": lambda r: r.get("_p") and bool(FOREIGN.search(str(r.get("騎手") or ""))) and not FOREIGN.search(str(P(r, "騎手") or "")),
    "外国人騎手から日本人騎手へ": lambda r: r.get("_p") and bool(FOREIGN.search(str(P(r, "騎手") or ""))) and not FOREIGN.search(str(r.get("騎手") or "")),
    # ── 馬体重・斤量・性齢
    "馬体重 +10kg以上": lambda r: r["_dw"] is not None and r["_dw"] >= 10 and r.get("_p"),
    "馬体重 -10kg以下": lambda r: r["_dw"] is not None and r["_dw"] <= -10,
    "馬体重 500kg以上": lambda r: (r["_w"] or 0) >= 500,
    "馬体重 440kg未満": lambda r: r["_w"] is not None and r["_w"] < 440,
    "斤量 前走より2kg以上減": lambda r: r["_kin"] and P(r, "_kin") and P(r, "_kin") - r["_kin"] >= 2,
    "斤量 前走より2kg以上増": lambda r: r["_kin"] and P(r, "_kin") and r["_kin"] - P(r, "_kin") >= 2,
    "牝馬（混合戦）": lambda r: r["_sex"] == "牝" and "牝" not in str(r.get("条件") or ""),
    "7歳以上": lambda r: r["_age"] >= 7,
    "3歳馬が古馬と対戦（6〜12月）": lambda r: r["_age"] == 3 and "3歳上" in str(r.get("条件") or r.get("レース名") or ""),
    "初出走から2戦目": lambda r: r["_k"] == 1,
    # ── 枠・レース
    "1枠": lambda r: str(r.get("枠")) == "1",
    "8枠（16頭以上）": lambda r: str(r.get("枠")) == "8" and r["_n"] >= 16,
    "最終レース（12R）": lambda r: str(r.get("R")) == "12",
    "最終レースの10番人気以下": lambda r: str(r.get("R")) == "12" and (r["_pop"] or 0) >= 10,
    "少頭数（8頭以下）": lambda r: r["_n"] <= 8,
    "新馬戦": lambda r: r["_cls"] == 0,
    "ハンデ戦": lambda r: "ハンデ" in str(r.get("条件") or ""),
    "1番人気（全体）": lambda r: r["_pop"] == 1,
    "1番人気×単勝3倍以上": lambda r: r["_pop"] == 1 and r["_odds"] >= 3.0,
    "1番人気×16頭以上": lambda r: r["_pop"] == 1 and r["_n"] >= 16,
    "1番人気×新馬戦": lambda r: r["_pop"] == 1 and r["_cls"] == 0,
    "1番人気×ハンデ戦": lambda r: r["_pop"] == 1 and "ハンデ" in str(r.get("条件") or ""),
}


def main():
    want = sys.argv[1:]
    rows = prep(); pay = C.load_pay()
    PM = {}
    for pr in C.predictions():
        tot = float(sum(pr["p"]))
        for u_, p_ in zip(pr["uma"], pr["p"]):
            PM[(pr["key"][0], pr["key"][1], int(pr["key"][2]), int(u_))] = float(p_) / tot
    S = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, 0, 0.0, 0, 0.0])    # 末尾2つ＝モデルの確率がある馬の勝ち数・モデルの見込み勝ち数 ／ [頭数, 勝ち, 見込みの勝ち数, 単勝払戻, 3着内, 複勝払戻]
    names = [k for k in H if not want or any(w in k for w in want)]
    for r in rows:
        pp = pay.get(f"{r['date']}|{r['競馬場']}|{int(r['R'])}") or {}
        pla = pp.get("複勝") or {}
        u = str(int(r["馬番"])) if str(r.get("馬番") or "").isdigit() else ""
        half = "前" if r["date"] < "20230101" else "後"
        win = r["_fin"] == 1; ex = 0.8 / r["_odds"]; fy = pla.get(u, 0)
        pm = PM.get((r["date"], r["競馬場"], int(r["R"]), int(u))) if u else None
        for k in ["全馬（基準）"] + names:
            try:
                if k != "全馬（基準）" and not H[k](r):
                    continue
            except (TypeError, KeyError):
                continue
            for h in (half, "全"):
                e = S[(k, h)]; e[0] += 1; e[1] += win; e[2] += ex; e[3] += r["_odds"] * 100 if win else 0; e[4] += r["_fin"] <= 3; e[5] += fy
                if pm is not None:
                    e[6] += win; e[7] += pm
    print(f"{'目印':38} {'頭数':>7} 勝率  3着内 ｜ A/E(市場) 全／前／後 ｜ A/E(モデル) ｜ 単勝回収 全／前／後 ｜ 複勝回収 全／前／後")
    out = {}
    for k in ["全馬（基準）"] + names:
        a, fh, b = S[(k, "全")], S[(k, "前")], S[(k, "後")]
        if a[0] < 500 or not fh[0] or not b[0]:
            continue
        ae = lambda e: e[1] / e[2] if e[2] else 0
        tan = lambda e: e[3] / e[0]; fk = lambda e: e[5] / e[0]
        am = lambda e: e[6] / e[7] if e[7] else 0
        mark = ""
        if min(fh[0], b[0]) >= 1000:
            if ae(fh) >= 1.05 and ae(b) >= 1.05: mark = " ◀買い候補"
            if ae(fh) <= 0.95 and ae(b) <= 0.95: mark = " ◀消し候補"
        print(f"{k:38} {a[0]:>7} {a[1]/a[0]*100:4.1f}% {a[4]/a[0]*100:4.1f}% ｜ {ae(a):.2f}／{ae(fh):.2f}／{ae(b):.2f} ｜ {am(a):.2f}（{am(fh):.2f}／{am(b):.2f}） ｜ {tan(a):5.1f}／{tan(fh):5.1f}／{tan(b):5.1f} ｜ {fk(a):5.1f}／{fk(fh):5.1f}／{fk(b):5.1f}{mark}")
        out[k] = dict(n=a[0], win=a[1] / a[0], top3=a[4] / a[0], ae=[ae(a), ae(fh), ae(b)], ae_model=[am(a), am(fh), am(b)], tan=[tan(a), tan(fh), tan(b)], fuku=[fk(a), fk(fh), fk(b)], mark=mark.strip())
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("保存:", OUT)


if __name__ == "__main__":
    main()

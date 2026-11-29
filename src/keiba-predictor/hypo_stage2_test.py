# -*- coding: utf-8 -*-
"""hypo_stage2_test.py — hypo_test.py で「モデルも見落としている」と出た目印を、モデルの確率に上乗せして、年ごとの前向きで確かめる（2026-11-28 新設）

やり方: 年ごとの前向き予測 p（combo_backtest.predictions）を土台に、 log p' = log p + Σ b_k×目印_k をレース内で正規化。
  b は「その年より前の年」だけで当てはめる（L2 0.5）。2020年以降を評価。
見るもの: ①1レースあたりの対数尤度の増減（年ごと）②割安さ（p'÷市場）1.30以上・1.15以上の単勝の回収率を、上乗せ前と比べる（確定オッズ）。
判定の目安（SKILL §2）: 対数尤度が大半の年で良くなり、回収率が前半・後半とも下がらないこと。通ったら ev_engine に入れて --walk で測り直す（ここは近道の確認）。
  python hypo_stage2_test.py
"""
import collections, json, sys

import numpy as np
from scipy.optimize import minimize

sys.stdout.reconfigure(encoding="utf-8")
import combo_backtest as C
import ev_engine as E
import hypo_test as HT

OUT = E.DB / "hypo_stage2_results.json"
FLAGS = ["前走のレベル高×前走4〜9着", "前走の相手から次走の勝ち馬が2頭以上", "近5走 3着内が人気より少ない（-0.8以下）", "近5走 3着内が人気より多い（+0.8以上）",
         "近5走 人気より着順が下（平均-0.2以下）", "外国人騎手から日本人騎手へ", "馬体重 440kg未満", "叩き2戦目×前走6着以下", "休み明け 180日以上", "2連勝中",
         "前走 逃げ（最初のコーナー2番手以内）で6着以下", "前走 16頭以上の外枠（7・8枠）で6着以下", "中2週以内（9〜15日）",
         "近5走の平均着順が9着以下×単勝30倍未満", "前走 1800m以上・前半が速い流れを逃げて負け", "前走 前半が速い流れ（前後半差-1.5秒以上）で先行して負け",
         "6歳以上（全クラス）", "前走 0.5秒以上の差で1着（楽勝）"]


def main():
    rows = HT.prep()
    X = {}
    for r in rows:
        if not str(r.get("馬番") or "").isdigit():
            continue
        v = []
        for k in FLAGS:
            try:
                v.append(1.0 if HT.H[k](r) else 0.0)
            except (TypeError, KeyError):
                v.append(0.0)
        X[(r["date"], r["競馬場"], int(r["R"]), int(r["馬番"]))] = (v, r["_fin"] == 1)
    races = []
    for pr in C.predictions():
        d, ven, R = pr["key"][0], pr["key"][1], int(pr["key"][2])
        p = np.asarray(pr["p"], float); q = np.asarray(pr["q"], float); p, q = p / p.sum(), q / q.sum()
        fx, w = [], -1
        for i, u in enumerate(pr["uma"]):
            e = X.get((d, ven, R, int(u)))
            fx.append(e[0] if e else [0.0] * len(FLAGS))
            if e and e[1]:
                w = i
        if w >= 0:
            races.append((d, np.log(p), np.array(fx), w, q))
    print("レース", len(races), "目印", len(FLAGS))

    def nll(b, S):
        t = 0.0; g = np.zeros_like(b)
        for _, lp, fx, w, _ in S:
            z = lp + fx @ b; z -= z.max(); e = np.exp(z); pr = e / e.sum()
            t -= np.log(pr[w]); g -= fx[w] - pr @ fx
        return t + .5 * (b @ b), g + b

    years = sorted({r[0][:4] for r in races}); res = {}; tot = collections.defaultdict(lambda: [0, 0.0, 0, 0.0])
    lls = []
    for y in years[1:]:
        tr = [r for r in races if r[0][:4] < y]; te = [r for r in races if r[0][:4] == y]
        b = minimize(nll, np.zeros(len(FLAGS)), args=(tr,), jac=True, method="L-BFGS-B").x
        d0 = d1 = 0.0
        for d, lp, fx, w, q in te:
            z = lp + fx @ b; z -= z.max(); p1 = np.exp(z); p1 /= p1.sum(); p0 = np.exp(lp)
            d0 += np.log(p0[w]); d1 += np.log(p1[w])
            half = "前" if d < "20230101" else "後"
            for tag, pp in (("前の確率", p0), ("上乗せ後", p1)):
                for thr in (1.30, 1.15):
                    for i in np.where((pp / q >= thr) & (pp >= .02))[0]:
                        for h in (half, "全"):
                            e = tot[(tag, thr, h)]; e[0] += 1; e[1] += (0.8 / q[i] * 100) if i == w else 0
        lls.append((y, len(te), (d1 - d0) / len(te)))
        print(f"{y}: {len(te)}R 対数尤度の差 {(d1 - d0) / len(te):+.5f}／レース")
        res[y] = dict(n=len(te), dll=(d1 - d0) / len(te), b=dict(zip(FLAGS, map(float, b))))
    print("最後の年の係数:"); [print(f"  {k:36} {v:+.3f}") for k, v in res[years[-1]]["b"].items()]
    print("単勝（割安さ以上・確率2%以上の全馬に100円）: 点数・回収率 全／前半／後半")
    for tag in ("前の確率", "上乗せ後"):
        for thr in (1.30, 1.15):
            a, f, b_ = tot[(tag, thr, "全")], tot[(tag, thr, "前")], tot[(tag, thr, "後")]
            print(f"  {tag} 割安さ{thr:.2f}以上: {a[0]:6}点 {a[1]/max(a[0],1):6.1f}%／{f[1]/max(f[0],1):6.1f}%／{b_[1]/max(b_[0],1):6.1f}%")
            res[f"{tag}|{thr}"] = dict(n=a[0], roi=[a[1] / max(a[0], 1), f[1] / max(f[0], 1), b_[1] / max(b_[0], 1)])
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("保存:", OUT)


if __name__ == "__main__":
    main()

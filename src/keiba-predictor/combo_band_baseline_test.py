# -*- coding: utf-8 -*-
"""combo_band_baseline_test.py — 組み合わせの券種（馬連・ワイド・3連複・3連単）を「全部の組を100円ずつ買ったら」の回収率を、当たりやすさの帯ごとに測る（2026-11-28 新設）

きっかけ: 2026-11-28 のリサーチ。JRA 2009年の3連単の全得票を調べた論文に「売れている側3割の組は回収率104〜108%・いちばん売れていない1割は8%」という表がある。
  10年で、券種ごとに同じことが言えるかを確かめる。得票数は持っていないので、単勝オッズから λ-Harville（1.00/0.80/0.70）で出した確率の帯で分ける。
  帯＝「その組の当たる確率から見た、控除なしの倍率（1÷確率）」。全組を100円ずつ。確定払戻。前半（〜2022）／後半（2023〜）。
  market＝単勝オッズの確率、model＝こちらのモデルの確率（どちらの帯で買うと良いかの比較）。
  python combo_band_baseline_test.py
"""
import collections, itertools, json, sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
import combo_backtest as C
import ev_engine as E

OUT = E.DB / "combo_band_baseline_results.json"
EDGES = [0, 5, 10, 20, 50, 100, 200, 500, 1000, 3000, 10000, 1e12]
NAMES = ["〜5倍", "5〜10倍", "10〜20倍", "20〜50倍", "50〜100倍", "100〜200倍", "200〜500倍", "500〜1000倍", "1000〜3000倍", "3000〜1万倍", "1万倍〜"]
L2, L3 = .80, .70


def tensors(p):
    n = len(p); a = p ** L2; b = p ** L3
    P2 = np.zeros((n, n)); P3 = np.zeros((n, n, n))
    for i in range(n):
        ra = a.copy(); ra[i] = 0; sa = ra.sum()
        for j in range(n):
            if j == i: continue
            pij = p[i] * ra[j] / sa; P2[i, j] = pij
            rb = b.copy(); rb[i] = 0; rb[j] = 0
            P3[i, j] = pij * rb / rb.sum()
    return P2, P3


def main():
    preds, pay = C.predictions(), C.load_pay()
    S = collections.defaultdict(lambda: [0, 0, 0.0])        # (券種, 確率の出どころ, 帯, 期) → [点数, 的中, 払戻]
    for pr in preds:
        pp = pay.get(f"{pr['key'][0]}|{pr['key'][1]}|{pr['key'][2]}")
        if not pp or not pp.get("3連単") or not pp.get("馬連"):
            continue
        uma = [int(u) for u in pr["uma"]]; ix = {u: i for i, u in enumerate(uma)}; n = len(uma)
        if n < 5: continue
        half = "前" if pr["key"][0] < "20230101" else "後"
        for src, v in (("市場", pr["q"]), ("モデル", pr["p"])):
            p = np.asarray(v, float); p = p / p.sum()
            P2, P3 = tensors(p)
            ex = P2 + P2.T                                            # 馬連
            t3 = P3.sum(axis=2)                                       # i1着 j2着（＝P2）
            top3pair = np.zeros((n, n))                               # ワイド: i,j が両方3着内
            tri = np.zeros((n, n, n))                                 # 3連複（i<j<k に集約）
            for i, j, k in itertools.permutations(range(n), 3):
                pr3 = P3[i, j, k]
                a_, b_, c_ = sorted((i, j, k)); tri[a_, b_, c_] += pr3
                top3pair[min(i, j), max(i, j)] += pr3; top3pair[min(i, k), max(i, k)] += pr3; top3pair[min(j, k), max(j, k)] += pr3
            sets = {
                "馬連": ([ex[i, j] for i in range(n) for j in range(i + 1, n)], {tuple(sorted(ix[int(x)] for x in k.split("-"))): y for k, y in pp["馬連"].items() if all(int(x) in ix for x in k.split("-"))},
                       [(i, j) for i in range(n) for j in range(i + 1, n)]),
                "ワイド": ([top3pair[i, j] for i in range(n) for j in range(i + 1, n)], {tuple(sorted(ix[int(x)] for x in k.split("-"))): y for k, y in (pp.get("ワイド") or {}).items() if all(int(x) in ix for x in k.split("-"))},
                        [(i, j) for i in range(n) for j in range(i + 1, n)]),
                "3連複": ([tri[i, j, k] for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n)], {tuple(sorted(ix[int(x)] for x in k.split("-"))): y for k, y in (pp.get("3連複") or {}).items() if all(int(x) in ix for x in k.split("-"))},
                        [(i, j, k) for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n)]),
                "3連単": (P3[P3 > 0].tolist() if False else [P3[i, j, k] for i, j, k in itertools.permutations(range(n), 3)], {tuple(ix[int(x)] for x in k.split("-")): y for k, y in pp["3連単"].items() if all(int(x) in ix for x in k.split("-"))},
                        list(itertools.permutations(range(n), 3))),
            }
            for kind, (probs, win, keys) in sets.items():
                fair = 1.0 / np.maximum(np.asarray(probs), 1e-12)
                bi = np.digitize(fair, EDGES) - 1
                cnt = np.bincount(bi, minlength=len(NAMES))
                for b, c in enumerate(cnt):
                    if c:
                        for h in (half, "全"):
                            S[(kind, src, b, h)][0] += int(c)
                kpos = {k: t for t, k in enumerate(keys)}
                for k, y in win.items():
                    t = kpos.get(k)
                    if t is None: continue
                    for h in (half, "全"):
                        e = S[(kind, src, int(bi[t]), h)]; e[1] += 1; e[2] += y
    out = {}
    for kind in ("馬連", "ワイド", "3連複", "3連単"):
        for src in ("市場", "モデル"):
            print(f"■ {kind}（帯＝{src}の確率から見た倍率）  点数 ／ 回収率 全・前半・後半")
            for b, nm in enumerate(NAMES):
                a, f, g = S[(kind, src, b, "全")], S[(kind, src, b, "前")], S[(kind, src, b, "後")]
                if a[0] < 3000: continue
                r = lambda e: e[2] / e[0] if e[0] else 0
                print(f"  {nm:12} {a[0]:>10,}点  {r(a):6.1f}%  {r(f):6.1f}%  {r(g):6.1f}%")
                out[f"{kind}|{src}|{nm}"] = dict(n=a[0], hit=a[1], roi=[r(a), r(f), r(g)])
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("保存:", OUT)


if __name__ == "__main__":
    main()

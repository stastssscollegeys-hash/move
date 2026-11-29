# -*- coding: utf-8 -*-
"""odds_band_baseline_test.py — 単勝オッズ帯ごとの「何も考えずに買ったときの回収率」（基準線）と、割安さを重ねたときの回収率（2026-11-28 新設）

きっかけ: 2026-11-28 ユーザー指示「的中率・回収率の高い人のやり方を広くリサーチして反映」。リサーチで繰り返し出る知見＝
  本命-大穴バイアス（人気薄ほど回収率が低い・複合券種ほど強い）。自前の10年で、単勝・複勝の基準線を測り、
  「割安さ（モデル÷市場）」がどのオッズ帯で効いているかを見る。全馬・1点100円・確定オッズ・前半（〜2022）／後半（2023〜）。
注意: 複勝の払戻は3着以内の馬だけ（確定払戻）。割安さの区分×オッズ帯は細かいので、前半・後半とも同じ向きのものだけ読む。
  python odds_band_baseline_test.py
"""
import collections, json, sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
import combo_backtest as C
import ev_engine as E

OUT = E.DB / "odds_band_baseline_results.json"
BANDS = [(0, 2, "1.0〜1.9倍"), (2, 3, "2.0〜2.9倍"), (3, 5, "3.0〜4.9倍"), (5, 7, "5.0〜6.9倍"), (7, 10, "7.0〜9.9倍"), (10, 15, "10〜14.9倍"),
         (15, 20, "15〜19.9倍"), (20, 30, "20〜29.9倍"), (30, 50, "30〜49.9倍"), (50, 100, "50〜99.9倍"), (100, 1e9, "100倍以上")]
RB = [(0, .85, "割安さ0.85未満"), (.85, 1.0, "0.85〜1.00"), (1.0, 1.15, "1.00〜1.15"), (1.15, 1.30, "1.15〜1.30"), (1.30, 99, "1.30以上")]


def band(v, T):
    for lo, hi, nm in T:
        if lo <= v < hi:
            return nm


def main():
    preds, pay = C.predictions(), C.load_pay()
    S = collections.defaultdict(lambda: [0, 0, 0, 0, 0])     # (区分, 期) → [頭数, 勝ち, 単勝払戻, 3着内, 複勝払戻]
    for pr in preds:
        pp = pay.get(f"{pr['key'][0]}|{pr['key'][1]}|{pr['key'][2]}")
        if not pp or not pp.get("単勝") or not pp.get("複勝"):
            continue
        p, q, uma = np.asarray(pr["p"], float), np.asarray(pr["q"], float), list(pr["uma"])
        p, q = p / p.sum(), q / q.sum()
        win = {int(k): y for k, y in pp["単勝"].items()}; pla = {int(k): y for k, y in pp["複勝"].items()}
        half = "前" if pr["key"][0] < "20230101" else "後"
        for i, u in enumerate(uma):
            u = int(u); odds = 0.8 / q[i]; ob = band(odds, BANDS); rb = band(p[i] / q[i], RB)
            g = "A 単勝5倍未満" if odds < 5 else "B 5〜15倍" if odds < 15 else "C 15〜50倍" if odds < 50 else "D 50倍以上"
            for k in (f"1 {ob}", f"2 {rb}", f"3 {g}×{rb}"):
                for h in (half, "全"):
                    e = S[(k, h)]; e[0] += 1; e[1] += u in win; e[2] += win.get(u, 0); e[3] += u in pla; e[4] += pla.get(u, 0)
    out = {}
    order = {nm: i for i, (_, _, nm) in enumerate(BANDS)}
    names = sorted({k for k, _ in S}, key=lambda x: (x[0], order.get(x[2:], 0), x))
    print(f"{'区分':34} {'頭数':>7} 勝率  3着内 ｜ 単勝回収 全／前／後 ｜ 複勝回収 全／前／後")
    for k in names:
        a, f, b = S[(k, "全")], S[(k, "前")], S[(k, "後")]
        if a[0] < 300 or not f[0] or not b[0]:
            continue
        r = lambda e, j: e[j] / e[0]
        print(f"{k:34} {a[0]:>7} {a[1]/a[0]*100:4.1f}% {a[3]/a[0]*100:4.1f}% ｜ {r(a,2):5.1f}／{r(f,2):5.1f}／{r(b,2):5.1f} ｜ {r(a,4):5.1f}／{r(f,4):5.1f}／{r(b,4):5.1f}")
        out[k] = dict(n=a[0], win=a[1] / a[0], top3=a[3] / a[0], tan=[r(a, 2), r(f, 2), r(b, 2)], fuku=[r(a, 4), r(f, 4), r(b, 4)])
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("保存:", OUT)


if __name__ == "__main__":
    main()

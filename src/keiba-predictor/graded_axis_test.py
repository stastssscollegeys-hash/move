# -*- coding: utf-8 -*-
"""graded_axis_test.py — 重賞・多頭数では軸（◎）の決め方を変えたほうが良いかを、10年の前向き予測と確定払戻で測る（2026-11-29 新設）

きっかけ: Web版9日・250レースで、重賞の◎（割安さ1位）は12レース 勝8%・単勝43%・複勝40%、16頭以上は単勝68%。11/29 はジャパンカップが1〜3番人気で決着し、◎④は5着。
比べるのは A 割安さ1位（現行）／K 確率がPの7割未満ならP／G モデル確率1位／F 1番人気（オッズ1位）。区分はクラス（重賞・OP・それ以外）と頭数（16頭以上）。
見るもの: ◎の勝率・3着内率・単勝回収・複勝回収・ワイド◎流し（相手は印の馬）。前半（2019〜22）と後半（2023〜）。
注意: 確定オッズ・JV版モデル。区分を増やすと偶然が混ざる＝前半・後半が同じ向きのものだけ候補にする。
  python graded_axis_test.py
"""
import collections, json, sys
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
import combo_backtest as C
import ev_engine as E
import mark_rule_test as M
from ev_by_class import klass

OUT = E.DB / "graded_axis_results.json"


def main():
    cls = {}
    for f in sorted(Path(C.SRC).glob("results_*.json")):
        for r in json.loads(f.read_text(encoding="utf-8")):
            try: k = (str(r["date"]), r["競馬場"], int(float(r["R"])))
            except (TypeError, ValueError, KeyError): continue
            if k not in cls: cls[k] = klass(r)
    preds, pay = C.predictions(), C.load_pay()
    S = collections.defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0])       # (区分, 形, 期) → [R, 勝, 3着内, 単払戻, 複払戻, ワイド点, ワイド払戻]
    for pr in preds:
        key = (str(pr["key"][0]), pr["key"][1], int(pr["key"][2]))
        pp = pay.get(f"{key[0]}|{key[1]}|{key[2]}")
        if not pp or not pp.get("ワイド") or not pp.get("単勝") or not pp.get("複勝"): continue
        win = {int(k): y for k, y in pp["単勝"].items()}; pl = {int(k): y for k, y in pp["複勝"].items()}
        wide = {tuple(sorted(map(int, k.split("-")))): y for k, y in pp["ワイド"].items()}
        n = len(pr["uma"]); c = cls.get(key, "他")
        segs = ["全体", "重賞" if c == "重賞" else "OP" if c == "OP" else "条件戦ほか", "16頭以上" if n >= 16 else "15頭以下"]
        if c == "重賞" and n >= 16: segs.append("重賞×16頭以上")
        q = np.asarray(pr["q"], float); fav = int(pr["uma"][int(np.argmax(q))])
        half = "前" if key[0] < "20230101" else "後"
        for v in "AKG":
            m = M.mark(pr, {}, v); h = m[0][1]; rest = [u for _, u, _ in m[1:]]
            wr = sum(wide.get(tuple(sorted((h, x))), 0) for x in rest)
            for s in segs:
                for hf in (half, "全"):
                    e = S[(s, v, hf)]; e[0] += 1; e[1] += h in win; e[2] += h in pl; e[3] += win.get(h, 0); e[4] += pl.get(h, 0); e[5] += len(rest); e[6] += wr
        for s in segs:
            for hf in (half, "全"):
                e = S[(s, "F", hf)]; e[0] += 1; e[1] += fav in win; e[2] += fav in pl; e[3] += win.get(fav, 0); e[4] += pl.get(fav, 0)
    nm = dict(A="A 割安さ1位（現行）", K="K 7割未満ならP", G="G 確率1位", F="F 1番人気")
    out = {}
    for s in ("全体", "重賞", "重賞×16頭以上", "OP", "条件戦ほか", "16頭以上", "15頭以下"):
        print(f"\n■ {s}（{S[(s, 'A', '全')][0]:,}レース）")
        for v in "AKGF":
            x = []
            for hf in ("全", "前", "後"):
                R, w, t, a, b, wn, wr = S[(s, v, hf)]
                if not R: continue
                x.append(f"{hf} 勝{w/R*100:4.1f}% 3着内{t/R*100:4.1f}% 単{a/R:5.1f}% 複{b/R:5.1f}%" + (f" ワイド流し{wr/wn:5.1f}%" if wn else ""))
                out[f"{s}|{v}|{hf}"] = [R, w, t, a, b, wn, wr]
            print(f"  {nm[v]:<14} " + " ｜ ".join(x))
    OUT.write_text(json.dumps(dict(made="20261129", results=out), ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n保存:", OUT)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""web_fit_cache.py — Web版（web_live.py）が使う係数を、いまの履歴（history_target＋history_web）で学習し直して db/ev_cache/{日付}.pkl に保存する（2026-11-28 新設）

目印18個（HYPO）を採用したので、係数の数が変わった。月に1回くらい、または特徴量を変えたときに回す。
先に python hypo_flags_dump.py（目印の表を最新の履歴で作り直す）。メモリを約3GB使うので、ほかの重い計算と同時に回さない。
  python web_fit_cache.py --date 20261128
"""
import argparse, datetime, pickle, sys

sys.stdout.reconfigure(encoding="utf-8")
import ev_engine as E
import ev_live as L

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); a = ap.parse_args()
    E.SOURCE = L.HIST
    races, _ = E.build()
    train = [r for r in races if r["part"] != "live"]
    beta, w = E.fit(E.pack(train), 0.01)
    last = max(r["key"][0] for r in train)
    f = L.DB / "ev_cache" / f"{a.date}.pkl"
    f.write_bytes(pickle.dumps(dict(made_at=datetime.datetime.now().isoformat(timespec="minutes"), beta=beta, w=w, exp3=dict(E.BUILD_INFO.get("exp3") or {}),
                                    feats=list(E.F), model=E.MODEL_VERSION, n_train=len(train), last=last)))
    print(f"保存: {f} ／ 学習 {len(train):,}レース（〜{last}）／特徴量 {len(E.F)} ／ {E.MODEL_VERSION} ／ beta {beta:.4f}")
    for n, v in sorted(zip(E.F, w), key=lambda x: -abs(x[1])):
        if n.startswith("目印: "):
            print(f"  {n:44} {v:+.3f}")

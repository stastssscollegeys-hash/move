# -*- coding: utf-8 -*-
"""hypo_flags_dump.py — hypo_test.py の目印（hypo_stage2_test.FLAGS の18個）を全出走について計算し、db/hypo_flags.pkl に保存する（2026-11-28）
ev_engine.py が HYPO=1 のときに読む（特徴量「目印: …」）。キー＝(日付, 競馬場, R, 馬番) → 当てはまった目印の番号のリスト。
目印は「その出走より前の成績」「当日の馬体重・騎手・単勝オッズ」だけで決まる（レースレベルは、相手の次走のうち当日より前のものだけ）。
  python hypo_flags_dump.py
"""
import pickle, sys

sys.stdout.reconfigure(encoding="utf-8")
import ev_engine as E
import hypo_test as HT
from hypo_stage2_test import FLAGS

OUT = E.DB / "hypo_flags.pkl"
if __name__ == "__main__":
    rows = HT.prep(); D = {}
    for r in rows:
        if not str(r.get("馬番") or "").isdigit():
            continue
        v = []
        for i, k in enumerate(FLAGS):
            try:
                if HT.H[k](r): v.append(i)
            except (TypeError, KeyError):
                pass
        if v:
            D[(r["date"], r["競馬場"], int(r["R"]), int(r["馬番"]))] = v
    OUT.write_bytes(pickle.dumps(dict(flags=FLAGS, data=D)))
    print(len(D), "出走に目印あり →", OUT)

# -*- coding: utf-8 -*-
"""web_drift_check.py — 公開の前に、印の馬の単勝オッズを取り直して「版を作ったときから動いていないか」を見る（2026-11-28 新設・SKILL §0d）

なぜ: Web版8日・226レースで、版のオッズより確定オッズが3割以上高くなった◎は4分の1あり、勝率9%・単勝53%。
  発走前の2つの版の間で1割以上上がった◎も 勝率12%・単勝56%。モデルの確率は市場の確率が土台なので、古いオッズだと確率も高く出すぎる。
判定: ◎のオッズが 1割以上 上がった → 「作り直し」（web_live をもう一度回す）。回せないときは単勝を半分にして複勝・ワイドへ。
      ○▲穴が 2割以上 上がった → 「注意」（その馬がらみの金額を下げる）。1割以上 下がった馬は「売れた」と表示するだけ（買う理由にはしない）。
  python web_drift_check.py --date 20261129 --race 東京12 京都12        # レースを省くと、その日の全レースの◎だけ見る
"""
import argparse, json, sys

sys.stdout.reconfigure(encoding="utf-8")
import ev_engine as E
import web_live as WL
import web_picks as WP

LIVE = E.DB.parent / "web_live"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); ap.add_argument("--race", nargs="*")
    a = ap.parse_args()
    d = json.loads((LIVE / f"{a.date}_web_probs.json").read_text(encoding="utf-8"))
    print(f"版を作った時刻: {d.get('made_at')}")
    redo = []
    for k in (a.race or list(d["races"])):
        R = d["races"][k]
        try:
            now = WL.tan_odds(R["rid"])
        except Exception as e:
            print(f"■ {k}: オッズを取れず（{str(e)[:50]}）"); continue
        if not now:
            print(f"■ {k}: まだ発売前"); continue
        hs, marks = WP.marks_of(R)
        out = []
        for m, h in marks:
            if m not in "◎○▲":
                continue
            o1 = now.get(h["uma"]) or now.get(str(h["uma"]))
            if not o1 or not h.get("odds"):
                continue
            r = float(o1) / h["odds"]
            tag = ""
            if m == "◎" and r >= 1.10:
                tag = " ←作り直し"; redo.append(k)
            elif r >= 1.20:
                tag = " ←注意（売れなくなった）"
            elif r <= 0.90:
                tag = "（売れた）"
            out.append(f"{m}{h['uma']}{h['name'][:6]} {h['odds']}→{o1}（{(r-1)*100:+.0f}%）{tag}")
        print(f"■ {k} {R.get('title','')[:12]}: " + " ／ ".join(out))
    print("\n作り直すレース:", " ".join(redo) if redo else "なし")


if __name__ == "__main__":
    main()

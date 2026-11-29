# -*- coding: utf-8 -*-
"""web_quick.py — 発走前のレースだけ、単勝オッズを取り直して確率を計算し直す（約20〜40秒）。2026-11-29 新設

きっかけ: web_live.py の全体計算は9〜10分かかり、発走の合間に回しきれない。朝・昼のオッズで「割安」に見えた◎は、あとで売れなくなる馬が多かった
（確定オッズが版より1割以上高い◎は 11/29 が5レース0勝・Web版の累計で勝率9%前後）。割安さは、できるだけ発走に近いオッズで測る。
やり方: 確率の式は p ∝ exp(β・log(市場の確率) ＋ 馬ごとの特徴の点)。特徴の点（過去走・騎手・厩舎・目印など）はオッズが動いても変わらないので、
  直前の全体計算の結果から 特徴の点＝log(p_model)−β・log(p_market) を取り出し、新しいオッズの市場確率だけ入れ替えて計算し直す（web_live が xw を保存していればそれを使う）。
  取消（オッズが消えた馬）は外して計算する。
近似になるところ: 「このレースの人気帯」「単勝30倍未満の目印」は人気の入れ替わりで少し変わるが、入れ替えていない。馬体重は発表後に全体計算をしないと入らない。
  → 1日のどこかで、馬体重の発表後に web_live.py を1回回すのが理想。回せないときは、この道具だけで直前まで追う。
出力: {web_live}/{日付}_web_probs.json を上書き（直前の版は _HHMM.json に退避）。印が替わったレースと、◎のオッズの動きを表示する。
  python web_quick.py --date 20261206                     # 発走前の全レース
  python web_quick.py --date 20261206 --race 中京11 阪神11  # 指定のレースだけ
  python web_quick.py --date 20261206 --within 40          # これから40分以内に発走するレースだけ
"""
from __future__ import annotations
import argparse, datetime, json, math, pickle, shutil, sys

sys.stdout.reconfigure(encoding="utf-8")
import ev_live as L
import web_live as W
import web_picks as WP


def start_min(s):
    try:
        h, m = str(s or "").strip().split(":")[:2]
        return int(h) * 60 + int(m)
    except ValueError:
        return None


def marks_txt(race):
    hs, mk = WP.marks_of(race)
    return " ".join(f"{a}{h['uma']}" for a, h in mk), (mk[0][1] if mk else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--race", nargs="*")
    ap.add_argument("--within", type=int, help="これから何分以内に発走するレースだけ")
    ap.add_argument("--all", action="store_true", help="発走済みのレースも取り直す（確定オッズでの見直し用）")
    a = ap.parse_args()
    f = W.OUT / f"{a.date}_web_probs.json"
    D = json.loads(f.read_text(encoding="utf-8"))
    cache = pickle.loads((L.DB / "ev_cache" / D["model"]).read_bytes())
    beta = float(cache["beta"])
    now = datetime.datetime.now()
    today = now.strftime("%Y%m%d") == a.date
    nowm = now.hour * 60 + now.minute
    done, changed = 0, []
    for key, R in sorted(D["races"].items(), key=lambda kv: start_min(kv[1].get("start")) or 0):
        sm = start_min(R.get("start"))
        if a.race and key not in a.race:
            continue
        if today and sm is not None and not a.all:
            if sm <= nowm or (a.within is not None and sm - nowm > a.within):
                continue
        try:
            od = W.tan_odds(R["rid"])
        except Exception as e:
            print("オッズが取れない", key, str(e)[:50])
            continue
        if len(od) < 3:
            continue
        before, hon0 = marks_txt(R)
        o0 = hon0["odds"] if hon0 else None
        for h in R["horses"]:                         # 特徴の点（初回だけ取り出して保存する）
            if "xw" not in h:
                h["xw"] = math.log(max(h["p_model"], 1e-6)) - beta * math.log(max(h["p_market"], 1e-6))
        live = [h for h in R["horses"] if od.get(h["uma"]) and od[h["uma"]] < 900]
        gone = [h["uma"] for h in R["horses"] if h not in live]
        s = sum(1 / od[h["uma"]] for h in live)
        u = []
        for h in live:
            h["odds_prev"], h["odds"] = h["odds"], od[h["uma"]]
            h["p_market"] = (1 / h["odds"]) / s
            u.append(beta * math.log(h["p_market"]) + h["xw"])
        mx = max(u)
        e = [math.exp(x - mx) for x in u]
        for h, x in zip(live, e):
            h["p_model"] = round(x / sum(e), 4)
            h["p_market"] = round(h["p_market"], 4)
        R["horses"], R["n"], R["quick_at"] = live, len(live), now.isoformat(timespec="minutes")
        after, hon1 = marks_txt(R)
        done += 1
        drift = (hon0["odds"] / o0) if (hon0 and o0 and hon0 in live) else None
        note = []
        if gone:
            note.append(f"取消・オッズなし {gone}")
        if before != after:
            note.append(f"印が替わった: {before} → {after}")
        if drift and drift >= 1.10:
            note.append(f"⚠ 前の版の◎{hon0['uma']}が売れなくなった（{o0}→{hon0['odds']}倍・{drift:.2f}倍）")
        elif drift and drift <= 0.90:
            note.append(f"前の版の◎{hon0['uma']}が売れた（{o0}→{hon0['odds']}倍）")
        r1 = (hon1["p_model"] / hon1["p_market"]) if hon1 else 0
        print(f"{R.get('start', '')} {key} {after} ｜ ◎の割安さ {r1:.2f}（{hon1['odds'] if hon1 else '-'}倍）" + ("　" + "／".join(note) if note else ""))
        if note:
            changed.append(key)
    if not done:
        print("取り直すレースがありません（発走済み、または --within の外）")
        return
    shutil.copy(f, W.OUT / f"{a.date}_web_probs_{now.strftime('%H%M')}pre.json")
    D["quick_at"] = now.isoformat(timespec="minutes")
    f.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n{done}レースを計算し直した（β={beta:.3f}）。印・◎のオッズが動いたのは {len(changed)}レース: {changed}\n保存: {f}\n次: python web_compose.py --date {a.date} --race …（買い目を組み直す）")


if __name__ == "__main__":
    main()

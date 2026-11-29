# -*- coding: utf-8 -*-
"""oikiri_rider.py — 追い切りに誰が乗ったか（本番の騎手・別の騎手・助手・調教師）と、陣営の扱いの手がかりを記録して、あとで成績を数える台帳。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示）: 「追い切りで誰が乗っているかを見てほしい。騎手がわざわざ乗りに行っている馬は、陣営が大切に扱っている・目をかけている」。
現状: 乗り手のデータは蓄積DBにも JRA-VAN の調教データ（時計だけ）にも無い。成績の統計が載った公開の資料も見つからなかった（2026-11-29 に検索）。
      → スポーツ紙・専門紙の追い切り記事から拾って、ここに積む。数がたまったら（各区分100頭が目安）乗り手ごとの成績を出して、効くかどうかを判定する。
乗り手の区分（rider）:
  本番騎手  … レースで乗る騎手が最終追い切り（または1週前）に乗った
  本番騎手・遠征 … 所属と違うトレセンまで乗りに来た（美浦の騎手が栗東へ、など）
  別の騎手  … レースでは乗らない騎手が乗った
  助手・調教師 … 厩舎の人が乗った
  不明
陣営の扱いの手がかり（sign・いくつでも）: 併せ馬で先着／3頭併せの真ん中／1週前に強い追い切り／調教師が名指しで期待を語った／早くから本番の騎手を確保／外厩帰りですぐ使う など
  python oikiri_rider.py add --date 20261206 --race 中京11 --horse 馬名 --rider 本番騎手 --sign "併せ馬で先着,1週前に騎手騎乗" --src "スポーツ紙の追い切り記事" [--note …]
  python oikiri_rider.py settle        # 蓄積DBの結果（web_to_db のあと）を当てはめる
  python oikiri_rider.py report        # 乗り手・手がかりごとの 頭数・勝率・3着内率・単勝回収・勝ちA/E
決まり: 記事に書いてあった事実だけを入れる（推測で「本番騎手」にしない）。当たった馬だけ後から足さない＝レースの前に入れる。
"""
from __future__ import annotations
import argparse, collections, json, sys

sys.stdout.reconfigure(encoding="utf-8")
import winner_profile as WP

LEDGER = WP.DB / "oikiri_rider_ledger.json"
RIDERS = ("本番騎手", "本番騎手・遠征", "別の騎手", "助手・調教師", "不明")


def load():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else []


def save(L):
    LEDGER.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")


def add(a):
    if a.rider not in RIDERS:
        raise SystemExit(f"--rider は {RIDERS} のどれか")
    L = [x for x in load() if not (x["date"] == a.date and x["race"] == a.race and x["horse"] == a.horse)]
    L.append(dict(date=a.date, race=a.race, horse=a.horse, rider=a.rider, signs=[s.strip() for s in (a.sign or "").split(",") if s.strip()], src=a.src or "", note=a.note or "",
                  fin=None, pop=None, odds=None, q=None))
    save(L)
    print("記録", a.date, a.race, a.horse, a.rider, a.sign or "")


def settle():
    L = load()
    need = {x["date"] for x in L if x["fin"] is None}
    n = 0
    for d in sorted(need):
        f = WP.SRC.parent / "history_web" / f"results_web_{d}.json"
        if not f.exists():
            continue
        rows = json.loads(f.read_text(encoding="utf-8"))
        by = collections.defaultdict(list)
        for r in rows:
            by[f"{r['競馬場']}{int(r['R'])}"].append(r)
        for x in L:
            if x["date"] != d or x["fin"] is not None:
                continue
            hs = [h for h in by.get(x["race"], []) if h.get("単勝オッズ")]
            me = next((h for h in hs if h.get("馬名") == x["horse"]), None)
            if me and me.get("着順int"):
                tot = sum(1 / float(h["単勝オッズ"]) for h in hs)
                x.update(fin=me["着順int"], pop=me.get("人気"), odds=float(me["単勝オッズ"]), q=round((1 / float(me["単勝オッズ"])) / tot, 4))
                n += 1
    save(L)
    print(f"結果を入れた {n}頭 ／ 台帳 {len(L)}頭（結果待ち {sum(1 for x in L if x['fin'] is None)}）")


def report():
    L = [x for x in load() if x["fin"] is not None]
    T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0])
    for x in L:
        for k in [f"乗り手: {x['rider']}"] + [f"手がかり: {s}" for s in x["signs"]] + ["全部"]:
            e = T[k]
            e[0] += 1; e[1] += x["fin"] == 1; e[2] += x["fin"] <= 3; e[3] += x["odds"] * 100 if x["fin"] == 1 else 0; e[4] += x["q"] or 0
    print(f"追い切りの乗り手の台帳: 結果の出た {len(L)}頭（各区分100頭たまるまでは、良し悪しを決めない）")
    for k, e in sorted(T.items()):
        print(f"  {k:<24} {e[0]:4}頭 勝率{e[1]/e[0]*100:5.1f}% 3着内{e[2]/e[0]*100:5.1f}% 単勝回収{e[3]/e[0]:6.1f}% 勝ちA/E {e[1]/e[4] if e[4] else 0:.2f}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("add")
    for k in ("date", "race", "horse", "rider"):
        p.add_argument("--" + k, required=True)
    for k in ("sign", "src", "note"):
        p.add_argument("--" + k)
    sp.add_parser("settle")
    sp.add_parser("report")
    a = ap.parse_args()
    add(a) if a.cmd == "add" else settle() if a.cmd == "settle" else report()


if __name__ == "__main__":
    main()

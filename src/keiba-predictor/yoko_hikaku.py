# -*- coding: utf-8 -*-
"""yoko_hikaku.py — 直接対決が無くても比べられる「横比較」の表（時計の指数・直接対決・国際レーティング）。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示・ジャパンカップで外国馬が1・2着）: 「純粋な能力比較ができるといい。直接対決がなくても、タイムなどいろんな横比較の材料を集めて比べる」。
物差しは3つ:
  ① 時計の指数（JRAで走った馬）: 走破時計を「そのコース（競馬場×芝ダ×距離）の基準時計」と比べ、その日その競馬場の馬場の速さ（その日の全馬の中央値）を引いたもの。
     1ポイント＝基準より0.1%速い（1600mなら約0.1秒・2400mなら約0.15秒）。クラスが上がるほど高く出る＝違うレースを走った馬どうしを同じ物差しに乗せられる
  ② 直接対決: 過去に同じレースを走った組み合わせと、そのときの着順
  ③ 国際レーティング（外国馬・海外を使った馬）: research/ratings_{レース}.json に {"馬名": 数字} を置くと表に並ぶ（JRAが発表する出走馬のレーティング・ワールドベストレースホースランキングを Web で集める）
     外国馬は①が出ない。③で日本馬と同じ物差しに乗せる（ポンド。1ポンド≒芝2400mで約0.5馬身が目安）
検証（--test）: 近3走（同じ芝ダ）の最良指数がレース内で何位かで、勝率・3着内率・単勝回収・勝ちA/E を10年ぶん出す → db/yoko_hikaku_test.json
⚠ 指数はペースを見ていない（遅い流れのレースは低く出る）。少頭数・長距離・道悪は当てにしすぎない。確率のモデルには別の形で入っている（ev_engine の「時計の指数」）。
  python yoko_hikaku.py --build                  # 指数を作り直す（結果を足したあと）
  python yoko_hikaku.py --test                   # 検証
  python yoko_hikaku.py --date 20261206 --race 中京11 [--ratings path.json]
"""
from __future__ import annotations
import argparse, collections, itertools, json, pickle, statistics, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import winner_profile as WP
from course_profile import meters, tsec
from ev_by_class import klass

STATE = WP.DB / "yoko_hikaku_state.pkl"
OUT = WP.DB / "yoko_hikaku_test.json"


def collect():
    rows = []
    for f in WP.iter_files():
        for k, hs in sorted(WP.race_groups(f).items()):
            h0 = hs[0]
            surf = str(h0.get("距離") or "")[:1]
            m = meters(h0.get("距離"))
            if surf not in ("芝", "ダ") or not m:
                continue
            cls = klass(h0)
            ok = [h for h in hs if h.get("着順int") and h.get("単勝オッズ")]
            tot = sum(1 / float(h["単勝オッズ"]) for h in ok) or 1
            for h in hs:
                if not h.get("着順int"):
                    continue
                o = float(h.get("単勝オッズ") or 0)
                rows.append(dict(key=k, uma=int(h.get("馬番") or 0), sexage=str(h.get("性齢") or ""), surf=surf, m=m, cls=cls, hid=h.get("horse_id") or h.get("馬名"), name=h.get("馬名") or "", fin=h["着順int"], t=tsec(h.get("タイム")),
                                 pop=int(h.get("人気") or 0), odds=o, q=(1 / o) / tot if o else 0, n=len(hs), race=(h0.get("レース名") or "").strip(), baba=h0.get("馬場状態") or "",
                                 l3=h.get("後3F順位")))
        print("読み込み", f.name, f"{len(rows):,}頭", flush=True)
    base = collections.defaultdict(list)
    for r in rows:
        if r["t"] and r["baba"] in ("良", "稍重", "稍"):
            base[(r["key"][1], r["surf"], r["m"])].append(r["t"])
    std = {k: statistics.median(v) for k, v in base.items() if len(v) >= 100}
    day = collections.defaultdict(list)
    for r in rows:
        b = std.get((r["key"][1], r["surf"], r["m"]))
        r["raw"] = (b - r["t"]) / b * 1000 if (b and r["t"]) else None          # 0.1%＝1ポイント
        if r["raw"] is not None:
            day[(r["key"][0], r["key"][1], r["surf"])].append(r["raw"])
    var = {k: statistics.median(v) for k, v in day.items() if len(v) >= 20}
    for r in rows:
        v = var.get((r["key"][0], r["key"][1], r["surf"]))
        r["adj"] = round(r["raw"] - v, 1) if (r["raw"] is not None and v is not None) else None
    return rows


def build():
    rows = collect()
    hist = collections.defaultdict(list)
    for r in rows:
        if r["key"][0] >= "20240101":
            hist[r["name"]].append((r["key"][0], r["key"][1], r["key"][2], r["race"], f"{r['surf']}{r['m']}m", r["baba"], r["cls"], r["n"], r["fin"], r["pop"], r["adj"], r["l3"]))
    STATE.write_bytes(pickle.dumps(dict(hist=dict(hist), last=max(r["key"][0] for r in rows))))
    print("保存:", STATE, f"（{len(hist):,}頭・{max(r['key'][0] for r in rows)} まで）")
    return rows


def test():
    rows = build()
    past = collections.defaultdict(list)
    T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0])
    for key, grp in itertools.groupby(rows, key=lambda r: r["key"]):       # rows は日付順（ファイル順×レース順）
        grp = list(grp)
        if key[0] >= "20190101" and sum(1 for r in grp if r["fin"] == 1) == 1 and all(r["odds"] for r in grp):
            best = {}
            for r in grp:
                a = [x for s, x in past[r["hid"]] if s == r["surf"] and x is not None][-3:]
                if a:
                    best[r["hid"]] = max(a)
            rk = {h: i + 1 for i, h in enumerate(sorted(best, key=lambda h: -best[h]))}
            for r in grp:
                p = rk.get(r["hid"])
                lab = "指数なし" if p is None else "1位" if p == 1 else "2位" if p == 2 else "3位" if p == 3 else "4〜6位" if p <= 6 else "7位以下"
                segs = ["全体", "重賞・オープン" if r["cls"] in ("重賞", "OP") else "条件戦", "前半（〜2022）" if key[0] < "20230101" else "後半（2023〜）"]
                if p == 1:
                    segs.append("指数1位×" + ("1〜3番人気" if r["pop"] <= 3 else "4〜6番人気" if r["pop"] <= 6 else "7番人気以下"))
                for s in segs:
                    e = T[(s, lab)]
                    e[0] += 1; e[1] += r["fin"] == 1; e[2] += r["fin"] <= 3; e[3] += r["odds"] * 100 if r["fin"] == 1 else 0; e[4] += r["q"]
        for r in grp:
            past[r["hid"]].append((r["surf"], r["adj"]))
    out = {}
    for s in ("全体", "前半（〜2022）", "後半（2023〜）", "重賞・オープン", "条件戦", "指数1位×1〜3番人気", "指数1位×4〜6番人気", "指数1位×7番人気以下"):
        print(f"■ {s}")
        for lab in ("1位", "2位", "3位", "4〜6位", "7位以下", "指数なし"):
            e = T.get((s, lab))
            if e and e[0]:
                print(f"   近3走の最良指数 {lab:<5} {e[0]:7,}頭 勝率{e[1]/e[0]*100:5.1f}% 3着内{e[2]/e[0]*100:5.1f}% 単勝回収{e[3]/e[0]:6.1f}% 勝ちA/E {e[1]/e[4]:.2f}")
                out[f"{s}|{lab}"] = [e[0], e[1], e[2], round(e[3]), round(e[4], 1)]
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("保存:", OUT)


_ST = None


def ranks_for_race(date, R):
    """これから走るレース（web_probs の1レース）→ {馬番: (近3走の最良指数の順位 or None, その指数 or None)}。web_compose.py・race_brief が使う。"""
    global _ST
    if _ST is None:
        _ST = pickle.loads(STATE.read_bytes())
    surf = str(R.get("dist") or "")[:1]
    best = {}
    for h in R["horses"]:
        same = [x for x in _ST["hist"].get(h["name"], []) if x[0] < date and x[4][:1] == surf and x[10] is not None]
        if same[-3:]:
            best[h["uma"]] = max(x[10] for x in same[-3:])
    rk = {u: i + 1 for i, u in enumerate(sorted(best, key=lambda u: -best[u]))}
    return {h["uma"]: (rk.get(h["uma"]), best.get(h["uma"])) for h in R["horses"]}


def show(date, race, ratings):
    S = pickle.loads(STATE.read_bytes())
    H = S["hist"]
    R = json.loads((WP.BASE / "daily_pdca" / "web_live" / f"{date}_web_probs.json").read_text(encoding="utf-8"))["races"][race]
    surf = str(R.get("dist") or "")[:1]
    rt = json.loads(Path(ratings).read_text(encoding="utf-8")) if ratings else {}
    if not rt:                                   # G1なら、JRAが発表したレーティング（g1_rating.py --fetch で集めたもの）を自動で並べる
        import g1_rating
        rt = g1_rating.lookup(date[:4], R.get("title") or "")
        if rt:
            print("レーティング＝JRA発表の今年の最高値（ポンド。I＝2000m前後・L＝2400m前後・E＝長距離・M＝マイル・S＝短距離）。牝馬は4ポンド足して比べるのが目安")
    pops = {h["uma"]: i + 1 for i, h in enumerate(sorted(R["horses"], key=lambda h: h.get("odds") or 999))}
    tab = []
    for h in R["horses"]:
        runs = [x for x in H.get(h["name"], []) if x[0] < date]
        same = [x for x in runs if x[4][:1] == surf and x[10] is not None]
        b3 = max((x[10] for x in same[-3:]), default=None)
        top = max(same[-3:], key=lambda x: x[10]) if same[-3:] else None
        tab.append((h, runs, b3, top, max((x[10] for x in same), default=None)))
    print(f"■ {race} {R.get('title', '')} {R.get('dist', '')}  横比較（指数は {S['last']} までの成績・1ポイント＝基準より0.1%速い）")
    print("| 馬番 | 馬名 | 人気 | 近3走の最良指数 | そのレース | 2024年以降の最高 | 近3走（着順・指数） | レーティング |")
    print("|---|---|---|---|---|---|---|---|")
    for h, runs, b3, top, mx in sorted(tab, key=lambda x: -(x[2] if x[2] is not None else -999)):
        last3 = " ／ ".join(f"{x[0][2:4]}/{x[0][4:6]}/{x[0][6:]} {x[3][:8] or x[6]} {x[4]} {x[8]}着（{x[10] if x[10] is not None else '-'}）" for x in runs[-3:][::-1])
        print(f"| {h['uma']} | {h['name']} | {pops[h['uma']]} | {b3 if b3 is not None else 'なし'} | {(top[0][2:] + ' ' + top[3][:8] + ' ' + str(top[8]) + '着') if top else '-'} | {mx if mx is not None else '-'} | {last3 or 'JRAの成績なし（2024年以降）'} | {rt.get(h['name'], '')} |")
    print("\n直接対決（2024年以降・同じレースを走った組み合わせ。先に書いた馬が先着）")
    meets = collections.defaultdict(list)
    for h, runs, _, _, _ in tab:
        for x in runs:
            meets[(x[0], x[1], x[2])].append((x[8], h["name"], x[3], x[4]))
    n = 0
    for k, v in sorted(meets.items(), reverse=True):
        if len(v) >= 2:
            v.sort()
            print(f"  {k[0]} {v[0][2][:10] or k[1] + str(k[2]) + 'R'} {v[0][3]}: " + " ＞ ".join(f"{nm}（{f}着）" for f, nm, _, _ in v))
            n += 1
            if n >= 15:
                break
    if not n:
        print("  なし")
    no = [h["name"] for h, runs, b3, _, _ in tab if b3 is None]
    if no:
        print("\n指数が出ない馬（JRAの同じ芝ダの成績が無い）:", "・".join(no), "→ 国際レーティングや海外の成績を Web で集めて --ratings で並べる")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--date")
    ap.add_argument("--race")
    ap.add_argument("--ratings")
    a = ap.parse_args()
    if a.test:
        test()
    elif a.build:
        build()
    elif a.date and a.race:
        show(a.date, a.race, a.ratings)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()

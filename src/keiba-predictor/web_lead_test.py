# -*- coding: utf-8 -*-
"""web_lead_test.py — 版を作った時刻が発走から遠いほど、こちらの計算（割安さ）は当てにならないのか。保存してある版（web_probs*.json）と結果で測る。2026-11-29 新設

測り方: 確率を p ∝ 市場^β × exp(λ×特徴の点) と置き、λ（特徴の点をどれだけ信じるか。1＝いまの計算・0＝市場そのまま）を変えて、
  勝ち馬に付けた確率の対数（大きいほど良い）を、発走までの時間の帯ごとに比べる。あわせて、その版の◎（割安さ1位）の単勝成績も帯ごとに出す。
注意: 同じレースを複数の版で数える（独立ではない）。日数が少ない（Web版は2026-11-07〜）ので、向きを見るための数字。
  python web_lead_test.py      → db/web_lead_test.json
"""
import collections, datetime, glob, json, math, os, pickle, re, sys
sys.stdout.reconfigure(encoding="utf-8")
import ev_live as L
import web_live as W
import web_picks as WP

LAMS = [0.0, 0.25, 0.5, 0.75, 1.0]
BANDS = ["発走30分前まで", "30〜120分前", "2〜6時間前", "6時間以上前（当日朝・前日）"]


def band(mins):
    return BANDS[0] if mins <= 30 else BANDS[1] if mins <= 120 else BANDS[2] if mins <= 360 else BANDS[3]


def main():
    betas = {}
    S = collections.defaultdict(lambda: [0] + [0.0] * len(LAMS))          # 帯 → [レース, LL(λ)…]
    H = collections.defaultdict(lambda: [0, 0, 0, 0.0])                   # (帯, 割安さの帯) → [R, 勝, 3着内, 払戻]
    seen = set()
    for rf in sorted(glob.glob(str(W.OUT / "*_web_results.json"))):
        date = os.path.basename(rf)[:8]
        RES = json.load(open(rf, encoding="utf-8"))
        for pf in sorted(glob.glob(str(W.OUT / f"{date}_web_probs*.json"))):
            try:
                D = json.load(open(pf, encoding="utf-8"))
            except Exception:
                continue
            made = D.get("made_at") or ""
            if len(made) < 16 or "races" not in D or D.get("note") or made == "backfill":
                continue
            mt = datetime.datetime.fromisoformat(made[:16])
            mf = D.get("model") or ""
            if mf not in betas:
                try:
                    betas[mf] = float(pickle.loads((L.DB / "ev_cache" / mf).read_bytes())["beta"])
                except Exception:
                    betas[mf] = 1.0
            beta = betas[mf]
            for key, R in D["races"].items():
                res = RES.get(key)
                sm = re.match(r"\s*(\d+):(\d+)", str(R.get("start") or ""))
                if not res or not res.get("rows") or not sm:
                    continue
                st = datetime.datetime(int(date[:4]), int(date[4:6]), int(date[6:]), int(sm.group(1)), int(sm.group(2)))
                lead = (st - mt).total_seconds() / 60
                if lead <= 0 or (date, key, made) in seen:
                    continue                                   # 発走後に作った版（確定オッズが入っている）は使わない
                seen.add((date, key, made))
                rank = {h["uma"]: h["rank"] for h in res["rows"]}
                fo = {h["uma"]: h.get("odds") for h in res["rows"]}
                hs = [h for h in R["horses"] if h.get("odds") and h["uma"] in rank and h.get("p_model") and h.get("p_market")]
                win = [h for h in hs if rank[h["uma"]] == 1]
                if len(hs) < 5 or len(win) != 1:
                    continue
                b = band(lead)
                xw = [h.get("xw") if h.get("xw") is not None else math.log(h["p_model"]) - beta * math.log(h["p_market"]) for h in hs]
                m = sum(xw) / len(xw)
                e = S[b]; e[0] += 1
                for i, lam in enumerate(LAMS):
                    u = [beta * math.log(h["p_market"]) + lam * (x - m) for h, x in zip(hs, xw)]
                    mx = max(u); z = sum(math.exp(v - mx) for v in u)
                    e[1 + i] += u[hs.index(win[0])] - mx - math.log(z)
                _, mk = WP.marks_of(dict(R, horses=[dict(h) for h in hs]))
                if mk:
                    hon = mk[0][1]; rt = hon["p_model"] / hon["p_market"]
                    rb = "1.30以上" if rt >= 1.30 else "1.15〜1.30" if rt >= 1.15 else "1.15未満"
                    for kk in ((b, rb), (b, "計")):
                        x = H[kk]; x[0] += 1; x[1] += rank[hon["uma"]] == 1; x[2] += rank[hon["uma"]] <= 3
                        x[3] += (fo.get(hon["uma"]) or 0) * 100 if rank[hon["uma"]] == 1 else 0
    out = {}
    print("■ 特徴の点をどれだけ信じるか（λ）ごとの、勝ち馬の確率の対数（1レースあたり・市場そのまま λ=0 との差。プラスなら市場より良い）")
    for b in BANDS:
        e = S.get(b)
        if not e or not e[0]:
            continue
        base = e[1] / e[0]
        print(f"  {b:<16} {e[0]:4}レース（のべ） " + " ".join(f"λ={l}: {e[1+i]/e[0]-base:+.4f}" for i, l in enumerate(LAMS)))
        out[b] = dict(n=e[0], ll={str(l): round(e[1 + i] / e[0] - base, 5) for i, l in enumerate(LAMS)})
    print("■ その版の◎（割安さ1位）の単勝（確定オッズで払い戻し）")
    for b in BANDS:
        for rb in ("計", "1.30以上", "1.15〜1.30", "1.15未満"):
            x = H.get((b, rb))
            if x and x[0]:
                print(f"  {b:<16} 割安さ {rb:<9} {x[0]:4}レース 勝率{x[1]/x[0]*100:5.1f}% 3着内{x[2]/x[0]*100:5.1f}% 単勝回収{x[3]/x[0]:6.1f}%")
                out[f"{b}|{rb}"] = [x[0], x[1], x[2], round(x[3])]
    (L.DB / "web_lead_test.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()

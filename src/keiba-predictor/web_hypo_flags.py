# -*- coding: utf-8 -*-
"""web_hypo_flags.py — その日の出走馬に「買いの目印・消しの目印」（hypo_test.py で10年・前半後半とも同じ向きだったもの）を当てはめる（2026-11-28 新設）

使いみち（SKILL §0d）: 確率には入れない。割安さが近い馬どうしの同点決勝・説明文・穴党版の軸選びの材料。
  目印の係数は hypo_stage2_test.py の最後の年の値（対数の上乗せ）。合計がプラスなら「人気より走る側」、マイナスなら「人気ほど走らない側」。
  JRAで走ったことのない馬（外国馬・初出走）は目印なし。馬体重は当日発表なので、出走表に入っていれば使う。
  python web_hypo_flags.py --date 20261129 --race 東京12 京都12
"""
import argparse, json, re, sys

sys.stdout.reconfigure(encoding="utf-8")
import ev_engine as E
import hypo_test as HT

LIVE = E.DB.parent / "web_live"
USE = {  # 目印 → (係数, 買い/消し)
    "前走 1800m以上・前半が速い流れを逃げて負け": .091, "前走の相手から次走の勝ち馬が2頭以上": .069, "近5走の平均着順が9着以下×単勝30倍未満": .068,
    "近5走 3着内が人気より少ない（-0.8以下）": .064, "前走 16頭以上の外枠（7・8枠）で6着以下": .061, "前走 前半が速い流れ（前後半差-1.5秒以上）で先行して負け": .037,
    "前走のレベル高×前走4〜9着": .036,
    "外国人騎手から日本人騎手へ": -.170, "馬体重 440kg未満": -.132, "叩き2戦目×前走6着以下": -.131, "2連勝中": -.124, "前走 0.5秒以上の差で1着（楽勝）": -.099,
    "休み明け 180日以上": -.094, "6歳以上（全クラス）": -.083, "中2週以内（9〜15日）": -.037, "近5走 3着内が人気より多い（+0.8以上）": -.030,
}
NORM = str.maketrans("．", ".")


def jk(s):
    return re.sub(r"\s", "", str(s or "")).translate(NORM)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--date", required=True); ap.add_argument("--race", nargs="+")
    ap.add_argument("--live-json", help="web_live が渡す当日の出走表（JSON）。目印の番号を --out に書いて終わる"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.live_json:
        res = live_indices(a.date, json.loads(open(a.live_json, encoding="utf-8").read()))
        open(a.out, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False)); print("目印あり", len(res), "頭"); return
    d = json.loads((LIVE / f"{a.date}_web_probs.json").read_text(encoding="utf-8"))["races"]
    import collections
    allrows = E.load_rows()
    # prep と同じ前処理（全期間を残す）
    HT_rows = _prep_all(allrows)
    byname = collections.defaultdict(list)
    for r in HT_rows:
        byname[r["馬名"]].append(r)
    byrace = collections.defaultdict(list)
    for r in HT_rows:
        byrace[r["race_id"]].append(r)
    out = {}
    for rk in a.race:
        R = d[rk]; print(f"■ {rk} {R.get('title','')} {R.get('dist','')}")
        for h in sorted(R["horses"], key=lambda x: x["uma"]):
            L = sorted(byname.get(h["name"], []), key=lambda x: x["date"])
            L = [x for x in L if x["date"] < a.date]
            if not L:
                print(f"  {h['uma']:>2} {h['name']}: JRAの出走なし（目印なし）"); continue
            p = L[-1]
            m = re.match(r"(\d+)", str(h.get("weight") or ""))
            age = p["_age"] + (int(a.date[:4]) - int(p["date"][:4]))
            past = [y for y in L[-5:] if y.get("_odds") and y.get("_fin")]
            r = dict(date=a.date, 競馬場=R["venue"], 距離=R["dist"], R=str(R["R"]), 騎手=h.get("jockey"), 枠="", 馬番=str(h["uma"]), 馬場状態=R.get("baba"), 条件=R.get("cond", ""), レース名=R.get("title", ""),
                     _p=p, _pp=L[-2] if len(L) >= 2 else None, _k=len(L), _n=R["n"], _odds=h.get("odds") or 99, _pop=None, _m=E.meters(R["dist"]), _s=E.surf(R["dist"]),
                     _w=int(m.group(1)) if m else None, _dw=None, _kin=None, _cls=5, _age=age, _sex=p["_sex"], _fin=None,
                     _res3=sum((y["_fin"] <= 3) - min(1.0, 2.4 / y["_odds"]) for y in past) if len(past) >= 3 else None,
                     _avgf=sum(y["_fin"] for y in past) / len(past) if len(past) >= 3 else None, _lv=None)
            nx = [y["_nx"] for y in byrace[p["race_id"]] if y is not p and y.get("_nx") and y["_nx"]["date"] < a.date and y["_nx"].get("_fin")]
            if len(nx) >= 5:
                r["_lv"] = sum(y["_fin"] <= 3 for y in nx) / len(nx); r["_lvw"] = sum(y["_fin"] == 1 for y in nx)
            # 騎手の表記ゆれ（出走表は短縮名）: 前走の騎手名の先頭3文字で比べる
            pj, cj = jk(p.get("騎手")), jk(h.get("jockey"))
            same = bool(pj and cj and (pj.startswith(cj[:3]) or cj.startswith(pj[:3])))
            hit = []
            for k, b in USE.items():
                try:
                    if k == "外国人騎手から日本人騎手へ":
                        ok = (not same) and bool(HT.FOREIGN.search(pj)) and not HT.FOREIGN.search(cj)
                    else:
                        ok = bool(HT.H[k](r))
                except (TypeError, KeyError):
                    ok = False
                if ok:
                    hit.append((k, b))
            sc = sum(b for _, b in hit)
            tag = "買い側" if sc >= .05 else "消し側" if sc <= -.05 else "―"
            print(f"  {h['uma']:>2} {h['name'][:10]:10} 合計{sc:+.3f} {tag:3} " + " ／ ".join(f"{k}({b:+.2f})" for k, b in hit))
            out.setdefault(rk, {})[h["uma"]] = dict(name=h["name"], score=round(sc, 3), flags=[k for k, _ in hit])
    (LIVE / f"{a.date}_hypo_flags.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("保存:", LIVE / f"{a.date}_hypo_flags.json")


def live_indices(date, live):
    """当日の出走表の行（web_live.build_rows の形）→ {"競馬場|R|馬番": [目印の番号…]}。番号は hypo_stage2_test.FLAGS の順（ev_engine の「目印: …」と同じ）"""
    import collections
    from hypo_stage2_test import FLAGS
    rows = _prep_all(E.load_rows())
    byid, byname, byrace = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    for r in rows:
        if r["date"] < date:
            byrace[r["race_id"]].append(r); byname[str(r["馬名"]).replace(" ", "")].append(r)
            if r.get("horse_id"):
                byid[r["horse_id"]].append(r)
    out = {}
    for h in live:
        L = sorted(byid.get(h.get("horse_id")) or byname.get(str(h["馬名"]).replace(" ", "")) or [], key=lambda x: x["date"])
        if not L:
            continue
        p = L[-1]
        past = [y for y in L[-5:] if y.get("_odds") and y.get("_fin")]
        m = re.match(r"(\d+)", str(h.get("馬体重") or ""))
        ag = re.sub(r"\D", "", str(h.get("性齢") or ""))
        r = dict(h); r.update(_p=p, _pp=L[-2] if len(L) >= 2 else None, _k=len(L), _n=h.get("頭数") or 0, _odds=float(h.get("単勝オッズ") or 99), _pop=None,
                 _m=E.meters(h.get("距離")), _s=E.surf(h.get("距離")), _w=int(m.group(1)) if m else None, _dw=None, _kin=None, _cls=5,
                 _age=int(ag) if ag else p["_age"] + (int(date[:4]) - int(p["date"][:4])), _sex=str(h.get("性齢") or p["_sex"])[0], _fin=None, _lv=None,
                 _res3=sum((y["_fin"] <= 3) - min(1.0, 2.4 / y["_odds"]) for y in past) if len(past) >= 3 else None,
                 _avgf=sum(y["_fin"] for y in past) / len(past) if len(past) >= 3 else None,
                 _gap=sum((y["_pop"] - y["_fin"]) / y["_n"] for y in past if y.get("_pop")) / len(past) if len(past) >= 3 else None)
        nx = [y["_nx"] for y in byrace[p["race_id"]] if y is not p and y.get("_nx") and y["_nx"]["date"] < date and y["_nx"].get("_fin")]
        if len(nx) >= 5:
            r["_lv"] = sum(y["_fin"] <= 3 for y in nx) / len(nx); r["_lvw"] = sum(y["_fin"] == 1 for y in nx)
        # 重賞・リステッドは、海外や地方を使ってきた馬が多い。履歴はJRAだけなので「休み明け」「叩き2戦目」を誤って付けてしまう
        #   （2026-11-28 ジャパンカップ: 海外帰りのカランダガン・ゴリアット・マスカレードボールに「休み明け180日以上」が付いた）→ この2つは重賞では付けない
        graded = bool(re.search(r"G(I{1,3}|[1-3])|Ｇ|\(L\)| L$|リステッド", str(h.get("レース名") or "") + " " + str(h.get("条件") or "")))
        v = []
        for i, k in enumerate(FLAGS):
            if graded and k in ("休み明け 180日以上", "叩き2戦目×前走6着以下"):
                continue
            try:
                if HT.H[k](r):
                    v.append(i)
            except (TypeError, KeyError):
                pass
        if v:
            out[f"{h['競馬場']}|{int(h['R'])}|{int(h['馬番'])}"] = v
    return out


def _prep_all(rows):
    """hypo_test.prep と同じ前処理を、期間で絞らずに返す（prep は2017年以降・着順ありだけを返すため、同じ行オブジェクトに付いた値を使う）"""
    import ev_engine as _E
    orig = _E.load_rows
    _E.load_rows = lambda: rows
    try:
        HT.prep()
    finally:
        _E.load_rows = orig
    return [r for r in rows if r.get("馬名")]


if __name__ == "__main__":
    main()

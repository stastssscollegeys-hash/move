# -*- coding: utf-8 -*-
"""ledger_newidx.py — その年に出した予想（公開台帳 public_ledger.json）の全レースに、新しい物差しを付け直して成績を見直す。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示）: 「新しい指数で、このスキルで予想した今年2026年の全てのデータを更新して、スキルに反映」。
付けるもの（台帳の各レースに newidx という欄を足す。印・買い目・金額・結果は書き換えない）:
  ・時計の指数（yoko_hikaku.py）: ◎と勝ち馬の「近3走の最良指数」がレース内で何位か
  ・勝ち馬の型（winner_profile.py）: ◎と勝ち馬の ★の数−▼の数
  ・レーティング（g1_rating.py・G1だけ）: ◎と勝ち馬のレーティングの順位、1位と2位の差
見るもの: ◎がどの区分のときに来たか／買い目の回収率が区分でどう違ったか／勝ち馬はどの区分にいたか／「指数1位を◎にしていたら」の成績。
⚠ ★▼の表は今年の結果も含めて作ってある（後から当てはめた数字）。指数は、そのレースより前の成績だけで出している。台帳は年に約220レースなので、向きを見るための数字。
  python ledger_newidx.py [--year 2026]     → db/public_ledger.json（newidx を追記・前の版は .bak_newidx）／db/ledger_newidx_{年}.json／docs/keiba_ledger_newidx_{年}.md
"""
from __future__ import annotations
import argparse, collections, itertools, json, shutil, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import g1_rating
import winner_profile as WP
import yoko_hikaku as YH
from course_profile import meters
from ev_by_class import klass

LEDGER = WP.DB / "public_ledger.json"


def lab_idx(p):
    return "指数なし" if p is None else "1位" if p == 1 else "2〜3位" if p <= 3 else "4〜6位" if p <= 6 else "7位以下"


def lab_flag(s):
    return "買い側（★が多い）" if s > 0 else "消し側（▼が多い）" if s < 0 else "どちらでもない"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", default="2026")
    a = ap.parse_args()
    Y = a.year
    # ① 勝ち馬の型（★−▼）: その年の全出走に付ける
    cards = json.loads(WP.OUT.read_text(encoding="utf-8"))["cards"]
    S, flag = {}, {}
    for f in WP.iter_files():
        import re
        y = re.search(r"(\d{4})", f.stem).group(1)
        if int(y) < int(Y) - 3 or y > Y:
            continue
        for k, hs in sorted(WP.race_groups(f).items()):
            h0 = hs[0]
            surf = str(h0.get("距離") or "")[:1]
            m = meters(h0.get("距離"))
            cls = klass(h0)
            course = f"{k[1]}{surf}{m}m"
            if k[0][:4] == Y:
                conds = WP.conds_of(k, h0, surf, m, cls, course)
                for h in hs:
                    if h.get("着順int"):
                        got = WP.marks_for(WP.feats(h, S.get(h.get("horse_id") or h.get("馬名")), surf, m, cls, course), conds, cards)
                        flag[(k[0], k[1], k[2], int(h["馬番"]))] = sum(1 if g == "★" else -1 for g, _ in got)
            for h in hs:
                if h.get("着順int"):
                    WP.update(S, h, len(hs), surf, m, cls, course)
    print(f"★▼ を付けた {len(flag):,}頭（{Y}年）", flush=True)
    del S
    # ② 時計の指数の順位: そのレースより前の成績だけで
    rows = YH.collect()
    past = collections.defaultdict(list)
    idx, info = {}, {}
    ALL = collections.defaultdict(lambda: [0, 0, 0, 0.0])
    for key, grp in itertools.groupby(rows, key=lambda r: r["key"]):
        grp = list(grp)
        if key[0][:4] == Y:
            best = {}
            for r in grp:
                v = [x for s, x in past[r["hid"]] if s == r["surf"] and x is not None][-3:]
                if v:
                    best[r["uma"]] = max(v)
            rk = {u: i + 1 for i, u in enumerate(sorted(best, key=lambda u: -best[u]))}
            for r in grp:
                idx[(key[0], key[1], key[2], r["uma"])] = rk.get(r["uma"])
                info[(key[0], key[1], key[2], r["uma"])] = (r["fin"], r["odds"], r["pop"], r["name"], r["sexage"])
                e = ALL[lab_idx(rk.get(r["uma"]))]
                e[0] += 1; e[1] += r["fin"] == 1; e[2] += r["fin"] <= 3; e[3] += r["odds"] * 100 if r["fin"] == 1 else 0
            info[(key[0], key[1], key[2])] = (grp[0]["race"], grp[0]["cls"])
        for r in grp:
            past[r["hid"]].append((r["surf"], r["adj"]))
    del rows, past
    print(f"時計の指数の順位を付けた {len(idx):,}頭", flush=True)
    # ③ 台帳に付ける
    L = json.loads(LEDGER.read_text(encoding="utf-8"))
    shutil.copy(LEDGER, LEDGER.with_suffix(".json.bak_newidx"))
    T = collections.defaultdict(lambda: [0, 0, 0, 0, 0])              # (切り口, 区分) → [R, ◎勝, ◎3着内, 出資, 回収]
    WN = collections.Counter()
    ALT = [0, 0, 0, 0.0]                                              # 指数1位を◎にしていたら
    n = 0
    seen = set()
    for x in L:
        if x["date"][:4] != Y or not x.get("marks") or not x.get("venue"):
            continue
        k = (x["date"], x["venue"], int(x["R"]))
        hon = next((int(u) for u, mk in x["marks"].items() if mk == "◎"), None)
        win = (x.get("top3") or [None])[0]
        if hon is None or (k + (hon,)) not in info:
            continue
        rname, cls = info.get(k, ("", ""))
        rt = g1_rating.lookup(Y, rname) if cls == "重賞" else {}
        rr = {}
        if rt:
            for u in [u for (d, v, R, u) in [kk for kk in info if len(kk) == 4 and kk[:3] == k]]:
                nm = g1_rating.nk(info[k + (u,)][3])
                v = rt.get(nm)
                if v and v[0].isdigit():
                    rr[u] = int(v.split()[0]) + (4 if info[k + (u,)][4][:1] == "牝" else 0)
        srt = sorted(rr.values(), reverse=True)
        rrank = lambda u: (1 + sum(1 for z in srt if z > rr[u])) if u in rr else None
        fin = info[k + (hon,)][0]
        x["newidx"] = dict(hon_idx=idx.get(k + (hon,)), hon_flag=flag.get(k + (hon,), 0), win_idx=idx.get(k + (win,)) if win else None, win_flag=flag.get(k + (win,), 0) if win else None,
                           hon_rating=rrank(hon) if rr else None, win_rating=rrank(win) if (rr and win) else None, rating_gap=(srt[0] - srt[1]) if len(srt) >= 2 else None)
        n += 1
        if x["kind"] in ("公開", "全レース参考"):
            for cut, lab in (("◎の時計の指数", lab_idx(x["newidx"]["hon_idx"])), ("◎の★▼", lab_flag(x["newidx"]["hon_flag"])), ("計", "計"),
                             ("◎の指数×★▼", ("指数3位以内" if (x["newidx"]["hon_idx"] or 99) <= 3 else "指数4位以下・なし") + "・" + ("消し側" if x["newidx"]["hon_flag"] < 0 else "消し側でない"))):
                e = T[(cut, lab)]
                e[0] += 1; e[1] += fin == 1; e[2] += fin <= 3; e[3] += x["stake"]; e[4] += x["ret"]
            if k not in seen and win:
                seen.add(k)
                WN[("勝ち馬の時計の指数", lab_idx(x["newidx"]["win_idx"]))] += 1
                WN[("勝ち馬の★▼", lab_flag(x["newidx"]["win_flag"] or 0))] += 1
                top = next((u for (d, v, R, u), p in ((kk, idx[kk]) for kk in idx if kk[:3] == k) if p == 1), None)
                if top is not None:
                    f2, o2 = info[k + (top,)][0], info[k + (top,)][1]
                    ALT[0] += 1; ALT[1] += f2 == 1; ALT[2] += f2 <= 3; ALT[3] += o2 * 100 if f2 == 1 else 0
    LEDGER.write_text(json.dumps(L, ensure_ascii=False, indent=1), encoding="utf-8")
    out = dict(year=Y, races=n, cuts={f"{c}|{l}": v for (c, l), v in T.items()}, winners={f"{c}|{l}": v for (c, l), v in WN.items()}, alt_idx1=ALT, all_runners={k: v for k, v in ALL.items()})
    (WP.DB / f"ledger_newidx_{Y}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    M = [f"# {Y}年に出した予想を、新しい物差しで見直す（台帳 {n}レース）",
         "作り方 `python ledger_newidx.py`。時計の指数はそのレースより前の成績だけで出した。★▼の表は今年の結果も含めて作ってある（後から当てはめた数字）。",
         "金額は「買ったとした場合」。公開と全レース参考を合わせた数字。", ""]
    for cut in ("計", "◎の時計の指数", "◎の★▼", "◎の指数×★▼"):
        M += [f"## {cut}", "| 区分 | レース | ◎の勝率 | ◎の3着内率 | 買い目の出資→回収 | 回収率 |", "|---|---|---|---|---|---|"]
        for (c, l), e in sorted(T.items(), key=lambda kv: -kv[1][0]):
            if c == cut:
                M.append(f"| {l} | {e[0]} | {e[1]/e[0]*100:.1f}% | {e[2]/e[0]*100:.1f}% | {e[3]:,.0f}→{e[4]:,.0f} | {e[4]/e[3]*100 if e[3] else 0:.1f}% |")
        M.append("")
    M += ["## 勝ち馬はどこにいたか", "| 物差し | 区分 | レース |", "|---|---|---|"]
    for (c, l), v in sorted(WN.items()):
        M.append(f"| {c} | {l} | {v} |")
    M += ["", f"## 時計の指数1位を◎にしていたら（同じ {ALT[0]}レース）", f"勝率 {ALT[1]/max(ALT[0],1)*100:.1f}%・3着内 {ALT[2]/max(ALT[0],1)*100:.1f}%・単勝回収 {ALT[3]/max(ALT[0],1):.1f}%", "",
          f"## {Y}年の全出走（台帳に関係なく）: 近3走の最良指数の順位ごと", "| 順位 | 頭数 | 勝率 | 3着内率 | 単勝回収 |", "|---|---|---|---|---|"]
    for l in ("1位", "2〜3位", "4〜6位", "7位以下", "指数なし"):
        e = ALL.get(l)
        if e and e[0]:
            M.append(f"| {l} | {e[0]:,} | {e[1]/e[0]*100:.1f}% | {e[2]/e[0]*100:.1f}% | {e[3]/e[0]:.1f}% |")
    md = Path(__file__).resolve().parents[2] / "docs" / f"keiba_ledger_newidx_{Y}.md"
    md.write_text("\n".join(M), encoding="utf-8")
    print("\n".join(M[4:]))
    print("\n保存:", LEDGER, "／", md)


if __name__ == "__main__":
    main()

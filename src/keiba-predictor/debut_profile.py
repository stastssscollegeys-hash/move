# -*- coding: utf-8 -*-
"""debut_profile.py — 新馬戦の型（過去走が無いレースで、血統・厩舎・騎手・調教・馬体から何が言えるか）。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示）: 「新馬戦は血統・調教・追い切りを見てほしい」。winner_profile.py は前走の特徴が中心で、新馬戦には印が1つも付かなかった。
  条件 = 新馬（全部）／新馬:芝／新馬:ダ／新馬:芝ダ×距離帯
  特徴 = 父・母父（出走の多い種牡馬だけ）・騎手・厩舎・性・馬体重・枠・デビューの時期・当日の人気
         調教（JRA-VAN の坂路・ウッド。2026-10 まで）: 直近14日の最良（坂路／ウッド。その日の中央値との差）・最終追い切りの終い1F・21日の本数
  数字と ★▼ の付け方は winner_profile.py と同じ（3着内A/E が前半・後半とも同じ向き。出走が少ないので各200頭以上・8%以上のずれ）
⚠ 調教の時計は 2026-11 以降のデータが無い（JRA-VAN 終了）。当日の出走馬に当てはめるときは 父・母父・騎手・厩舎・馬体重だけになる。
   追い切りの評価と乗り手は Web の記事から集めて oikiri_rider.py に記録する（SKILL §0h）。
出力: db/debut_profile.json ／ docs/keiba_debut_profile.md
  python debut_profile.py                      # 作り直す
  python debut_profile.py --holdout 20250101   # 2024年までで印を付け、2025年以後で確かめる
  python debut_profile.py --date 20261206      # その日の新馬戦の出走馬に当てはめる（web_live のあと）
"""
from __future__ import annotations
import argparse, bisect, collections, datetime, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import winner_profile as WP
from course_profile import meters
from ev_by_class import klass

OUT = WP.DB / "debut_profile.json"
OUT_MD = Path(__file__).resolve().parents[2] / "docs" / "keiba_debut_profile.md"
FEATS = ["当日の人気", "父", "母父", "騎手", "厩舎", "性", "馬体重", "枠", "デビューの時期",
         "調教 坂路の最良（14日）", "調教 ウッドの最良（14日）", "調教 最終追い切りの終い", "調教 本数（21日）"]
MIN_NAME = 150          # 父・母父・騎手・厩舎は、新馬戦の出走がこの数以上の名前だけ表に出す


def q4(v, cuts, labs):
    return WP.band(v, cuts, labs)


def chokyo_feats(CK, hid, d):
    v = CK.get(str(hid or "")) if CK else None
    if not v:
        return None
    ds = [x[0] for x in v]
    j = bisect.bisect_left(ds, d)
    day = datetime.date(int(d[:4]), int(d[4:6]), int(d[6:8]))
    d14 = (day - datetime.timedelta(days=14)).strftime("%Y%m%d")
    d21 = (day - datetime.timedelta(days=21)).strftime("%Y%m%d")
    w14 = [x for x in v[:j] if x[0] >= d14]
    hs = [x[4] for x in w14 if x[1] == "坂路" and x[4] is not None]
    ws = [x[4] for x in w14 if x[1].startswith("ウッド") and x[4] is not None]
    return dict(n21=sum(1 for x in v[:j] if x[0] >= d21), hb=min(hs) if hs else None, wb=min(ws) if ws else None, l1=w14[-1][5] if w14 else None)


def feats(r, cf, names, cuts=None):
    f = {}
    if r.get("人気"):
        f["当日の人気"] = WP.band(int(r["人気"]), [1, 3, 6, 9], WP.POPS)
    for k, col in (("父", "父"), ("母父", "母父"), ("騎手", "騎手"), ("厩舎", "厩舎")):
        v = str(r.get(col) or "").replace(" ", "")
        if v and (names is None or v in names[k]):
            f[k] = v
    sa = str(r.get("性齢") or "")
    if sa[:1]:
        f["性"] = "牝" if sa[0] == "牝" else "牡・せん"
    w, _ = WP.weight_of(r.get("馬体重"))
    if w:
        f["馬体重"] = WP.band(w, [419, 449, 479, 509], ["419kg以下", "420〜449kg", "450〜479kg", "480〜509kg", "510kg以上"])
    try:
        f["枠"] = WP.band(int(r.get("枠")), [3, 6], ["内（1〜3枠）", "中（4〜6枠）", "外（7〜8枠）"])
    except (TypeError, ValueError):
        pass
    mo = int(str(r["date"])[4:6])
    f["デビューの時期"] = "6〜8月" if 6 <= mo <= 8 else "9〜10月" if mo in (9, 10) else "11〜12月" if mo >= 11 else "1〜3月（3歳）" if mo <= 3 else "4〜5月（3歳）"
    if cf is not None:
        f["調教 本数（21日）"] = WP.band(cf["n21"], [0, 2, 4, 6], ["0本", "1〜2本", "3〜4本", "5〜6本", "7本以上"])
        Q = ["上位25%（速い）", "25〜50%", "50〜75%", "下位25%（遅い）"]
        for key, lab in (("hb", "調教 坂路の最良（14日）"), ("wb", "調教 ウッドの最良（14日）"), ("l1", "調教 最終追い切りの終い")):
            if cf[key] is not None and cuts and cuts.get(key):
                f[lab] = WP.band(cf[key], cuts[key], Q)
    return f


def collect():
    import chokyo
    CK = chokyo.load()
    raw = []
    for f in WP.iter_files():
        for k, hs in sorted(WP.race_groups(f).items()):
            h0 = hs[0]
            if klass(h0) != "新馬":
                continue
            surf = str(h0.get("距離") or "")[:1]
            m = meters(h0.get("距離"))
            ok = [h for h in hs if h.get("着順int") and h.get("単勝オッズ")]
            if surf not in ("芝", "ダ") or len(ok) < 5 or sum(1 for h in ok if h["着順int"] == 1) != 1:
                continue
            tot = sum(1 / float(h["単勝オッズ"]) for h in ok)
            conds = ("新馬", f"新馬:{surf}", f"新馬:{surf}{WP.dist_band(m)}")
            for h in ok:
                raw.append((conds, h, chokyo_feats(CK, h.get("horse_id"), k[0]) if k[0] <= "20261101" else None, (1 / float(h["単勝オッズ"])) / tot, k[0], len(hs)))
        print("読み込み", f.name, f"{len(raw):,}頭", flush=True)
    cnt = {k: collections.Counter(str(h.get(k) or "").replace(" ", "") for _, h, _, _, _, _ in raw) for k in ("父", "母父", "騎手", "厩舎")}
    names = {k: {n for n, c in v.items() if n and c >= MIN_NAME} for k, v in cnt.items()}
    cuts = {}                       # 調教の区切り＝新馬戦に出た馬の実際の分布の4等分（その日の中央値との差。小さいほど速い）
    for key in ("hb", "wb", "l1"):
        vs = sorted(cf[key] for _, _, cf, _, _, _ in raw if cf and cf[key] is not None)
        cuts[key] = [round(vs[len(vs) * i // 4], 2) for i in (1, 2, 3)] if len(vs) >= 100 else None
    print("調教の区切り（秒・その日の中央値との差）:", cuts)
    recs = []
    for conds, h, cf, q, d8, n in raw:
        w = h["着順int"] == 1
        recs.append((conds, feats(h, cf, names, cuts), int(h.get("人気") or 0), q, w, h["着順int"] <= 3, float(h["単勝オッズ"]) * 100 if w else 0.0, d8, n))
    return recs, names


def md(cards, meta):
    WP.FEATS = FEATS
    L = ["# 新馬戦の型（血統・厩舎・騎手・調教・馬体）",
         f"作成 {meta['made']}・新馬戦の出走 {meta['runners']:,}頭（2016年〜）。A/E＝実際の数÷人気から見込まれる数。★＝人気のわりに来る・▼＝来ない（前半〜2021・後半2022〜が同じ向き）。",
         f"検定 {meta['tests']:,}通りのうち ★▼ は {meta['flags']}（偶然だけでも約{meta['chance']}は出る）。調教の時計は 2026-10 まで（JRA-VAN）。", ""]
    for c in sorted(cards):
        L.append(WP.md_card(c, cards[c]))
        L.append("")
    return "\n".join(L)


def build():
    recs, names = collect()
    cards, tests, flags, _ = WP.aggregate(recs, mins=(200, .08))
    meta = dict(made=datetime.date.today().isoformat(), runners=len(recs), tests=tests, flags=flags, chance=round(tests * 0.0027 / 2, 1))
    OUT.write_text(json.dumps(dict(meta=meta, cards=cards, names={k: sorted(v) for k, v in names.items()}), ensure_ascii=False), encoding="utf-8")
    OUT_MD.write_text(md(cards, meta), encoding="utf-8")
    print(f"新馬戦 {len(recs):,}頭 ／ 検定 {tests:,}通りのうち ★▼ {flags}（偶然だけで出る見込み 約{meta['chance']}）")
    for c in ("新馬", "新馬:芝", "新馬:ダ"):
        fl = sorted(((v["ae3"], ft, lv, v["n"], v["mark"]) for ft in FEATS for lv, v in cards[c].get(ft, {}).items() if v["mark"]), reverse=True)
        print(f"■ {c}: " + " ／ ".join(f"{m}{ft}＝{lv} {a}（{n:,}頭）" for a, ft, lv, n, m in fl))
    print("保存:", OUT, "／", OUT_MD)


def holdout(cut):
    recs, names = collect()
    old = [r for r in recs if r[7] < cut]
    new = [r for r in recs if r[7] >= cut]
    ds = sorted(r[7] for r in old)
    cards, tests, flags, base = WP.aggregate(old, split=ds[len(ds) // 2], mins=(200, .08))
    print(f"{cut[:4]}年より前の {len(old):,}頭で ★▼ {flags} → {cut[:4]}年以後の {len(new):,}頭に当てはめる")
    T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0, 0.0])
    for conds, fz, pop, q, w, t3, pay, d8, n in new:
        b = base[(min(pop, 14), min(n, 16) // 4)]
        got = WP.marks_for(fz, conds, cards)
        s = sum(1 if g == "★" else -1 for g, _ in got)
        ck = [g for g, t in got if "調教" in t]
        keys = ["★が2つ以上多い" if s >= 2 else "★が1つ多い" if s == 1 else "同数・印なし" if s == 0 else "▼が1つ多い" if s == -1 else "▼が2つ以上多い", "全馬"]
        if ck:
            keys.append("調教の印だけ: " + ("★あり" if "★" in ck and "▼" not in ck else "▼あり" if "▼" in ck and "★" not in ck else "両方"))
        for kk in keys:
            e = T[kk]
            e[0] += 1; e[1] += w; e[2] += t3; e[3] += pay; e[4] += q; e[5] += b[1] / b[0]
    out = {}
    for kk in ("★が2つ以上多い", "★が1つ多い", "同数・印なし", "▼が1つ多い", "▼が2つ以上多い", "調教の印だけ: ★あり", "調教の印だけ: ▼あり", "全馬"):
        e = T.get(kk)
        if e and e[0]:
            print(f"  {kk:<16} {e[0]:6,}頭 勝率{e[1]/e[0]*100:5.1f}% 3着内{e[2]/e[0]*100:5.1f}% 単勝回収{e[3]/e[0]:6.1f}% 勝ちA/E {e[1]/e[4]:.2f} 3着内A/E {e[2]/e[5]:.2f}")
            out[kk] = [e[0], e[1], e[2], round(e[3]), round(e[4], 1), round(e[5], 1)]
    (WP.DB / "debut_profile_holdout.json").write_text(json.dumps(dict(cut=cut, flags=flags, result=out), ensure_ascii=False, indent=1), encoding="utf-8")


def apply_date(date, only):
    import web_live as W
    D = json.loads(OUT.read_text(encoding="utf-8"))
    cards, names = D["cards"], {k: set(v) for k, v in D["names"].items()}
    P = json.loads((WP.BASE / "daily_pdca" / "web_live" / f"{date}_web_probs.json").read_text(encoding="utf-8"))["races"]
    for key, R in sorted(P.items(), key=lambda kv: str(kv[1].get("start") or "").zfill(5)):
        if "新馬" not in (R.get("title") or "") + (R.get("cond") or "") or (only and key not in only):
            continue
        surf = str(R.get("dist") or "")[:1]
        m = meters(R.get("dist"))
        conds = ("新馬", f"新馬:{surf}", f"新馬:{surf}{WP.dist_band(m)}")
        try:
            _, rows = W.parse_race(R["rid"])
        except Exception as e:
            print("出走表が読めない", key, str(e)[:50])
            continue
        pops = {h["uma"]: i + 1 for i, h in enumerate(sorted(R["horses"], key=lambda h: h.get("odds") or 999))}
        print(f"\n■ {key} {R.get('title', '')} {R.get('dist', '')}（調教の時計は未取得＝父・母父・騎手・厩舎・馬体重だけ）")
        for h in rows:
            r = {"date": date, "人気": pops.get(h["uma"]), "父": h["sire"], "母父": h["damsire"], "騎手": W.jockey_key(h["jockey"], set())[0] if hasattr(W, "jockey_key") else h["jockey"],
                 "厩舎": W.nfkc(h["trainer"]), "性齢": h["sexage"], "馬体重": h["weight"], "枠": h["waku"]}
            got = WP.marks_for(feats(r, None, names), conds, cards)
            s = sum(1 if g == "★" else -1 for g, _ in got)
            print(f"  {h['uma']}{h['name']}（{pops.get(h['uma'])}人気）父{h['sire']}・母父{h['damsire']}・{h['jockey']}・{h['trainer']} {('＋' if s > 0 else '') + str(s) if got else ''} " + " ".join(t for _, t in got))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--holdout", nargs="?", const="20250101")
    ap.add_argument("--date")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    if a.holdout:
        holdout(a.holdout)
    elif a.date:
        apply_date(a.date, a.only)
    else:
        build()


if __name__ == "__main__":
    main()

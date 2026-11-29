# -*- coding: utf-8 -*-
"""winner_profile.py — 「この条件では、どんな馬が勝ちやすいか」をレース前に分かる特徴で引ける表（勝ち馬の型）。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示）: 「勝った馬の特徴・タイムなど細かな情報まで全部入れて、レースや条件ごとにどんな馬が勝ちやすいかを参考にできるようにして。今までのデータも全部確かめて」。
course_profile.py（結果側＝人気・枠・脚質・ペース・時計の型カード）と役割を分け、こちらは**レース前に分かる特徴**だけで作る。
  条件 = 全体／芝ダ×距離帯／クラス／コース（競馬場×芝ダ×距離）／重賞（レース名）
  特徴 = 前走の着順・人気・上がり順位・位置取り／前走からの間隔・距離の変化・芝ダ替わり・場替わり・クラスの上下／騎手の乗り替わり／
         キャリア／同じコースの実績／近3走の位置取り（想定脚質）／年齢・性・斤量・枠・馬体重・馬体重の増減／当日の人気帯
  数字 = 出走・勝率・3着内率・単勝回収率・勝ちA/E（勝った数÷オッズから見込まれる勝ち数）・3着内A/E（3着内の数÷同じ人気の馬の平均から見込まれる数）
         A/E が1なら人気どおり。1より大きければ、人気のわりに来ている（市場が軽く見ている）
  検証 = 前半（〜2021）と後半（2022〜）で3着内A/Eが同じ向きにずれ、全体で偶然とは言いにくい（|z|≥3）ものにだけ ★買い／▼消し を付ける
⚠ 使い方の決まり: ★▼は説明・同点決勝・穴党版の軸選びの材料。確率のモデルには入れていない（入れるなら ev_engine.py --walk で確かめてから。SKILL §2）。
   条件×特徴を数千通り見ているので、★▼にも偶然は混ざる（実行時に「偶然で出る見込みの数」を表示する）。脚質は近3走の通過順から付けた想定。
出力: db/winner_profile.json ／ db/winner_profile_state.pkl（馬ごとの直近の状態）／ 競馬予想レポート/勝ち馬の型/*.md ／ docs/keiba_winner_profile.md
  python winner_profile.py                          # 全部作り直す（数分）
  python winner_profile.py --course 東京芝2400m      # コースのカード
  python winner_profile.py --race ジャパンカップ      # 重賞のカード
  python winner_profile.py --cls 2勝                 # クラスのカード
  python winner_profile.py --date 20261129           # その日の全レース: 出走馬に★▼を当てはめる（終わった日は着順つき＝答え合わせ）
  python winner_profile.py --date 20261206 --only 中京11
  python winner_profile.py --holdout 20250101        # 2024年までで印を付け、2025年以後に当てはめて確かめる（結果 db/winner_profile_holdout.json）
"""
from __future__ import annotations
import argparse, collections, datetime, json, math, pickle, re, statistics, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from course_profile import style_of, meters, tsec, fmt_t
from ev_by_class import klass

BASE = Path.home() / "Desktop" / "競馬予想レポート"
DB = BASE / "daily_pdca" / "db"
SRC = DB / "history_target"
OUT = DB / "winner_profile.json"
STATE = DB / "winner_profile_state.pkl"
OUT_DIR = BASE / "勝ち馬の型"
OUT_MD = Path(__file__).resolve().parents[2] / "docs" / "keiba_winner_profile.md"
SPLIT = "20220101"
CLS_ORD = {"新馬": 0, "未勝利": 0, "1勝": 1, "2勝": 2, "3勝": 3, "OP": 4, "重賞": 5}
FEATS = ["当日の人気", "前走の着順", "前走の人気", "前走の上がり順位", "前走の位置取り", "間隔", "距離の変化", "芝ダート替わり", "場替わり", "クラスの上下",
         "騎手", "キャリア", "同じコースの実績", "想定脚質", "年齢", "性", "斤量", "枠", "馬体重", "馬体重の増減"]
POPS = ["1番人気", "2〜3番人気", "4〜6番人気", "7〜9番人気", "10番人気以下"]


def band(v, cuts, labs):
    for c, l in zip(cuts, labs):
        if v <= c:
            return l
    return labs[-1]


def dist_band(m):
    return band(m, [1300, 1600, 2000, 2400], ["〜1300m", "1400〜1600m", "1700〜2000m", "2100〜2400m", "2500m〜"])


def weight_of(s):
    m = re.match(r"\s*(\d+)\s*(?:\(\s*([+\-−]?\d+)\s*\))?", str(s or ""))
    if not m:
        return None, None
    d = m.group(2)
    return int(m.group(1)), (int(d.replace("−", "-")) if d else None)


def days(a, b):
    try:
        return (datetime.date(int(b[:4]), int(b[4:6]), int(b[6:8])) - datetime.date(int(a[:4]), int(a[4:6]), int(a[6:8]))).days
    except ValueError:
        return None


def feats(r, st, surf, m, cls, course):
    """レース前に分かる特徴 → {特徴: 水準}。st は、その馬の前走までの状態（無ければ None）"""
    f = {}
    pop = r.get("人気")
    if pop:
        f["当日の人気"] = band(int(pop), [1, 3, 6, 9], POPS)
    if st is None:
        for k in ("前走の着順", "間隔", "キャリア"):
            f[k] = "初出走"
    else:
        f["前走の着順"] = band(st["fin"], [1, 3, 5, 9], ["1着", "2〜3着", "4〜5着", "6〜9着", "10着以下"])
        if st.get("pop"):
            f["前走の人気"] = band(st["pop"], [1, 3, 6, 9], POPS)
        if st.get("uprank"):
            f["前走の上がり順位"] = band(st["uprank"], [1, 3, 6], ["1位", "2〜3位", "4〜6位", "7位以下"])
        if st.get("style"):
            f["前走の位置取り"] = st["style"]
        d = days(st["date"], str(r["date"]))
        if d is not None and d > 0:
            f["間隔"] = band(d, [14, 35, 63, 119, 179], ["連闘〜中1週", "中2〜4週", "中5〜8週", "中9〜16週", "中17〜25週", "半年以上"])
        if st.get("m") and m:
            dm = m - st["m"]
            f["距離の変化"] = "400m以上短縮" if dm <= -400 else "短縮" if dm < 0 else "同じ距離" if dm == 0 else "延長" if dm < 400 else "400m以上延長"
        if st.get("surf"):
            f["芝ダート替わり"] = "同じ" if st["surf"] == surf else f"{st['surf']}→{surf}"
        f["場替わり"] = "同じ競馬場" if st.get("venue") == r.get("競馬場") else "別の競馬場"
        if cls in CLS_ORD and st.get("cls") in CLS_ORD:
            a, b = CLS_ORD[st["cls"]], CLS_ORD[cls]
            f["クラスの上下"] = ("昇級（前走1着）" if st["fin"] == 1 else "格上に挑戦") if b > a else "同じクラス" if a == b else "クラスを下げた"
        if st.get("jockey") and r.get("騎手"):
            f["騎手"] = "前走と同じ" if st["jockey"].replace(" ", "") == str(r["騎手"]).replace(" ", "") else "乗り替わり"
        f["キャリア"] = band(st["runs"], [2, 5, 10, 20], ["1〜2戦", "3〜5戦", "6〜10戦", "11〜20戦", "21戦以上"])
        cr = st["course"].get(course)
        f["同じコースの実績"] = "初めて" if not cr else "3着内あり" if cr[1] else "出走あり・3着内なし"
        ss = [s for s in st["styles"][-3:] if s]
        if ss:
            front = sum(s in ("逃げ", "先行") for s in ss) / len(ss)
            f["想定脚質"] = "逃げ" if ss.count("逃げ") * 2 > len(ss) else "前め" if front >= .67 else "後ろ" if front <= .34 else "中団"
    sa = str(r.get("性齢") or "")
    if sa[:1]:
        f["性"] = "牝" if sa[0] == "牝" else "牡・せん"
    ag = re.search(r"(\d+)", sa)
    if ag:
        f["年齢"] = band(int(ag.group(1)), [2, 3, 4, 5, 6], ["2歳", "3歳", "4歳", "5歳", "6歳", "7歳以上"])
    try:
        kg = float(r.get("斤量_kg"))
        f["斤量"] = band(kg, [53, 55, 57], ["53kg以下", "53.5〜55kg", "55.5〜57kg", "57.5kg以上"])
    except (TypeError, ValueError):
        pass
    try:
        f["枠"] = band(int(r.get("枠")), [3, 6], ["内（1〜3枠）", "中（4〜6枠）", "外（7〜8枠）"])
    except (TypeError, ValueError):
        pass
    w, dw = weight_of(r.get("馬体重"))
    if w:
        f["馬体重"] = band(w, [439, 479, 519], ["439kg以下", "440〜479kg", "480〜519kg", "520kg以上"])
    if dw is not None and st is not None:
        f["馬体重の増減"] = band(dw, [-10, -4, 3, 9], ["10kg以上減", "4〜8kg減", "±2kg以内", "4〜8kg増", "10kg以上増"])
    return f


def update(S, r, n, surf, m, cls, course):
    hid = r.get("horse_id") or r.get("馬名")
    st = S.get(hid)
    if st is None:
        st = S[hid] = dict(runs=0, course={}, styles=[], name=r.get("馬名") or "")
    fin = r.get("着順int") or 99
    sty = style_of(r.get("コーナー通過"), n)
    st.update(date=str(r["date"]), fin=fin, pop=int(r["人気"]) if r.get("人気") else None, uprank=r.get("後3F順位"), style=sty, m=m, surf=surf,
              venue=r.get("競馬場"), cls=cls, jockey=r.get("騎手") or "", name=r.get("馬名") or st.get("name") or "")
    st["runs"] += 1
    st["styles"] = (st["styles"] + [sty])[-3:]
    c = st["course"].setdefault(course, [0, 0])
    c[0] += 1
    c[1] += fin <= 3


def iter_files():
    for f in sorted(SRC.glob("results_*.json")):
        yield f
    for f in sorted((SRC.parent / "history_web").glob("results_web_*.json")):
        yield f


def race_groups(f):
    rows = [r for r in json.loads(f.read_text(encoding="utf-8")) if not str(r.get("距離") or "").startswith("障")]
    races = collections.defaultdict(list)
    for r in rows:
        try:
            races[(str(r["date"]), r["競馬場"], int(float(r["R"])))].append(r)
        except (TypeError, ValueError, KeyError):
            continue
    return races


def conds_of(k, h0, surf, m, cls, course):
    conds = ["全体", f"{surf}{dist_band(m)}", f"クラス:{cls}", f"コース:{course}"]
    if str(h0.get("条件") or "")[:2] in ("G1", "G2", "G3"):
        nm = re.sub(r"^第?\d+回", "", (h0.get("レース名") or "").strip())
        if nm:
            conds.append(f"重賞:{nm}")
    return conds


def collect():
    S = {}                       # 馬 → 状態
    recs = []                    # (条件, 特徴, 人気, 市場の確率, 勝ち, 3着内, 払戻, 期, 頭数)
    wins = collections.defaultdict(list)       # 条件 → 勝ち馬の (タイム秒, 上がり, 上がり順位, 位置取り, 馬場)
    for f in iter_files():
        races = race_groups(f)
        for k in sorted(races):
            hs = races[k]
            h0 = hs[0]
            n = len(hs)
            surf = str(h0.get("距離") or "")[:1]
            m = meters(h0.get("距離"))
            cls = klass(h0)
            course = f"{k[1]}{surf}{m}m"
            ok = [h for h in hs if h.get("着順int") and h.get("単勝オッズ")]
            if surf in ("芝", "ダ") and m and len(ok) >= 5 and sum(1 for h in ok if h["着順int"] == 1) == 1:
                tot = sum(1 / float(h["単勝オッズ"]) for h in ok)
                conds = tuple(conds_of(k, h0, surf, m, cls, course))
                for h in ok:
                    st = S.get(h.get("horse_id") or h.get("馬名"))
                    fz = feats(h, st, surf, m, cls, course)
                    q = (1 / float(h["単勝オッズ"])) / tot
                    w = h["着順int"] == 1
                    recs.append((conds, fz, int(h.get("人気") or 0), q, w, h["着順int"] <= 3, float(h["単勝オッズ"]) * 100 if w else 0.0, k[0], n))
                    if w:
                        for c in conds:
                            wins[c].append((tsec(h.get("タイム")), h.get("後3F"), h.get("後3F順位"), style_of(h.get("コーナー通過"), n), h0.get("馬場状態") or ""))
            for h in hs:
                if h.get("着順int"):
                    update(S, h, n, surf, m, cls, course)
        del races
        print("読み込み", f.name, f"{len(recs):,}頭", flush=True)
    return S, recs, wins


def aggregate(recs, split=SPLIT, mins=None):
    """recs → (cards, 検定の数, ★▼の数)。split＝前半・後半の境目（recs の half は使わず、日付で分ける）"""
    # 人気×頭数帯 → 3着内の平均（3着内A/Eの見込み）
    base = collections.defaultdict(lambda: [0, 0])
    for conds, fz, pop, q, w, t3, pay, d8, n in recs:
        e = base[(min(pop, 14), min(n, 16) // 4)]
        e[0] += 1
        e[1] += t3
    A = collections.defaultdict(lambda: [0.0] * 12)       # (条件, 特徴, 水準) → 期ごとに [頭, 勝, 3着内, 払戻, 見込み勝, 見込み3着内]
    PB = collections.defaultdict(lambda: [0.0] * 3)       # (条件, 特徴, 水準, 人気帯) → [頭, 勝, 3着内]
    for conds, fz, pop, q, w, t3, pay, d8, n in recs:
        half = 0 if d8 < split else 1
        b = base[(min(pop, 14), min(n, 16) // 4)]
        e3 = b[1] / b[0]
        o = half * 6
        for c in conds:
            for ft, lv in list(fz.items()) + [("計", "計")]:
                a = A[(c, ft, lv)]
                a[o] += 1; a[o + 1] += w; a[o + 2] += t3; a[o + 3] += pay; a[o + 4] += q; a[o + 5] += e3
    cards = collections.defaultdict(dict)
    tests = flags = 0
    for (c, ft, lv), a in A.items():
        n0, n1 = a[0], a[6]
        n = n0 + n1
        if n < (8 if c.startswith("重賞:") else 30):       # 重賞は年1回なので少ない数でも表に出す（★▼は付かない）
            continue
        w, t3, pay, ew, e3 = a[1] + a[7], a[2] + a[8], a[3] + a[9], a[4] + a[10], a[5] + a[11]
        ae3 = t3 / e3 if e3 else None
        h0 = a[2] / a[5] if a[5] else None
        h1 = a[8] / a[11] if a[11] else None
        z = (t3 - e3) / math.sqrt(max(e3 * (1 - e3 / n), 1e-9))
        big = not c.startswith(("コース:", "重賞:"))
        nmin, dev = mins or ((1000, .05) if big else (150, .10))
        mark = ""
        if ft not in ("計", "当日の人気") and n0 >= nmin and n1 >= nmin and h0 and h1:
            tests += 1
            if abs(z) >= 3 and (h0 - 1) * (h1 - 1) > 0 and min(abs(h0 - 1), abs(h1 - 1)) >= dev:
                mark = "★" if ae3 > 1 else "▼"
                flags += 1
        cards[c].setdefault(ft, {})[lv] = dict(n=int(n), win=round(w / n * 100, 1), top3=round(t3 / n * 100, 1), roi=round(pay / n, 1),
                                               ae=round(w / ew, 2) if ew else None, ae3=round(ae3, 2) if ae3 else None,
                                               ae3_h=[round(h0, 2) if h0 else None, round(h1, 2) if h1 else None], z=round(z, 1), mark=mark)
    return cards, tests, flags, base


def build():
    S, recs, wins = collect()
    cards, tests, flags, _ = aggregate(recs)
    for c, ws in wins.items():
        if c not in cards:
            continue
        good = [x[0] for x in ws if x[0] and x[4] == "良"]
        ups = [x[1] for x in ws if x[1]]
        ur = [x[2] for x in ws if x[2]]
        sty = collections.Counter(x[3] for x in ws if x[3])
        cards[c]["_勝ち馬"] = dict(n=len(ws), time=fmt_t(statistics.median(good)) if good and c.startswith(("コース:", "重賞:")) else None,
                                up=round(statistics.median(ups), 1) if ups else None, up1=round(sum(1 for x in ur if x == 1) / len(ur) * 100) if ur else None,
                                up3=round(sum(1 for x in ur if x <= 3) / len(ur) * 100) if ur else None,
                                style={k: round(v / sum(sty.values()) * 100) for k, v in sty.items()})
    meta = dict(made=datetime.date.today().isoformat(), runners=len(recs), tests=tests, flags=flags, chance=round(tests * 0.0027 / 2, 1),
                last=max(str(v.get("date") or "") for v in S.values()))
    D = dict(meta=meta, cards=cards)
    OUT.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
    STATE.write_bytes(pickle.dumps({k: v for k, v in S.items() if (v.get("date") or "") >= "20240101"}))
    print(f"\n出走 {len(recs):,}頭 ／ 条件 {len(cards):,} ／ 検定 {tests:,}通りのうち ★▼ {flags}（前半・後半が同じ向きで |z|≥3。偶然だけで出る見込みは約{meta['chance']}）")
    write_md(D)
    return D


def holdout(cut="20250101"):
    """印が先の期間でも通用するか: cut より前の成績だけで ★▼ を付け（前半・後半の境目は期間の真ん中）、cut 以後の出走に当てはめる。"""
    S, recs, wins = collect()
    old = [r for r in recs if r[7] < cut]
    new = [r for r in recs if r[7] >= cut]
    ds = sorted(r[7] for r in old)
    cards, tests, flags, base = aggregate(old, split=ds[len(ds) // 2])
    print(f"{cut[:4]}年より前の {len(old):,}頭で ★▼ {flags}（検定 {tests:,}）→ {cut[:4]}年以後の {len(new):,}頭に当てはめる")
    T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0, 0.0])
    for conds, fz, pop, q, w, t3, pay, d8, n in new:
        b = base[(min(pop, 14), min(n, 16) // 4)]
        s = sum(1 if g == "★" else -1 for g, _ in marks_for(fz, conds, cards))
        k = "★が2つ以上多い" if s >= 2 else "★が1つ多い" if s == 1 else "同数・印なし" if s == 0 else "▼が1つ多い" if s == -1 else "▼が2つ以上多い"
        for kk in (k, "全馬"):
            e = T[kk]; e[0] += 1; e[1] += w; e[2] += t3; e[3] += pay; e[4] += q; e[5] += b[1] / b[0]
        if pop <= 5:
            e = T[k + "（5番人気以内）"]; e[0] += 1; e[1] += w; e[2] += t3; e[3] += pay; e[4] += q; e[5] += b[1] / b[0]
    out = {}
    for k in ("★が2つ以上多い", "★が1つ多い", "同数・印なし", "▼が1つ多い", "▼が2つ以上多い", "全馬"):
        for kk in (k, k + "（5番人気以内）"):
            e = T.get(kk)
            if e and e[0]:
                print(f"  {kk:<22} {e[0]:7,}頭 勝率{e[1]/e[0]*100:5.1f}% 3着内{e[2]/e[0]*100:5.1f}% 単勝回収{e[3]/e[0]:6.1f}% 勝ちA/E {e[1]/e[4]:.2f} 3着内A/E {e[2]/e[5]:.2f}")
                out[kk] = [e[0], e[1], e[2], round(e[3]), round(e[4], 1), round(e[5], 1)]
    (DB / "winner_profile_holdout.json").write_text(json.dumps(dict(cut=cut, flags=flags, tests=tests, result=out), ensure_ascii=False, indent=1), encoding="utf-8")


def md_card(c, card, short=False):
    L = [f"## {c}"]
    tot = card.get("計", {}).get("計")
    if tot:
        L.append(f"対象 {tot['n']:,}頭")
    wv = card.get("_勝ち馬")
    if wv:
        s = " ／ ".join(f"{k}{v}%" for k, v in sorted(wv["style"].items(), key=lambda x: -x[1]))
        L.append(f"勝ち馬 {wv['n']:,}頭（結果から）: " + (f"良の勝ち時計の中央値 {wv['time']} ／ " if wv.get("time") else "")
                 + f"上がり3Fの中央値 {wv['up']}秒 ／ 上がり1位 {wv['up1']}%・3位以内 {wv['up3']}% ／ 位置取り {s}")
    fl = [(ft, lv, v) for ft in FEATS for lv, v in card.get(ft, {}).items() if v["mark"]]
    if fl:
        L.append("")
        L.append("**人気のわりに来る・来ない（前半・後半とも同じ向き）**")
        for ft, lv, v in sorted(fl, key=lambda x: -x[2]["ae3"]):
            L.append(f"- {v['mark']} {ft}＝{lv}: 3着内A/E {v['ae3']}（前半{v['ae3_h'][0]}・後半{v['ae3_h'][1]}）／{v['n']:,}頭・勝率{v['win']}%・3着内{v['top3']}%・単勝回収{v['roi']}%")
    if short:
        return "\n".join(L)
    for ft in FEATS:
        lv = card.get(ft)
        if not lv:
            continue
        L += ["", f"### {ft}", "| 水準 | 出走 | 勝率 | 3着内率 | 単勝回収 | 勝ちA/E | 3着内A/E（前半・後半） | 印 |", "|---|---|---|---|---|---|---|---|"]
        for k, v in sorted(lv.items(), key=lambda x: -x[1]["win"]):
            L.append(f"| {k} | {v['n']:,} | {v['win']}% | {v['top3']}% | {v['roi']}% | {v['ae']} | {v['ae3']}（{v['ae3_h'][0]}・{v['ae3_h'][1]}） | {v['mark']} |")
    return "\n".join(L)


def write_md(D):
    OUT_DIR.mkdir(exist_ok=True)
    cards, meta = D["cards"], D["meta"]
    head = (f"作成 {meta['made']}（データは {meta['last']} まで・{meta['runners']:,}頭）。勝率・3着内率は、その特徴を持つ馬が実際に来た割合。\n"
            "A/E＝実際の数÷人気から見込まれる数。1なら人気どおり、1より大きければ人気のわりに来ている。★＝買い側・▼＝消し側（前半〜2021・後半2022〜が同じ向き）。\n"
            "脚質・時計・上がりは結果から付けた値。★▼は説明と同点決勝の材料で、確率の計算には入れていない。\n")
    for c, card in cards.items():
        if c.startswith(("コース:", "重賞:")) and card.get("計", {}).get("計", {}).get("n", 0) >= 300:
            (OUT_DIR / (re.sub(r'[\\/:*?"<>|]', "_", c) + ".md")).write_text("# 勝ち馬の型\n" + head + "\n" + md_card(c, card), encoding="utf-8")
    top = ["# 勝ち馬の型（レース前に分かる特徴 × 条件）", head,
           f"検定 {meta['tests']:,}通りのうち ★▼ は {meta['flags']}。偶然だけでも約{meta['chance']}は出る計算。", ""]
    for c in ["全体"] + sorted(k for k in cards if k[:1] in "芝ダ") + sorted(k for k in cards if k.startswith("クラス:")):
        top.append(md_card(c, cards[c]))
        top.append("")
    top.append("# コース・重賞ごとの ★▼（全部の表は Desktop/競馬予想レポート/勝ち馬の型/ に1条件1ファイル）")
    for c in sorted(k for k in cards if k.startswith(("コース:", "重賞:"))):
        if any(v["mark"] for ft in FEATS for v in cards[c].get(ft, {}).values()):
            top.append(md_card(c, cards[c], short=True))
            top.append("")
    OUT_MD.write_text("\n".join(top), encoding="utf-8")
    print("保存:", OUT, "／", OUT_MD, "／", OUT_DIR)


def load():
    return json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else build()


def marks_for(fz, conds, cards):
    """その馬に当てはまる ★▼。同じ特徴は1回だけ数える（全体→距離帯→クラス→コース→重賞の順に見て、いちばん細かい条件の印を採る）。
    重賞・オープンでは「間隔」の印を付けない（海外・地方を使った馬は、JRAの成績だけだと休み明けに見えるため）。"""
    top = any(c in ("クラス:重賞", "クラス:OP") for c in conds)
    got = {}
    for c in conds:
        for ft, lv in fz.items():
            if top and ft == "間隔":
                continue
            v = cards.get(c, {}).get(ft, {}).get(lv)
            if v and v["mark"]:
                got[ft] = (v["mark"], f"{v['mark']}{ft}＝{lv}〔{c.replace('コース:', '').replace('クラス:', '').replace('重賞:', '')} {v['ae3']}〕")
    return list(got.values())


def line(uma, name, pop, fz, conds, cards, tot, fin):
    got = marks_for(fz, conds, cards)
    s = sum(1 if g == "★" else -1 for g, _ in got)
    if fin is not None:
        k = "買い側" if s > 0 else "消し側" if s < 0 else "どちらでもない"
        tot[(k, "頭")] += 1
        tot[(k, "勝")] += fin == 1
        tot[(k, "3着内")] += fin <= 3
    if got or (fin is not None and fin <= 3):
        print(f"  {'' if fin is None else str(fin) + '着 '}{uma}{name}（{pop}）{('＋' if s > 0 else '') + str(s) if got else ''} " + " ".join(t for _, t in got))


_BY = None


def state_by_name():
    """馬名 → 直近の状態（winner_profile_state.pkl）。1回読んだら使い回す"""
    global _BY
    if _BY is None:
        _BY = {}
        for v in pickle.loads(STATE.read_bytes()).values():
            if v.get("name") and (v["name"] not in _BY or _BY[v["name"]]["date"] < v["date"]):
                _BY[v["name"]] = v
    return _BY


def flags_for_race(date, R, cards=None):
    """これから走るレース（web_probs の1レース）→ {馬番: (★の数−▼の数, [当てはまった印の文])}。web_compose.py・race_brief が使う。
    枠・年齢・斤量は出走表（web_probs）に無いので付かない。蓄積DBに成績の無い馬は「初出走」の扱い。"""
    cards = cards or load()["cards"]
    by = state_by_name()
    surf = str(R.get("dist") or "")[:1]
    m = meters(R.get("dist"))
    cls = klass({"条件": (R.get("cond") or "") + " " + (R.get("title") or ""), "レース名": R.get("title") or ""})
    course = f"{R['venue']}{surf}{m}m"
    conds = ["全体", f"{surf}{dist_band(m)}", f"クラス:{cls}", f"コース:{course}"] + [c for c in cards if c.startswith("重賞:") and c[3:] and c[3:] in (R.get("title") or "")]
    pops = sorted(R["horses"], key=lambda h: h.get("odds") or 999)
    out = {}
    for h in R["horses"]:
        r = {"date": date, "競馬場": R["venue"], "騎手": h.get("jockey") or "", "人気": pops.index(h) + 1, "馬体重": h.get("weight")}
        got = marks_for(feats(r, by.get(h["name"]), surf, m, cls, course), conds, cards)
        out[h["uma"]] = (sum(1 if g == "★" else -1 for g, _ in got), [t for _, t in got])
    return out


def apply_future(D, date, only):
    """これから走る日: web_probs の出走表に、馬ごとの直近の状態（state）から特徴を付ける。"""
    P = json.loads((BASE / "daily_pdca" / "web_live" / f"{date}_web_probs.json").read_text(encoding="utf-8"))["races"]
    for key, R in sorted(P.items(), key=lambda kv: str(kv[1].get("start") or "").zfill(5)):
        if only and key not in only:
            continue
        fl = flags_for_race(date, R, D["cards"])
        pops = {h["uma"]: i + 1 for i, h in enumerate(sorted(R["horses"], key=lambda h: h.get("odds") or 999))}
        print()
        print(f"■ {key} {R.get('title', '')} {R.get('dist', '')}")
        for h in sorted(R["horses"], key=lambda h: h["uma"]):
            s_, tx = fl[h["uma"]]
            if tx:
                print(f"  {h['uma']}{h['name']}（{pops[h['uma']]}人気）{('＋' if s_ > 0 else '') + str(s_)} " + " ".join(tx))


def apply_done(D, date, only):
    """終わった日: その日より前の成績だけで特徴を付け直し、着順と並べる（答え合わせ）。直近3年ぶんの成績から状態を作る。"""
    cards = D["cards"]
    S = {}
    tot = collections.Counter()
    for f in iter_files():
        y = re.search(r"(\d{4})", f.stem).group(1)
        if int(y) < int(date[:4]) - 3 or y > date[:4]:
            continue
        races = race_groups(f)
        for k in sorted(races):
            if k[0] > date:
                break
            hs = races[k]
            h0 = hs[0]
            n = len(hs)
            surf = str(h0.get("距離") or "")[:1]
            m = meters(h0.get("距離"))
            cls = klass(h0)
            course = f"{k[1]}{surf}{m}m"
            if k[0] == date and (not only or f"{k[1]}{k[2]}" in only):
                conds = conds_of(k, h0, surf, m, cls, course)
                print(f"\n■ {k[1]}{k[2]} {h0.get('レース名', '')} {h0.get('距離', '')}（{cls}）")
                for h in sorted(hs, key=lambda h: h.get("着順int") or 99):
                    if h.get("着順int"):
                        line(h.get("馬番"), h.get("馬名"), f"{h.get('人気')}人気", feats(h, S.get(h.get("horse_id") or h.get("馬名")), surf, m, cls, course), conds, cards, tot, h["着順int"])
            for h in hs:
                if h.get("着順int"):
                    update(S, h, n, surf, m, cls, course)
    print("\n■ その日の答え合わせ（★の数−▼の数で分けた）")
    for k in ("買い側", "どちらでもない", "消し側"):
        n = tot[(k, "頭")]
        if n:
            print(f"  {k}: {n}頭 勝{tot[(k, '勝')]}（{tot[(k, '勝')] / n * 100:.1f}%） 3着内{tot[(k, '3着内')]}（{tot[(k, '3着内')] / n * 100:.1f}%）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--course")
    ap.add_argument("--race")
    ap.add_argument("--cls")
    ap.add_argument("--date")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--holdout", nargs="?", const="20250101", help="この日より前だけで印を付け、以後に当てはめて確かめる")
    a = ap.parse_args()
    if a.holdout:
        holdout(a.holdout)
        return
    if not any((a.course, a.race, a.cls, a.date)):
        build()
        return
    D = load()
    if a.date:
        done = (SRC.parent / "history_web" / f"results_web_{a.date}.json").exists() or a.date <= "20261101"
        (apply_done if done else apply_future)(D, a.date, a.only)
        return
    key = f"コース:{a.course}" if a.course else f"クラス:{a.cls}" if a.cls else next((c for c in D["cards"] if c.startswith("重賞:") and a.race in c), None)
    if key not in D["cards"]:
        print("カードがありません:", key)
        return
    print(md_card(key, D["cards"][key]))


if __name__ == "__main__":
    main()

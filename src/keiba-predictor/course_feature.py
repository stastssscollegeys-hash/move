# -*- coding: utf-8 -*-
"""
course_feature.py — 週ごとの「コース特集」の材料を10年分から作る（2026-11-30 新規・1本目は中京ダート）
========================================================================================
course_profile.py（1コース1枚の型カード）より踏み込んで、「この競馬場のこの馬場は、ほかと何が違うか」を数字で出す。
  ①同じ距離帯のほかの競馬場との比較  ②4コーナーの位置ごとの成績  ③枠・馬番  ④馬場状態  ⑤クラス  ⑥月
  ⑦前走のコース  ⑧この競馬場の同じ馬場の経験  ⑨馬体重  ⑩性・年齢  ⑪距離の延長・短縮  ⑫種牡馬・母父・騎手・厩舎
⚠ 4コーナーの位置・上がりは結果から付けた値（レース前には確定しない）。前走はJRAのレースだけ（地方・海外は入らない）。
   単勝回収率は件数が少ないと偶然が大きい（n を必ず併記）。発信するときは件数の多い行だけ使う。
出力: 競馬予想レポート/コース特集/{競馬場}{芝ダ}.md と .json
使い方: python course_feature.py --venue 中京 --surf ダ [--horses 馬名1,馬名2,…]（その馬たちの、この条件での全成績も出す）
"""
from __future__ import annotations
import argparse, collections, json, re, statistics, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BASE = Path.home() / "Desktop" / "競馬予想レポート"
SRC = BASE / "daily_pdca" / "db" / "history_target"
OUT = BASE / "コース特集"


def meters(d):
    n = "".join(c for c in str(d or "") if c.isdigit())
    return int(n) if n else 0


def tsec(t):
    m = re.match(r"(?:(\d+):)?(\d+(?:\.\d+)?)", str(t or ""))
    return ((int(m.group(1)) * 60 if m.group(1) else 0) + float(m.group(2))) if m else None


def cls_of(c):
    c = str(c or "")
    for k in ("新馬", "未勝利", "1勝クラス", "2勝クラス", "3勝クラス"):
        if k in c:
            return k
    return "オープン・重賞"


def load():
    rows = []
    for f in sorted(SRC.glob("results_*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    for f in sorted((SRC.parent / "history_web").glob("results_web_*.json")):
        rows += json.loads(f.read_text(encoding="utf-8"))
    rows = [r for r in rows if r.get("着順int") and r.get("人気") and not str(r.get("距離") or "").startswith("障")]
    for r in rows:
        r["m"] = meters(r["距離"]); r["surf"] = str(r["距離"])[:1]
        try:
            ps = [int(x) for x in str(r.get("コーナー通過") or "").split("-") if x.strip()]
        except ValueError:
            ps = []
        r["c4"] = ps[-1] if ps else None
        r["c1"] = ps[0] if ps else None
        m = re.match(r"(\d+)", str(r.get("馬体重") or ""))
        r["bw"] = int(m.group(1)) if m else None
        r["odds"] = float(r.get("単勝オッズ") or 0)
    # 馬ごとに前走をつなぐ
    by = collections.defaultdict(list)
    for r in rows:
        by[r.get("horse_id") or r["馬名"]].append(r)
    for hs in by.values():
        hs.sort(key=lambda r: r["date"])
        for i, r in enumerate(hs):
            r["prev"] = hs[i - 1] if i else None
            r["past"] = hs[:i]
    # レースごとの頭数・上がり順位
    races = collections.defaultdict(list)
    for r in rows:
        races[(r["date"], r["競馬場"], int(float(r["R"])))].append(r)
    for hs in races.values():
        n = len(hs)
        ups = sorted(h["後3F"] for h in hs if h.get("後3F"))
        for h in hs:
            h["n"] = n
            h["uprank"] = (ups.index(h["後3F"]) + 1) if h.get("後3F") else None
    return rows, races


class Agg:
    def __init__(self): self.n = self.w = self.p = 0; self.ret = 0.0
    def add(self, r):
        self.n += 1
        if r["着順int"] == 1: self.w += 1; self.ret += r["odds"] * 100
        if r["着順int"] <= 3: self.p += 1
    def row(self):
        if not self.n: return "0走"
        return f"{self.n}走 勝率{self.w/self.n*100:.1f}% 3着内{self.p/self.n*100:.1f}% 単回{self.ret/self.n:.0f}%"
    def d(self): return dict(n=self.n, win=round(self.w/self.n*100, 1) if self.n else None, top3=round(self.p/self.n*100, 1) if self.n else None, roi=round(self.ret/self.n) if self.n else None)


def table(rows, keyf, order=None, minn=0, sort=None, top=None):
    a = collections.defaultdict(Agg)
    for r in rows:
        k = keyf(r)
        if k is not None: a[k].add(r)
    ks = [k for k in (order or a) if k in a and a[k].n >= minn]
    if sort == "top3": ks.sort(key=lambda k: -a[k].p / a[k].n)
    if sort == "win": ks.sort(key=lambda k: -a[k].w / a[k].n)
    if sort == "n": ks.sort(key=lambda k: -a[k].n)
    if top: ks = ks[:top]
    return [(k, a[k]) for k in ks]


def c4band(r):
    c = r["c4"]
    if c is None: return None
    return "1番手" if c == 1 else "2〜4番手" if c <= 4 else "5〜9番手" if c <= 9 else "10番手より後ろ"
C4 = ["1番手", "2〜4番手", "5〜9番手", "10番手より後ろ"]


def bwband(r):
    b = r["bw"]
    if not b: return None
    return "〜459kg" if b < 460 else "460〜479kg" if b < 480 else "480〜499kg" if b < 500 else "500〜519kg" if b < 520 else "520kg〜"
BW = ["〜459kg", "460〜479kg", "480〜499kg", "500〜519kg", "520kg〜"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--venue", required=True); ap.add_argument("--surf", default="ダ"); ap.add_argument("--horses", default="")
    a = ap.parse_args()
    rows, races = load()
    V, S = a.venue, a.surf
    tgt = [r for r in rows if r["競馬場"] == V and r["surf"] == S]
    dists = [m for m, c in collections.Counter(r["m"] for r in tgt).most_common() if c >= 500]
    dists.sort()
    L = [f"# コース特集の材料: {V}{'ダート' if S=='ダ' else '芝'}", f"{min(r['date'] for r in tgt)}〜{max(r['date'] for r in tgt)}・{len(set((r['date'], r['R']) for r in tgt))}レース・{len(tgt)}走", "",
         "⚠ 4コーナーの位置・上がりは結果の値。前走はJRAのレースだけ。単回は件数が少ないと偶然が大きい。", ""]
    J = {}

    def sec(title, tb, key):
        L.append(f"## {title}"); J[key] = {}
        for k, ag in tb:
            L.append(f"- {k}: {ag.row()}"); J[key][str(k)] = ag.d()
        L.append("")

    # ① ほかの競馬場との比較（距離ごと・同じ馬場）
    L.append("## ①ほかの競馬場との比較（同じ馬場・近い距離）")
    J["compare"] = {}
    for m in dists:
        L.append(f"### {m}m 前後（±100m）")
        venues = collections.Counter(r["競馬場"] for r in rows if r["surf"] == S and abs(r["m"] - m) <= 100)
        for v, c in venues.most_common():
            if c < 1500: continue
            for mm in sorted(set(r["m"] for r in rows if r["競馬場"] == v and r["surf"] == S and abs(r["m"] - m) <= 100)):
                rs = [r for r in rows if r["競馬場"] == v and r["surf"] == S and r["m"] == mm]
                if len(rs) < 1500: continue
                win = [r for r in rs if r["着順int"] == 1]
                nr = len(win)
                w_c4 = sum(1 for r in win if r["c4"] and r["c4"] <= 4) / nr * 100
                w_c1 = sum(1 for r in win if r["c4"] == 1) / nr * 100
                w_back = sum(1 for r in win if r["c4"] and r["c4"] >= 10) / nr * 100
                up1 = [r for r in rs if r["uprank"] == 1]
                upw = sum(1 for r in up1 if r["着順int"] == 1) / max(1, len(up1)) * 100
                fav = [r for r in rs if int(r["人気"]) == 1]
                favw = sum(1 for r in fav if r["着順int"] == 1) / len(fav) * 100
                fav3 = sum(1 for r in fav if r["着順int"] <= 3) / len(fav) * 100
                pop6 = sum(1 for r in win if int(r["人気"]) >= 6) / nr * 100
                up = statistics.mean(r["後3F"] for r in win if r.get("後3F"))
                good = [tsec(r["タイム"]) for r in win if r.get("馬場状態") == "良" and tsec(r["タイム"])]
                L.append(f"- {v}{S}{mm}m（{nr}R）: 勝ち馬の4角4番手以内 {w_c4:.1f}%・4角先頭 {w_c1:.1f}%・4角10番手より後ろ {w_back:.1f}%／上がり最速の勝率 {upw:.1f}%／1番人気 勝率{favw:.1f}%・3着内{fav3:.1f}%／6番人気以下の勝ち {pop6:.1f}%／勝ち馬の上がり平均 {up:.2f}／良の勝ちタイム中央値 {statistics.median(good) if good else 0:.1f}秒")
                J["compare"][f"{v}{S}{mm}"] = dict(races=nr, win_c4le4=round(w_c4, 1), win_c4lead=round(w_c1, 1), win_c4ge10=round(w_back, 1), upfast_win=round(upw, 1), fav_win=round(favw, 1), fav_top3=round(fav3, 1), pop6_win=round(pop6, 1), win_up=round(up, 2))
        L.append("")

    for m in dists:
        rs = [r for r in tgt if r["m"] == m]
        L.append(f"# {V}{S}{m}m"); L.append("")
        sec(f"②4コーナーの位置（{m}m）", table(rs, c4band, C4), f"c4_{m}")
        sec(f"②b 上がり3Fの順位（{m}m）", table(rs, lambda r: None if not r["uprank"] else "1位" if r["uprank"] == 1 else "2〜3位" if r["uprank"] <= 3 else "4〜5位" if r["uprank"] <= 5 else "6位以下", ["1位", "2〜3位", "4〜5位", "6位以下"]), f"up_{m}")
        sec(f"③枠（{m}m）", table(rs, lambda r: f"{r['枠']}枠", [f"{i}枠" for i in range(1, 9)]), f"waku_{m}")
        sec(f"③b 馬番（{m}m・フルゲートに近い14頭以上）", table([r for r in rs if r["n"] >= 14], lambda r: f"{int(r['馬番']):02d}番", sort=None, order=[f"{i:02d}番" for i in range(1, 17)]), f"uma_{m}")
        sec(f"④馬場状態×4コーナー4番手以内か（{m}m）", table(rs, lambda r: None if r["c4"] is None else f"{r.get('馬場状態')}・{'4番手以内' if r['c4'] <= 4 else '5番手より後ろ'}", [f"{b}・{p}" for b in ("良", "稍重", "重", "不良") for p in ("4番手以内", "5番手より後ろ")]), f"baba_{m}")
        sec(f"④b 馬場状態×枠（内1〜3／外6〜8）（{m}m）", table(rs, lambda r: f"{r.get('馬場状態')}・{'内1〜3枠' if r['枠'] <= 3 else '外6〜8枠' if r['枠'] >= 6 else '中4〜5枠'}", [f"{b}・{p}" for b in ("良", "稍重", "重", "不良") for p in ("内1〜3枠", "中4〜5枠", "外6〜8枠")]), f"babawaku_{m}")
        sec(f"⑤クラス×4コーナー4番手以内か（{m}m）", table(rs, lambda r: None if r["c4"] is None else f"{cls_of(r.get('条件'))}・{'4番手以内' if r['c4'] <= 4 else '5番手より後ろ'}", [f"{c}・{p}" for c in ("新馬", "未勝利", "1勝クラス", "2勝クラス", "3勝クラス", "オープン・重賞") for p in ("4番手以内", "5番手より後ろ")]), f"cls_{m}")
        sec(f"⑤b クラス×人気（{m}m）", table(rs, lambda r: f"{cls_of(r.get('条件'))}・{'1番人気' if int(r['人気']) == 1 else '2〜3番人気' if int(r['人気']) <= 3 else '4〜5番人気' if int(r['人気']) <= 5 else '6番人気以下'}", [f"{c}・{p}" for c in ("未勝利", "1勝クラス", "2勝クラス", "3勝クラス", "オープン・重賞") for p in ("1番人気", "2〜3番人気", "4〜5番人気", "6番人気以下")]), f"clspop_{m}")
        sec(f"⑥月（{m}m・4コーナー4番手以内の馬）", table([r for r in rs if r["c4"] and r["c4"] <= 4], lambda r: f"{int(r['date'][4:6])}月", [f"{i}月" for i in range(1, 13)]), f"month_{m}")
        # 月ごとの良の勝ちタイム
        L.append(f"## ⑥b 月ごとの良馬場の勝ちタイム・勝ち馬の上がり（{m}m・1勝クラス）")
        for mo in range(1, 13):
            ws = [r for r in rs if r["着順int"] == 1 and int(r["date"][4:6]) == mo and r.get("馬場状態") == "良" and cls_of(r.get("条件")) == "1勝クラス" and tsec(r["タイム"])]
            if len(ws) >= 8:
                L.append(f"- {mo}月: {len(ws)}R 勝ちタイム中央値 {statistics.median(tsec(r['タイム']) for r in ws):.1f}秒・上がり平均 {statistics.mean(r['後3F'] for r in ws if r.get('後3F')):.2f}")
        L.append("")
        sec(f"⑦前走のコース（{m}m・件数順・200走以上）", table([r for r in rs if r["prev"]], lambda r: f"{r['prev']['競馬場']}{r['prev']['距離']}", minn=200, sort="top3"), f"prev_{m}")
        sec(f"⑦b 前走の着順×前走の4コーナー（{m}m）", table([r for r in rs if r["prev"] and r["prev"]["c4"]], lambda r: f"前走{'1〜3着' if r['prev']['着順int'] <= 3 else '4〜9着' if r['prev']['着順int'] <= 9 else '10着以下'}・前走4角{'4番手以内' if r['prev']['c4'] <= 4 else '5番手より後ろ'}", [f"前走{x}・前走4角{y}" for x in ("1〜3着", "4〜9着", "10着以下") for y in ("4番手以内", "5番手より後ろ")]), f"prevc4_{m}")

        def exp(r):
            ps = [p for p in r["past"] if p["競馬場"] == V and p["surf"] == S]
            if not r["past"]: return None
            if not ps: return f"{V}{S}は初めて"
            return f"{V}{S}で3着内あり" if any(p["着順int"] <= 3 for p in ps) else f"{V}{S}は走ったが3着内なし"
        sec(f"⑧{V}{S}の経験（{m}m・2走目以降の馬）", table(rs, exp, [f"{V}{S}は初めて", f"{V}{S}で3着内あり", f"{V}{S}は走ったが3着内なし"]), f"exp_{m}")
        sec(f"⑧b 同・オープンと重賞・3勝クラスだけ（{m}m）", table([r for r in rs if cls_of(r.get("条件")) in ("3勝クラス", "オープン・重賞")], exp, [f"{V}{S}は初めて", f"{V}{S}で3着内あり", f"{V}{S}は走ったが3着内なし"]), f"exphi_{m}")
        sec(f"⑨馬体重（{m}m）", table(rs, bwband, BW), f"bw_{m}")
        sec(f"⑩性別（{m}m）", table(rs, lambda r: {"牡": "牡馬", "牝": "牝馬", "セ": "せん馬"}.get(str(r.get("性齢"))[:1]), ["牡馬", "牝馬", "せん馬"]), f"sex_{m}")
        sec(f"⑩b 年齢（{m}m・古馬混合の1勝クラス以上）", table([r for r in rs if cls_of(r.get("条件")) not in ("新馬", "未勝利")], lambda r: (lambda a: None if not a else f"{a}歳" if a <= 6 else "7歳以上")(int(re.sub(r"\D", "", str(r.get("性齢"))) or 0)), ["3歳", "4歳", "5歳", "6歳", "7歳以上"]), f"age_{m}")
        sec(f"⑪距離の変化（{m}m・前走も同じ馬場）", table([r for r in rs if r["prev"] and r["prev"]["surf"] == S], lambda r: (lambda d: "同じ距離" if d == 0 else "延長（+100〜200m）" if 0 < d <= 200 else "延長（+300m以上）" if d > 200 else "短縮（−100〜200m）" if d >= -200 else "短縮（−300m以上）")(m - r["prev"]["m"]), ["短縮（−300m以上）", "短縮（−100〜200m）", "同じ距離", "延長（+100〜200m）", "延長（+300m以上）"]), f"dchg_{m}")
        sec(f"⑪b 前走が芝（{m}m）", table([r for r in rs if r["prev"]], lambda r: "前走も同じ馬場" if r["prev"]["surf"] == S else "前走は別の馬場（芝ダ替わり）", ["前走も同じ馬場", "前走は別の馬場（芝ダ替わり）"]), f"surfchg_{m}")
        sec(f"⑫種牡馬（{m}m・60走以上・3着内率順）", table(rs, lambda r: r.get("父") or None, minn=60, sort="top3", top=15), f"sire_{m}")
        rec = [r for r in rs if r["date"] >= "20230101"]
        sec(f"⑫a 種牡馬（{m}m・2023年〜・30走以上・3着内率順）", table(rec, lambda r: r.get("父") or None, minn=30, sort="top3", top=12), f"sire_rec_{m}")
        sec(f"⑫b 母の父（{m}m・80走以上・3着内率順）", table(rs, lambda r: r.get("母父") or None, minn=80, sort="top3", top=10), f"bms_{m}")
        sec(f"⑫c 騎手（{m}m・2023年〜・30騎乗以上・3着内率順）", table(rec, lambda r: r.get("騎手") or None, minn=30, sort="top3", top=12), f"jockey_{m}")
        sec(f"⑫d 厩舎（{m}m・2023年〜・25走以上・3着内率順）", table(rec, lambda r: r.get("厩舎") or None, minn=25, sort="top3", top=10), f"trainer_{m}")

    # 全距離まとめ
    L.append(f"# {V}{S} 全距離"); L.append("")
    sec("種牡馬（全距離・150走以上・3着内率順）", table(tgt, lambda r: r.get("父") or None, minn=150, sort="top3", top=15), "sire_all")
    sec("騎手（全距離・2023年〜・80騎乗以上・3着内率順）", table([r for r in tgt if r["date"] >= "20230101"], lambda r: r.get("騎手") or None, minn=80, sort="top3", top=15), "jockey_all")
    sec("騎手×1番人気（全距離・2021年〜・20騎乗以上）", table([r for r in tgt if r["date"] >= "20210101" and int(r["人気"]) == 1], lambda r: r.get("騎手") or None, minn=20, sort="top3", top=12), "jockey_fav")

    # 重賞・オープンの一覧
    L.append("## オープン・重賞の勝ち馬（直近）")
    hi = sorted([r for r in tgt if r["着順int"] == 1 and cls_of(r.get("条件")) == "オープン・重賞"], key=lambda r: r["date"], reverse=True)[:40]
    for r in hi:
        L.append(f"- {r['date']} {r['レース名']}（{r['距離']}・{r.get('馬場状態')}・{r['n']}頭）{r['馬名']} {r['人気']}番人気 {r['枠']}枠 通過{r.get('コーナー通過')} 上がり{r.get('後3F')}（{r['uprank']}位） {r.get('父')}")
    L.append("")

    if a.horses:
        L.append(f"## 指定した馬の、{V}{S}での全成績"); J["horses"] = {}
        for nm in [x.strip() for x in a.horses.split(",") if x.strip()]:
            hs = sorted([r for r in tgt if r["馬名"] == nm], key=lambda r: r["date"])
            allr = sorted([r for r in rows if r["馬名"] == nm], key=lambda r: r["date"])
            sire = allr[-1].get("父") if allr else ""
            c4s = [r["c4"] for r in allr[-5:] if r["c4"]]
            L.append(f"- **{nm}**（父{sire}・JRA {len(allr)}走・近5走の4角 {c4s}）: {V}{S} {len(hs)}走 " + ("／".join(f"{r['date']} {r['レース名'] or cls_of(r.get('条件'))} {r['距離']} {r['着順int']}着（{r['人気']}人気・通過{r.get('コーナー通過')}）" for r in hs) or "出走なし"))
            J["horses"][nm] = dict(sire=sire, jra_runs=len(allr), last5_c4=c4s, runs=[dict(date=r["date"], race=r["レース名"], dist=r["距離"], fin=r["着順int"], pop=int(r["人気"]), corner=r.get("コーナー通過")) for r in hs])
        L.append("")

    OUT.mkdir(exist_ok=True)
    (OUT / f"{V}{S}.md").write_text("\n".join(L), encoding="utf-8")
    (OUT / f"{V}{S}.json").write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()

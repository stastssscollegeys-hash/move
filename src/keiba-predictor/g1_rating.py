# -*- coding: utf-8 -*-
"""g1_rating.py — JRAが発表するG1出走馬のレーティング（プレレーティング）を集めて、物差しとして使えるかを確かめる。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示・ジャパンカップで外国馬が1・2着）: 「直接対決がなくても、純粋な能力を横に比べられる材料がほしい」。
レーティング＝各国のハンデキャッパーが、走ったレースの内容から付ける能力の数字（ポンド）。日本馬も外国馬も同じ物差しに乗る。
  出どころ: https://www.jra.go.jp/datafile/ranking/g1/{年}/{レース}.html（G1の週の月曜ごろに出る。その年の最高値と、その数字を出したレース）
  2026年ジャパンカップ: オンブズマン131・カランダガン124・ダノンデサイル124 → 結果は ⑧オンブズマン・⑨カランダガン・⑯ダノンデサイルの順（レーティング上位3頭がそのまま1〜3着）
⚠ その年のレーティングだけが載る（年の前半のG1や、その年まだ重賞を走っていない馬は「−」）。牝馬は数字に4ポンド足して比べるのが国際的な目安（ここでは足した順位も出す）。
  python g1_rating.py --fetch [--from 2017]      # 集める → db/g1_ratings.json（1ページずつ少し間をあける）
  python g1_rating.py --test                     # レーティングの順位ごとの成績（蓄積DBの結果と照合）→ db/g1_rating_test.json
  python g1_rating.py --show 2026 ジャパンカップ
"""
from __future__ import annotations
import argparse, collections, json, re, sys, time, unicodedata

sys.stdout.reconfigure(encoding="utf-8")
import requests
from bs4 import BeautifulSoup

import winner_profile as WP

OUT = WP.DB / "g1_ratings.json"
TEST = WP.DB / "g1_rating_test.json"
BASE = "https://www.jra.go.jp/datafile/ranking/g1/"
UA = {"User-Agent": "Mozilla/5.0"}
NAME = dict(jc="ジャパンカップ", akiten="天皇賞(秋)", haruten="天皇賞(春)", derby="東京優駿", oaks="優駿牝馬", satsuki="皐月賞", ouka="桜花賞", kikka="菊花賞", shuka="秋華賞",
            eliza="エリザベス女王杯", mile="マイルチャンピオンシップ", nmc="NHKマイルカップ", osaka="大阪杯", takara="宝塚記念", victoria="ヴィクトリアマイル", yasuda="安田記念",
            sprint="スプリンターズステークス", takamatsu="高松宮記念", feb="フェブラリーステークス", arima="有馬記念", champions="チャンピオンズカップ", hanshinjf="阪神ジュベナイルフィリーズ",
            asahi="朝日杯フューチュリティステークス", hopeful="ホープフルステークス")


def nk(s):
    return unicodedata.normalize("NFKC", str(s or "")).replace(" ", "").replace("　", "")


def get(url):
    r = requests.get(url, headers=UA, timeout=30)
    if r.status_code != 200:
        return None
    r.encoding = r.apparent_encoding
    return BeautifulSoup(r.text, "html.parser")


def fetch(first):
    D = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    this = time.localtime().tm_year
    for y in range(first, this + 1):
        idx = get(f"{BASE}{y}.html")
        if idx is None:
            print(y, "一覧なし")
            continue
        codes = sorted({m.group(1) for a in idx.find_all("a", href=True) for m in [re.search(rf"/g1/{y}/(\w+)\.html", a["href"])] if m})
        for c in codes:
            key = f"{y}|{c}"
            if key in D and y < this:
                continue
            time.sleep(0.4)
            s = get(f"{BASE}{y}/{c}.html")
            if s is None:
                continue
            title = nk((s.find("h1") or s.find("title")).get_text(" ", strip=True))
            hs = {}
            for tb in s.find_all("table"):
                for tr in tb.find_all("tr"):
                    cc = [re.sub(r"\s+", " ", td.get_text(" ", strip=True)) for td in tr.find_all(["th", "td"])]
                    if len(cc) < 5 or cc[0] == "馬名":
                        continue
                    nm = nk(re.split(r"[A-Za-z（(]", cc[0])[0])
                    m = re.match(r"(\d{2,3})\s*([A-Z,]*)", cc[4])
                    hs[nm] = dict(sex=cc[1], r=int(m.group(1)) if m else None, cat=m.group(2) if m else "", race=cc[5] if len(cc) > 5 else "", foreign="産）" in cc[0] and bool(re.search(r"[A-Za-z]{3}", cc[0])))
            D[key] = dict(year=y, code=c, name=NAME.get(c, c), title=title, horses=hs)
            print(y, c, NAME.get(c, c), len(hs), "頭", flush=True)
        OUT.write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8")
    print("保存:", OUT, len(D), "レース")


def lookup(year, title):
    """その年・そのレース名のレーティング {馬名: "131 I"}（無ければ空）。yoko_hikaku.py が使う。"""
    if not OUT.exists():
        return {}
    t = nk(title)
    for v in json.loads(OUT.read_text(encoding="utf-8")).values():
        if v["year"] == int(year) and nk(v["name"]).replace("ステークス", "") [:6] in t.replace("ステークス", ""):
            return {k: (f"{h['r']} {h['cat']}".strip() if h["r"] else "−") for k, h in v["horses"].items()}
    return {}


def test():
    D = json.loads(OUT.read_text(encoding="utf-8"))
    want = collections.defaultdict(list)
    for v in D.values():
        want[str(v["year"])].append(v)
    T = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0])
    matched = 0
    for f in WP.iter_files():
        y = re.search(r"(\d{4})", f.stem).group(1)
        if y not in want:
            continue
        for k, hs in WP.race_groups(f).items():
            h0 = hs[0]
            if str(h0.get("条件") or "")[:2] != "G1":
                continue
            rn = nk(h0.get("レース名")).replace("ステークス", "")
            v = next((x for x in want[y] if nk(x["name"]).replace("ステークス", "")[:6] in rn), None)
            ok = [h for h in hs if h.get("着順int") and h.get("単勝オッズ")]
            if not v or len(ok) < 5:
                continue
            matched += 1
            tot = sum(1 / float(h["単勝オッズ"]) for h in ok)
            rt = {}
            for h in ok:
                x = v["horses"].get(nk(h.get("馬名")))
                if x and x["r"]:
                    rt[h["馬番"]] = x["r"] + (4 if str(h.get("性齢") or "")[:1] == "牝" else 0)       # 牝馬は4ポンド足して比べる
            srt = sorted(rt.values(), reverse=True)
            gap = (srt[0] - srt[1]) if len(srt) >= 2 else 0
            for h in ok:
                r = rt.get(h["馬番"])
                if r is None:
                    lab = "レーティングなし"
                else:
                    p = 1 + sum(1 for x in srt if x > r)
                    lab = "1位" if p == 1 else "2位" if p == 2 else "3位" if p == 3 else "4〜6位" if p <= 6 else "7位以下"
                segs = ["全体", "前半（〜2021）" if k[0] < "20220101" else "後半（2022〜）"]
                if lab == "1位":
                    segs.append("1位が2位に3ポンド以上の差" if gap >= 3 and srt.count(srt[0]) == 1 else "1位の差が2ポンド以下・同点")
                    segs.append("1位×" + ("1番人気" if int(h.get("人気") or 0) == 1 else "2〜3番人気" if int(h.get("人気") or 9) <= 3 else "4番人気以下"))
                o = float(h["単勝オッズ"])
                for s in segs:
                    e = T[(s, lab)]
                    e[0] += 1; e[1] += h["着順int"] == 1; e[2] += h["着順int"] <= 3; e[3] += o * 100 if h["着順int"] == 1 else 0; e[4] += (1 / o) / tot
    print(f"照合できたG1 {matched}レース")
    out = {}
    for s in ("全体", "前半（〜2021）", "後半（2022〜）", "1位が2位に3ポンド以上の差", "1位の差が2ポンド以下・同点", "1位×1番人気", "1位×2〜3番人気", "1位×4番人気以下"):
        print(f"■ {s}")
        for lab in ("1位", "2位", "3位", "4〜6位", "7位以下", "レーティングなし"):
            e = T.get((s, lab))
            if e and e[0]:
                print(f"   レーティング {lab:<8} {e[0]:5,}頭 勝率{e[1]/e[0]*100:5.1f}% 3着内{e[2]/e[0]*100:5.1f}% 単勝回収{e[3]/e[0]:6.1f}% 勝ちA/E {e[1]/e[4]:.2f}")
                out[f"{s}|{lab}"] = [e[0], e[1], e[2], round(e[3]), round(e[4], 1)]
    TEST.write_text(json.dumps(dict(races=matched, result=out), ensure_ascii=False, indent=1), encoding="utf-8")
    print("保存:", TEST)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--from", dest="first", type=int, default=2017)
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--show", nargs=2)
    a = ap.parse_args()
    if a.fetch:
        fetch(a.first)
    if a.test:
        test()
    if a.show:
        for k, v in sorted(lookup(a.show[0], a.show[1]).items(), key=lambda x: -(int(x[1].split()[0]) if x[1][0].isdigit() else 0)):
            print(f"  {v:<8} {k}")


if __name__ == "__main__":
    main()

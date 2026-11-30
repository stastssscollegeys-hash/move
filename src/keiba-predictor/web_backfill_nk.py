# -*- coding: utf-8 -*-
"""web_backfill_nk.py — 蓄積DBに抜けている過去の開催日を、netkeiba のデータベースの結果ページから埋める（2026-11-29 新設）

きっかけ: history_target（JRA-VAN由来）は 2026-10-18 まで、history_web は 11/7 から。10/24・10/25・10/31・11/1 が抜けていた。
  Yahoo の古い日の結果ページは 500 を返して読めなかった（web_backfill_db.py）ので、別の入手先を用意した。
出力は web_to_db.py と同じ形（history_web/results_web_{日付}.json・同じ日付は置き換え）。馬のIDはページのリンクから取る（JRA-VAN の血統登録番号と同じ10桁）。
  python web_backfill_nk.py --date 20261101 --prefix 26050411 [26xxxxxx …]     # 接頭辞＝年2桁＋競馬場2桁＋回2桁＋日2桁（Yahoo・netkeiba 共通）
  python web_backfill_nk.py --find 20261101                                   # その日に開催していた競馬場の接頭辞を探す
1ページずつ間をあけて読む。障害レースは入れない。
"""
from __future__ import annotations
import argparse, json, re, sys, time, unicodedata

sys.stdout.reconfigure(encoding="utf-8")
import requests
from bs4 import BeautifulSoup

import ev_engine as E
import web_live as W
from course_profile import style_db

UA = {"User-Agent": "Mozilla/5.0"}


def page(rid):
    r = requests.get(f"https://db.netkeiba.com/race/20{rid}/", headers=UA, timeout=30)
    if r.status_code != 200:
        return None
    s = BeautifulSoup(r.content.decode("euc-jp", errors="replace") if b"charset=euc" in r.content[:2000].lower() else r.content.decode("utf-8", errors="replace"), "html.parser")
    return s if s.find("table", class_="race_table_01") else None


def parse(rid, date):
    s = page(rid)
    if s is None:
        return None
    intro = s.find("div", class_="data_intro")
    txt = unicodedata.normalize("NFKC", re.sub(r"\s+", " ", intro.get_text(" ", strip=True)))
    dm = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", txt)
    if not dm or f"{int(dm.group(1)):04d}{int(dm.group(2)):02d}{int(dm.group(3)):02d}" != date:
        return dict(date_mismatch=dm.group(0) if dm else "?")
    h1 = unicodedata.normalize("NFKC", intro.find("h1").get_text(" ", strip=True))
    gm = re.search(r"\((G[I]{1,3}|GIII|GII|GI|L)\)", h1)
    name = re.sub(r"^第\d+回", "", re.sub(r"\((G[I]{1,3}|L|J\.G[I]{1,3})\)", "", h1)).strip()
    cm = re.search(r"(芝|ダ|障)[^\d/]*?(\d{3,4})m", txt)          # 「芝右 外3000m」「ダ右1800m」「芝直線1000m」
    if not cm or cm.group(1) == "障":
        return None
    bm = re.search(r"(?:芝|ダート)\s*:\s*(\S+)", txt)
    wm = re.search(r"天候\s*:\s*(\S+)", txt)
    km = re.search(r"\d+回\S+?\d+日目\s+(\S+)", txt)
    laps = []
    for tb in s.find_all("table", class_="result_table_02"):
        t = tb.get_text(" ", strip=True)
        m = re.search(r"ラップ\s+([\d\.\s\-]+)", unicodedata.normalize("NFKC", t))
        if m:
            laps = [float(x) for x in re.findall(r"\d+\.\d", m.group(1))]
            break
    rows = []
    for tr in s.find("table", class_="race_table_01").find_all("tr")[1:]:
        c = [unicodedata.normalize("NFKC", re.sub(r"\s+", " ", td.get_text(" ", strip=True))) for td in tr.find_all("td")]
        if len(c) < 20 or not c[0].isdigit():
            continue                                   # 取消・除外・中止は着順が数字でない
        hm = re.search(r"/horse/(\w+)/", " ".join(a["href"] for a in tr.find_all("a", href=True)))
        rows.append(dict(rank=int(c[0]), waku=int(c[1]), uma=int(c[2]), name=c[3], sexage=c[4], kin=float(c[5]) if re.fullmatch(r"[\d.]+", c[5]) else 0.0, jockey=c[6],
                         time=c[7], margin=c[8], corner=c[14], l3=float(c[15]) if re.fullmatch(r"[\d.]+", c[15]) else None,
                         odds=float(c[16]) if re.fullmatch(r"[\d.]+", c[16]) else 0.0, pop=int(c[17]) if c[17].isdigit() else 0, weight=c[18],
                         trainer=re.sub(r"^\[.\]\s*", "", c[22]) if len(c) > 22 else "", hid=hm.group(1) if hm else ""))
    return dict(title=name + (" " + gm.group(1) if gm else ""), cls=km.group(1) if km else "", surf=cm.group(1), dist=cm.group(2), baba=bm.group(1) if bm else "",
                wea=wm.group(1) if wm else "", laps=laps, rows=rows)


def find(date):
    out = []
    for v in W.VENUE:
        for kai in range(1, 7):
            for day in range(1, 13):
                rid = f"{date[2:4]}{v}{kai:02d}{day:02d}01"
                time.sleep(0.25)
                r = requests.get(f"https://db.netkeiba.com/race/20{rid}/", headers=UA, timeout=30)
                t = r.content.decode("euc-jp", errors="replace") if b"charset=euc" in r.content[:2000].lower() else r.content.decode("utf-8", errors="replace")
                m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", t)
                if r.status_code != 200 or "race_table_01" not in t or not m:
                    break                              # その回はここまで
                d = f"{int(m.group(1)):04d}{int(m.group(2)):02d}{int(m.group(3)):02d}"
                if d == date:
                    out.append(rid[:8]); print("あり", rid[:8], W.VENUE[v], flush=True)
                if d >= date:
                    break
    print("接頭辞:", " ".join(out))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--prefix", nargs="*")
    ap.add_argument("--find")
    a = ap.parse_args()
    if a.find:
        find(a.find)
        return
    hid, jk = W.hist_maps()
    out, unm = [], set()
    for p in a.prefix:
        venue = W.VENUE[p[2:4]]
        for R in range(1, 13):
            time.sleep(0.4)
            r = parse(f"{p}{R:02d}", a.date)
            if not r or r.get("date_mismatch"):
                if r:
                    print("日付が違う", p, R, r["date_mismatch"])
                continue
            cond, rname = W.class_of(r["title"], r["cls"])
            dist = f"{r['surf']}{r['dist']}m"
            n = len(r["rows"])
            l3 = {h["uma"]: h["l3"] for h in r["rows"] if h["l3"]}
            l3rank = {u: i + 1 for i, u in enumerate(sorted(l3, key=l3.get))}
            lap = r["laps"]
            for h in r["rows"]:
                jkey, ok = W.jockey_key(h["jockey"], jk)
                if not ok:
                    unm.add(h["jockey"])
                out.append({"date": a.date, "競馬場": venue, "R": R, "race_id": f"{a.date}-{venue}-{R}", "レース名": rname, "距離": dist, "馬場状態": r["baba"], "天候": r["wea"],
                            "条件": cond, "コース情報": f"{dist} / 天候 : {r['wea']} / {r['surf']} : {r['baba']}", "枠": h["waku"], "馬番": h["uma"], "馬名": h["name"],
                            "horse_id": h["hid"] or hid.get(h["name"]) or "web:" + h["name"], "性齢": h["sexage"],
                            "前3F_レース": round(sum(lap[:3]), 1) if len(lap) >= 3 else None, "後3F_レース": round(sum(lap[-3:]), 1) if len(lap) >= 3 else None, "ラップ": lap,
                            "斤量_kg": h["kin"], "騎手": jkey, "タイム": h["time"], "着差": h["margin"], "コーナー通過": h["corner"], "後3F": h["l3"], "単勝オッズ": h["odds"],
                            "人気": h["pop"], "馬体重": h["weight"], "厩舎": W.trainer_key(h["trainer"]), "着順": str(h["rank"]), "着順int": h["rank"], "後3F順位": l3rank.get(h["uma"]),
                            "脚質": style_db(h["corner"], n), "頭数": n, "父": "", "母父": "", "_web": True, "_src": "nk"})
            top = [h["uma"] for h in sorted(r["rows"], key=lambda x: x["rank"])[:3]]
            print(f"{venue}{R} {r['title']} {dist} {r['baba']} {cond} {top} {n}頭", flush=True)
    if not out:
        print("1行も取れませんでした")
        return
    d = E.DB / "history_web"
    d.mkdir(exist_ok=True)
    (d / f"results_web_{a.date}.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(len(out), "行 →", d / f"results_web_{a.date}.json", "| 騎手の表記が合わない:", sorted(unm)[:12])


if __name__ == "__main__":
    main()

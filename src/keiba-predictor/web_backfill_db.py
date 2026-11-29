# -*- coding: utf-8 -*-
"""web_backfill_db.py — 蓄積DBに抜けている過去の開催日を、Webの結果ページから埋める（2026-11-29 新設）

きっかけ: history_target（JRA-VAN由来）は 2026-10-18 で終わり、history_web は 11/7 から。10/24・10/25・10/31・11/1 の4日が抜けていた
（天皇賞・秋や菊花賞が入っておらず、ジャパンカップの出走馬の「前走」「間隔」が宝塚記念のままになっていた）。
やること: その日のどれか1レースのID（seed）から同じ日の競馬場を探し、出走表ページ（レース名・距離・馬場・条件）と結果ページを読んで、
  web_to_db.py と同じ形で history_web/results_web_{日付}.json に書く。web_live フォルダの版ファイルは作らない（一時フォルダを使う）。
  python web_backfill_db.py --date 20261101 --seed 2605041101
"""
import argparse, json, re, sys, tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import web_live as W
import web_results as WR
import web_to_db as WD


def head_of(rid):
    """結果ページの見出しから レース名・距離・馬場・条件 を読む（古い日の出走表ページは 500 を返すことがあるため。読み方は web_live.parse_race と同じ）"""
    soup = W.get(W.BASE + "result/" + rid)
    lines = (soup.find("main") or soup).get_text("\n", strip=True).split("\n")
    for i, ln in enumerate(lines):
        if ln.endswith("発走") and i + 2 < len(lines):
            title, j, grade = lines[i + 1], i + 2, ""
            if re.fullmatch(r"(GIII|GII|GI|L|J・GIII|J・GII|J・GI)", lines[j]):
                grade, j = lines[j], j + 1
            course = " ".join(lines[j:j + 14]).split("払戻金")[0].split("本賞金")[0].replace("： ", "：")
            cm = re.search(r"(芝|ダート|障害)\S*\s*(\d{3,4})m", course)
            bm = re.search(r"馬場：(\S+)", course)
            km = re.search(r"馬場：\S+\s+(.+?)(?:\s+[（\[]|\s+馬齢|\s+定量|\s+別定|\s+ハンデ|$)", course)
            return dict(start=ln.replace("発走", ""), title=title + (" " + grade if grade else ""), cond=km.group(1) if km else course,
                        surf={"芝": "芝", "ダート": "ダ", "障害": "障"}[cm.group(1)] if cm else "", dist=cm.group(2) if cm else "", baba=bm.group(1) if bm else ""), soup
    return {}, soup


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--seed", required=True, help="その日のどれか1レースのID（例 2605041101）")
    a = ap.parse_args()
    _, soup = head_of(a.seed)
    prefixes = sorted({m.group(1) for x in soup.find_all("a", href=True) for m in [re.search(r"/keiba/race/(?:list|result|denma)/(\d{8})", x["href"])] if m})
    prefixes = [p for p in prefixes if p[:2] == a.seed[:2]]
    if a.seed[:8] not in prefixes:
        prefixes.append(a.seed[:8])
    print("競馬場:", [(p, W.VENUE[p[2:4]]) for p in sorted(prefixes)])
    probs, res = {}, {}
    for p in sorted(prefixes):
        venue = W.VENUE[p[2:4]]
        for R in range(1, 13):
            rid = f"{p}{R:02d}"
            try:
                head, _ = head_of(rid)
                r = WR.parse(rid)
            except Exception as e:
                print("ERR", rid, str(e)[:60])
                continue
            if not head or head.get("surf") == "障" or not r.get("rows"):
                continue
            key = f"{venue}{R}"
            dist = f"{head['surf']}{head['dist']}m"
            probs[key] = dict(venue=venue, R=R, n=len(r["rows"]), title=head["title"], start=head.get("start", ""), dist=dist, baba=head.get("baba", ""),
                              cond=head.get("cond", ""), rid=rid, horses=[])
            r.update(title=head["title"], dist=dist, baba=head.get("baba", ""), n=len(r["rows"]), venue=venue, R=R)
            for i, h in enumerate(sorted([x for x in r["rows"] if x["odds"]], key=lambda x: x["odds"])):
                h["pop"] = i + 1
            res[key] = r
            print(key, head["title"], dist, head.get("baba"), [h["uma"] for h in sorted(r["rows"], key=lambda x: x["rank"])[:3]], flush=True)
    tmp = Path(tempfile.mkdtemp(prefix="backfill_"))
    (tmp / f"{a.date}_web_probs.json").write_text(json.dumps(dict(made_at="backfill", races=probs), ensure_ascii=False), encoding="utf-8")
    (tmp / f"{a.date}_web_results.json").write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    keep = W.OUT
    W.OUT = tmp                       # web_to_db は W.OUT から読む。版ファイルの置き場（web_live）を汚さないよう一時フォルダに向ける
    try:
        sys.argv = ["web_to_db.py", "--date", a.date]
        WD.main()
    finally:
        W.OUT = keep


if __name__ == "__main__":
    main()

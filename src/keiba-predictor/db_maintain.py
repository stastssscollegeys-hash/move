# -*- coding: utf-8 -*-
"""db_maintain.py — 蓄積DB（JRA-VAN 終了後の history_web）を整えて、予想に使う表を作り直す。開催日の夜か翌朝に1回。2026-11-29 新設

きっかけ（2026-11-29 ユーザー指示）: 「蓄積データもブラッシュアップして、今後の予想でしっかり使うように」。点検で分かった穴:
  ・11月以降の成績は 父・母父が全部空（5,036行）／斤量の欠け 471行／天候の欠け／新しくデビューした馬のIDが仮（web:馬名・522頭）／通過順が「かたまり」の近似
やること（上から順）:
  1. resource … Yahoo の結果から作った日（_src が nk でない日）を、netkeiba のデータベースの結果ページから取り直す（正しい馬ID・斤量・天候・通過順）。
                 元のファイルは db/history_web_yahoo_bak/ に残す。レースが足りない・着順が食い違うときは取り直さず元のまま（結果ページがまだ出ていない日など）
  2. blood    … 父・母父を埋める。①JRA-VAN 時代の成績にある馬は、そこから ②無い馬（デビューしたばかり）は血統ページから（db/blood_web.json にためる）
  3. audit    … 点検（日付の抜け・重複・項目の欠け・仮IDの残り）を表示
  4. rebuild  … 予想で引く表を作り直す: 勝ち馬の型（winner_profile）・時計の指数（yoko_hikaku）・新馬戦の型（debut_profile）・コースの型（course_profile）
  python db_maintain.py                 # 全部
  python db_maintain.py --skip rebuild  # 作り直しを飛ばす（--skip は resource blood audit rebuild から複数可）
  python db_maintain.py --date 20261206 # resource をその日だけ
"""
from __future__ import annotations
import argparse, collections, datetime, glob, json, os, re, shutil, subprocess, sys, time, unicodedata
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
import requests
from bs4 import BeautifulSoup

DB = Path.home() / "Desktop" / "競馬予想レポート" / "daily_pdca" / "db"
WEB = DB / "history_web"
BAK = DB / "history_web_yahoo_bak"
WL = DB.parent / "web_live"
BLOOD = DB / "blood_web.json"
HERE = Path(__file__).resolve().parent
UA = {"User-Agent": "Mozilla/5.0"}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def resource(only=None):
    BAK.mkdir(exist_ok=True)
    for f in sorted(WEB.glob("results_web_*.json")):
        d = f.stem[-8:]
        if only and d != only:
            continue
        old = jload(f)
        if old and all(r.get("_src") == "nk" for r in old):
            continue
        pf = WL / f"{d}_web_probs.json"
        if not pf.exists():
            print(d, "版ファイルが無いので接頭辞が分からない → python web_backfill_nk.py --find", d)
            continue
        pre = sorted({v["rid"][:8] for v in jload(pf)["races"].values()})
        bak = BAK / f.name
        if not bak.exists():
            shutil.copy(f, bak)
        rc = subprocess.run([sys.executable, str(HERE / "web_backfill_nk.py"), "--date", d, "--prefix"] + pre, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(HERE))
        new = jload(f)
        ko = {(r["競馬場"], int(r["R"]), int(r["馬番"])): r for r in old}
        kn = {(r["競馬場"], int(r["R"]), int(r["馬番"])): r for r in new}
        lost = {k[:2] for k in ko} - {k[:2] for k in kn}
        diff = sum(1 for k in ko if k in kn and ko[k]["着順int"] != kn[k]["着順int"])
        bad = any(r.get("_src") != "nk" for r in new) or lost or diff or len(new) < len(old) * 0.97
        print(f"{d} {pre} 元 {len(old)}行 → 取り直し {len(new)}行 ／ 足りないレース {sorted(lost)} ／ 着順の食い違い {diff}" + ("　→ 元に戻した" if bad else "　OK"), flush=True)
        if bad:
            shutil.copy(bak, f)


def ped(hid):
    """血統ページから (父, 母父)。読めなければ None"""
    try:
        r = requests.get(f"https://db.netkeiba.com/horse/ped/{hid}/", headers=UA, timeout=30)
        if r.status_code != 200:
            return None
        s = BeautifulSoup(r.content.decode("euc-jp", errors="replace") if b"charset=euc" in r.content[:2000].lower() else r.content.decode("utf-8", errors="replace"), "html.parser")
        t = s.find("table", class_="blood_table")
        if not t:
            return None
        tds = t.find_all("td")
        rows = max(int(td.get("rowspan") or 1) for td in tds)           # 5代血統表: 父と母は rowspan が全体の半分、母父は母の次の世代の最初
        half = [td for td in tds if int(td.get("rowspan") or 1) == rows]
        quarter = [td for td in tds if int(td.get("rowspan") or 1) == rows // 2]
        nm = lambda td: unicodedata.normalize("NFKC", (td.find("a") or td).get_text(" ", strip=True)).split("(")[0].strip()          # 「Congrats (米)」の国の印を落とす（JRA-VAN の表記に合わせる）
        if len(half) >= 2 and len(quarter) >= 3:
            return nm(half[0]), nm(quarter[2])                          # quarter: 父父・父母・母父・母母
    except Exception:
        return None
    return None


def blood(limit=1500):
    jv = {}
    for f in sorted((DB / "history_target").glob("results_*.json"))[-4:]:          # 直近4年ぶんで足りる（それより前の馬はほぼ走っていない）
        for r in jload(f):
            if r.get("父") and r.get("horse_id"):
                jv[str(r["horse_id"])] = (r["父"], r.get("母父") or "")
    cache = jload(BLOOD) if BLOOD.exists() else {}
    need, files = [], {}
    for f in sorted(WEB.glob("results_web_*.json")):
        rows = jload(f)
        files[f] = rows
        for r in rows:
            h = str(r.get("horse_id") or "")
            if not r.get("父") and h not in jv and h not in cache and re.fullmatch(r"\d{10}", h):
                need.append(h)
    need = list(dict.fromkeys(need))
    print(f"血統: JRA-VAN 時代の成績から引ける馬 {len(jv):,}頭 ／ 血統ページから取る馬 {len(need)}頭（今回は {min(len(need), limit)}頭まで）", flush=True)
    for i, h in enumerate(need[:limit]):
        time.sleep(0.35)
        p = ped(h)
        cache[h] = list(p) if p else None
        if i % 100 == 99:
            BLOOD.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
            print(f"  {i + 1}頭", flush=True)
    BLOOD.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
    n = m = 0
    for f, rows in files.items():
        ch = False
        for r in rows:
            if r.get("父"):
                continue
            b = jv.get(str(r.get("horse_id"))) or cache.get(str(r.get("horse_id")))
            if b:
                r["父"], r["母父"] = b[0], b[1]
                n += 1; ch = True
            else:
                m += 1
        if ch:
            f.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    print(f"血統を埋めた {n:,}行 ／ まだ空 {m:,}行")


def audit():
    web = []
    for f in sorted(WEB.glob("results_web_*.json")):
        web += jload(f)
    last_jv = max(str(r["date"]) for r in jload(sorted((DB / "history_target").glob("results_*.json"))[-1]))
    ds = sorted({str(r["date"]) for r in web})
    dd = [datetime.date(int(d[:4]), int(d[4:6]), int(d[6:])) for d in [last_jv] + ds]
    gaps = [(a.isoformat(), b.isoformat()) for a, b in zip(dd, dd[1:]) if (b - a).days > 7]
    miss = lambda k: sum(1 for r in web if r.get(k) in (None, "", 0, 0.0, []))
    dup = sum(1 for v in collections.Counter((str(r["date"]), r["競馬場"], int(r["R"]), int(r["馬番"])) for r in web).values() if v > 1)
    print(f"点検: Webの成績 {len(web):,}行・{len(ds)}日（{ds[0]}〜{ds[-1]}）／JRA-VAN の成績は {last_jv} まで")
    print(f"  7日より空いた所 {gaps or 'なし'} ／ 重複 {dup} ／ 仮のID（web:馬名） {sum(1 for r in web if str(r.get('horse_id')).startswith('web:'))}行 ／ 別サイトから取り直していない日 {sorted({str(r['date']) for r in web if r.get('_src') != 'nk'}) or 'なし'}")
    print("  欠け: " + " ／ ".join(f"{k} {miss(k)}" for k in ("父", "母父", "天候", "斤量_kg", "後3F", "コーナー通過", "ラップ", "馬体重", "単勝オッズ")))
    # 2026-12-01 追加: JRA-VAN 時代と表記・規則がそろっているか（そろっていないと、確率エンジンが過去の成績を引けない）
    from course_profile import style_db
    from racekey_norm import racekey
    old = []
    for f in sorted((DB / "history_target").glob("results_*.json"))[-3:]:
        old += jload(f)
    oj, ot, osr = {r.get("騎手") for r in old}, {r.get("厩舎") for r in old}, {r.get("父") for r in old}
    okey = set()
    for f in sorted((DB / "history_target").glob("results_*.json")):
        okey |= {racekey(r.get("レース名")) for r in jload(f) if r.get("馬番") == 1}
    sty = sum(1 for r in web if style_db(r.get("コーナー通過"), r.get("頭数")) != (r.get("脚質") or ""))
    fr = lambda rows: sum(1 for r in rows if r.get("脚質") in ("逃げ", "先行")) / max(1, sum(1 for r in rows if r.get("脚質")))
    nk = collections.Counter(racekey(r.get("レース名")) for r in web if r.get("馬番") == 1)
    nomatch = [k for k in nk if k and k not in okey]
    cnt = lambda k, known: collections.Counter(r.get(k) for r in web if r.get(k) and r.get(k) not in known)
    tj, tt, ts = cnt("騎手", oj), cnt("厩舎", ot), cnt("父", osr)
    long_t = sorted({r["厩舎"] for r in web if len(r.get("厩舎") or "") > 4 and not re.search(r"[A-Za-z\.&]", r["厩舎"])})
    print(f"  時代のそろい: 脚質の規則が違う行 {sty}（0が正しい）／前で運ぶ馬の割合 Web {fr(web):.1%}・JRA-VAN {fr(old):.1%}（差が3ポイント以内が目安）")
    print(f"    レース名（特別・重賞）{len([k for k in nk if k])}種類のうち過去に無い {len(nomatch)}: {nomatch[:12]}")
    print(f"    過去3年に無い名前: 騎手 {len(tj)}人{sum(tj.values())}行 {[k for k, _ in tj.most_common(6)]} ／ 厩舎 {len(tt)}・{sum(tt.values())}行 {[k for k, _ in tt.most_common(6)]} ／ 父 {len(ts)}・{sum(ts.values())}行")
    if long_t:
        print("    🔴 5文字以上の厩舎名が残っている（web_live.trainer_key を通っていない）:", long_t[:10])
    sat = [d for d in dd if d.weekday() == 5 and d + datetime.timedelta(days=1) not in dd]
    sun = [d for d in dd[1:] if d.weekday() == 6 and d - datetime.timedelta(days=1) not in dd]
    if sat or sun:
        print("  土日の片方だけある週（抜けかもしれない）:", [x.isoformat() for x in sat + sun])


def rebuild():
    for cmd in (["winner_profile.py"], ["yoko_hikaku.py", "--build"], ["debut_profile.py"], ["course_profile.py"]):
        rc = subprocess.run([sys.executable, str(HERE / cmd[0])] + cmd[1:], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=str(HERE))
        tail = [l for l in (rc.stdout or "").strip().splitlines() if not l.startswith("読み込み")][-1:] or [(rc.stderr or "")[-200:]]
        print("作り直し", " ".join(cmd), "→", tail[0][:150], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip", nargs="*", default=[])
    ap.add_argument("--date")
    a = ap.parse_args()
    if "resource" not in a.skip:
        resource(a.date)
    if "blood" not in a.skip:
        blood()
    if "audit" not in a.skip:
        audit()
    if "rebuild" not in a.skip:
        rebuild()


if __name__ == "__main__":
    main()

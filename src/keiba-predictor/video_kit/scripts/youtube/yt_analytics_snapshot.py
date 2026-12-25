# yt_analytics_snapshot.py — YouTube Studio の分析（詳細モード）の表を読んで、その日の控えを JSON に残す（2026-12-25）
# 視聴数の上がり下がりの原因を見るための道具。読むだけで、Studio の設定は何も変えない。
# 前提: デバッグChrome（9222）で YouTube Studio にログイン済み。同じフォルダの yt_studio_cdp.mjs を使う。
# 使い方: python yt_analytics_snapshot.py [--out docs/keiba_youtube_analytics] [--periods week,4_weeks]
#   出力: <out>/snapshot_YYYYMMDD.json（日別・動画別・流入元別。期間ごと）と、画面に要点
# 表は1ページぶん（上位およそ40行）だけ読む。動画ごとの日別の表は Studio 側で開けなかったので入れていない。
import argparse, datetime, json, os, re, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CDP = os.path.join(HERE, "yt_studio_cdp.mjs")
CH = "UCgNvrQOqNGFh50To1mPTU4w"   # アスメシ競馬予想（ログイン中の個人チャンネルとは別。URL に必ずこの ID を入れる）
BASE = (f"https://studio.youtube.com/channel/{CH}/analytics/tab-overview/period-default/explore"
        f"?entity_type=CHANNEL&entity_id={CH}&explore_type=TABLE_AND_CHART&metric=VIEWS&granularity=DAY")
MET = "".join("&t_metrics=" + m for m in ["VIEWS", "VIDEO_THUMBNAIL_IMPRESSIONS", "VIDEO_THUMBNAIL_IMPRESSIONS_VTR", "WATCH_TIME", "AVERAGE_WATCH_TIME"])
DIMS = {"day": "&dimension=DAY&o_column=DAY&o_direction=ANALYTICS_ORDER_DIRECTION_DESC",
        "video": "&dimension=VIDEO&o_column=VIEWS&o_direction=ANALYTICS_ORDER_DIRECTION_DESC",
        "traffic": "&dimension=TRAFFIC_SOURCE_TYPE&o_column=VIEWS&o_direction=ANALYTICS_ORDER_DIRECTION_DESC"}
JS = "(()=>{const t=document.body.innerText.replace(/\\n+/g,'|');const i=t.indexOf('合計');return i<0?'':t.slice(i+OFF,i+OFF+3500)})()"   # yt_studio_cdp.mjs の eval は4000字で切るので、3500字ずつ読む
TAB = f"https://studio.youtube.com/channel/{CH}/analytics/"   # 開いたあと URL が hub_overview に書き換わるので、タブは前半だけで探す


def node(*a):
    # node は成功しても終了コードが 0 でないことがある（終了時の Assertion）。出力の1行目だけを見る
    r = subprocess.run(["node", CDP, *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (r.stdout or "").strip().split("\n")[0]


def read(off=0):
    try:
        v = json.loads(node("eval", TAB, JS.replace("OFF", str(off))) or '""')
        return v if isinstance(v, str) else ""
    except ValueError:
        return ""


def close(tab_id):
    try:
        urllib.request.urlopen(f"http://localhost:9222/json/close/{tab_id}", timeout=15).read()
    except Exception as e:
        print("タブを閉じられなかった", e)


def num(s):
    s = s.replace(",", "").replace("%", "")
    if s in ("—", ""):
        return None
    if ":" in s:
        p = [int(x) for x in s.split(":")]
        return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]
    return float(s) if "." in s else int(s)


def parse(dim, text):
    c = text.split("|")
    rows, i = [], 0
    # 合計の行: 合計|視聴|表示|クリック率|再生時間|平均視聴
    total = dict(zip(["views", "impr", "ctr", "watch_h", "avd_s"], [num(x) for x in c[1:6]]))
    i = 6
    while i < len(c):
        try:
            if dim == "video":   # 長さ|題名|視聴|%|表示|クリック率|再生時間|%|平均視聴
                if not re.fullmatch(r"\d+:\d\d(:\d\d)?", c[i]):
                    break
                rows.append({"len_s": num(c[i]), "title": c[i + 1], "views": num(c[i + 2]), "impr": num(c[i + 4]),
                             "ctr": num(c[i + 5]), "watch_h": num(c[i + 6]), "avd_s": num(c[i + 8])})
                i += 9
            else:               # 名前（日付・流入元）|視聴|%|表示|クリック率|再生時間|%|平均視聴。表示が「—」のときは % が無い
                name = c[i]
                if dim == "day" and not re.fullmatch(r"\d{4}/\d\d/\d\d", name):
                    break
                views = num(c[i + 1]); j = i + 3
                if c[j] == "—":
                    impr, ctr, j = None, None, j + 2
                else:
                    impr, ctr, j = num(c[j]), num(c[j + 1]), j + 2
                rows.append({"name": name, "views": views, "impr": impr, "ctr": ctr, "watch_h": num(c[j]), "avd_s": num(c[j + 2])})
                i = j + 3
        except (IndexError, ValueError):
            break
    return {"total": total, "rows": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.normpath(os.path.join(HERE, "../../../../../docs/keiba_youtube_analytics")))
    ap.add_argument("--periods", default="week,4_weeks")
    a = ap.parse_args()
    snap = {"taken": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "channel": CH, "data": {}}
    for p in a.periods.split(","):
        for dim, q in DIMS.items():
            url = BASE + "&time_period=" + p + MET + q
            tab = json.loads(node("open", url))["id"]
            text = ""
            for _ in range(8):
                time.sleep(6)
                text = read()
                if text.count("|") > 12 and "合計|—" not in text:
                    break
            for k in (1, 2, 3):   # 続きを読む（合計で14,000字まで）
                more = read(3500 * k)
                text += more
                if len(more) < 3500:
                    break
            close(tab)
            d = parse(dim, text) if text else {"total": {}, "rows": []}
            snap["data"][f"{p}/{dim}"] = d
            print(f"{p}/{dim}: {len(d['rows'])}行 合計 {d['total']}")
            if not d["rows"]:
                print("  読めなかった（ログイン・チャンネルの切り替え・読み込みの遅れを確かめる）")
    os.makedirs(a.out, exist_ok=True)
    f = os.path.join(a.out, "snapshot_" + datetime.date.today().strftime("%Y%m%d") + ".json")
    json.dump(snap, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("保存:", f)


if __name__ == "__main__":
    sys.exit(main())

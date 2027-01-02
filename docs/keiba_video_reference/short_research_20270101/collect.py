# -*- coding: utf-8 -*-
"""競馬のショートを YouTube の検索（4分未満の動画）から集めて、再生数の順に並べる"""
import json, subprocess, sys, urllib.parse
Q = ["競馬 期待値 shorts", "競馬 回収率 shorts", "馬券 買い方 shorts", "競馬予想 shorts", "競馬 データ 検証 shorts", "競馬 初心者 shorts", "競馬 穴馬 shorts", "単勝 複勝 shorts", "3連複 shorts 競馬", "ワイド 馬連 競馬 shorts", "競馬 豆知識 馬券", "競馬 勝ち方 shorts", "期待値 馬券", "競馬 AI予想 shorts"]
R = {}
for q in Q:
    u = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(q) + "&sp=EgQQARgB"
    p = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--playlist-end", "60", u], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    try: E = json.loads(p.stdout).get("entries", [])
    except Exception as e: print("NG", q, p.stderr[-200:]); continue
    n = 0
    for e in E:
        if not e or not e.get("id"): continue
        d = e.get("duration") or 0
        if d and d > 185: continue
        x = R.setdefault(e["id"], dict(id=e["id"], title=e.get("title"), ch=e.get("channel") or e.get("uploader"), dur=d, views=e.get("view_count") or 0, url=e.get("url"), q=[])); x["q"].append(q); n += 1
    print(q, len(E), n, flush=True)
L = sorted(R.values(), key=lambda x: -x["views"]); json.dump(L, open("all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(L))
for x in L[:70]: print(x["views"], x["dur"], x["id"], x["ch"], "|", (x["title"] or "")[:60])

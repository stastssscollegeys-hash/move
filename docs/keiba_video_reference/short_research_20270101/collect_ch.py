# -*- coding: utf-8 -*-
"""伸びている競馬チャンネル（2026-12-31 のサムネ調査の60本に出たチャンネル＋検索で出たショート中心のチャンネル＋自分のチャンネル）のショート欄を集める"""
import json, subprocess, collections
T = json.load(open("../thumb_research_20261231/top60.json", encoding="utf-8"))
CH = collections.OrderedDict((x["channel_id"], x["channel"]) for x in T)
A = json.load(open("all.json", encoding="utf-8"))
OWN = "UCgNvrQOqNGFh50To1mPTU4w"; CH[OWN] = "（自分）アスメシ競馬予想"
R = []
for cid, name in CH.items():
    p = subprocess.run(["yt-dlp", "--flat-playlist", "-J", "--playlist-end", "150", f"https://www.youtube.com/channel/{cid}/shorts"], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    try: E = [e for e in json.loads(p.stdout).get("entries", []) if e and e.get("id")]
    except Exception: print("なし", name, flush=True); continue
    v = sorted([e.get("view_count") or 0 for e in E], reverse=True)
    print(len(E), name, "最大", v[0] if v else 0, "真ん中", v[len(v) // 2] if v else 0, flush=True)
    R += [dict(id=e["id"], title=e.get("title"), ch=name, cid=cid, views=e.get("view_count") or 0) for e in E]
json.dump(R, open("shorts_by_channel.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

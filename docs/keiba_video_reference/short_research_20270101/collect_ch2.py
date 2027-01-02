# -*- coding: utf-8 -*-
"""チャンネルのショート欄のページから、新しい順の約48本の題名と再生数を読む（yt-dlp の一覧には再生数が入らないため）"""
import json, re, urllib.request, collections, time
S = json.load(open("shorts_by_channel.json", encoding="utf-8")); CH = collections.OrderedDict((x["cid"], x["ch"]) for x in S)
def num(t):
    m = re.search(r"([\d.,]+)\s*(万|億)?\s*回", t)
    if not m: return 0
    return int(float(m.group(1).replace(",", "")) * {"万": 1e4, "億": 1e8, None: 1}[m.group(2)])
R = []
for cid, name in CH.items():
    try:
        h = urllib.request.urlopen(urllib.request.Request(f"https://www.youtube.com/channel/{cid}/shorts", headers={"Accept-Language": "ja", "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Cookie": "CONSENT=YES+1"}), timeout=30).read().decode("utf-8", "ignore")
    except Exception as e: print("NG", name, e); continue
    sub = re.search(r'チャンネル登録者数 ([\d.万]+)人', h)
    it = re.findall(r'"videoId":"([\w-]{11})"[^{}]{0,400}?"accessibilityText":"([^"]+)"', h)
    if not it: it = [(a, b) for b, a in re.findall(r'"accessibilityText":"([^"]+?回視聴[^"]*)".{0,1500}?"videoId":"([\w-]{11})"', h)]
    seen = {}; 
    for vid, t in it:
        if "回視聴" in t and vid not in seen: seen[vid] = t
    v = sorted((num(t) for t in seen.values()), reverse=True)
    print(len(seen), name, "登録", sub.group(1) if sub else "?", "最大", v[0] if v else 0, "真ん中", v[len(v) // 2] if v else 0, flush=True)
    R += [dict(id=k, ch=name, cid=cid, sub=sub.group(1) if sub else None, views=num(t), text=t) for k, t in seen.items()]
    time.sleep(1.5)
json.dump(R, open("shorts_views.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
R.sort(key=lambda x: -x["views"])
for x in R[:45]: print(x["views"], x["id"], x["ch"][:14], "|", x["text"][:70])

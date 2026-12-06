# -*- coding: utf-8 -*-
"""競馬予想ジャンルの YouTube チャンネル調査（2026-12-06）: 検索（チャンネル絞り込み）→ 登録者1万人以上 → 動画タブ・ショートタブの直近の題名と再生数を集める。公開ページだけを読む。"""
import json, re, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36", "Accept-Language": "ja,en;q=0.5", "Cookie": "CONSENT=YES+1; SOCS=CAI"}
def yd(u):
    h = urllib.request.urlopen(urllib.request.Request("https://www.youtube.com" + u, headers=H), timeout=30).read().decode("utf-8", "replace")
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", h, re.S)
    return json.loads(m.group(1)) if m else {}
def walk(o, k, out=None):
    out = [] if out is None else out
    if isinstance(o, dict):
        if k in o: out.append(o[k])
        for v in o.values(): walk(v, k, out)
    elif isinstance(o, list):
        for v in o: walk(v, k, out)
    return out
def num(s):
    m = re.search(r"([\d.]+)\s*(万|億)?", (s or "").replace(",", ""))
    return float(m.group(1)) * {"万": 1e4, "億": 1e8, None: 1}[m.group(2)] if m else 0
QS = ["競馬予想", "競馬 AI予想", "重賞予想", "競馬 データ分析", "競馬 買い目", "競馬 予想 指数", "競馬予想 チャンネル", "G1 予想 競馬", "阪神ジュベナイルフィリーズ 予想", "競馬 追い切り", "競馬 穴馬", "競馬 回顧",
      "競馬 ゆっくり解説", "競馬 予想 ずんだもん", "競馬 データ 検証", "競馬 血統", "競馬 全頭診断", "競馬 予想 ショート", "競馬 AI", "競馬 展開予想", "朝日杯 予想", "有馬記念 予想", "チャンピオンズカップ 予想", "競馬 レース回顧 反省"]
CH = {}
for q in QS:
    try:
        d = yd("/results?search_query=" + urllib.parse.quote(q) + "&sp=EgIQAg%253D%253D")
        for c in walk(d, "channelRenderer"):
            s = (c.get("videoCountText") or {}).get("simpleText") or (c.get("subscriberCountText") or {}).get("simpleText") or ""
            CH[c["channelId"]] = dict(t=c["title"]["simpleText"], sub=num(s), handle=(c.get("subscriberCountText") or {}).get("simpleText"), desc="".join(r["text"] for r in (c.get("descriptionSnippet") or {}).get("runs", []))[:120])
    except Exception as e: print("search NG", q, e)
    time.sleep(0.4)
print("channels", len(CH), "≥1万", sum(1 for c in CH.values() if c["sub"] >= 1e4))
CH["UCgNvrQOqNGFh50To1mPTU4w"] = dict(t="アスメシ競馬予想（自分）", sub=164, handle="", desc="")
def pv(d):
    out = []
    for v in walk(d, "lockupViewModel"):
        try:
            md = v["metadata"]["lockupMetadataViewModel"]; parts = [p for ps in walk(md.get("metadata"), "metadataParts") for p in ps]
            vw = next((p["text"]["content"] for p in parts if "視聴" in (p.get("accessibilityLabel") or "")), ""); pp = next((p["text"]["content"] for p in parts if "前" in p.get("text", {}).get("content", "")), "")
            l = next((b.get("text") for b in walk(v.get("contentImage"), "thumbnailBadgeViewModel")), "")
            out.append(dict(t=md["title"]["content"], v=num(vw), p=pp, l=l or "", id=v.get("contentId")))
        except Exception: pass
    return out
def ps(d): return [dict(t=(v.get("overlayMetadata") or {}).get("primaryText", {}).get("content"), v=num((v.get("overlayMetadata") or {}).get("secondaryText", {}).get("content"))) for v in walk(d, "shortsLockupViewModel")]
OUT = {}
for i, (cid, c) in enumerate(sorted(CH.items(), key=lambda x: -x[1]["sub"])):
    if c["sub"] < 1e4 and cid != "UCgNvrQOqNGFh50To1mPTU4w": continue
    try:
        d = yd(f"/channel/{cid}/videos"); hd = json.dumps(d.get("header", {}), ensure_ascii=False); vc = re.search(r"([\d,]+) 本の動画", hd)
        try: ss = ps(yd(f"/channel/{cid}/shorts"))[:24]
        except Exception: ss = []
        OUT[cid] = dict(c, n_videos=vc.group(1) if vc else None, videos=pv(d)[:30], shorts=ss)
    except Exception as e: OUT[cid] = dict(c, err=str(e))
    time.sleep(0.3)
json.dump(OUT, open("channels.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", len(OUT), "videos有り", sum(1 for o in OUT.values() if o.get("videos")))

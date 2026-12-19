# -*- coding: utf-8 -*-
"""本編の中で過去の動画を勧める：声で案内した場面に「サムネ＋題名＋リンク」のパネルを重ね、YouTube のカードを張る時刻を書き出す。2026-12-19
  ユーザー指示「カードに設定した動画を見るように動画の中でも促して、画面上にリンクとサムネを表示して」「作ってる動画と親和性のある内容の動画を勧める形で」

台本の書き方（勧める場面に "ref" を足す。同じ ref が続く場面のあいだ、パネルを出し続ける）:
  {"id": 31, "speaker": "asumeshi", "narration": "点数と軸の話は、さんれんぷくフォーメーションの動画でくわしく比べています。右上のカードか、概要欄から見てください。",
   "ref": "M9Fay5aZF6o"}            # 題名を画面用に短くしたいときは {"id": "M9Fay5aZF6o", "title": "3連複フォーメーション 点数と軸"}

  python ref_cards.py check <script.json>                    # 声を作る前に。NG 0件まで直す
  python ref_cards.py burn  <script.json> [--in 完成.mp4] [--limit 秒]   # 音の仕上げのあとに。パネルを重ねる（映像だけ作り直し・音はそのまま）

burn のあとに出るもの:
  {tag}_refcards.json … カードを張る時刻（addcard.sh にそのまま渡せる 分:秒:00）と、概要欄に足す行
  元の動画は <名前>_noref.mp4 に残す（やり直しはここから。目で確かめたら消す）
決まり: カードは横長の本編だけ・1本5枚まで・公開済みの動画にしか張れない。画面はタップできないので、声は「右上のカードか、概要欄から」と言う。"""
import json, os, subprocess, sys, tempfile, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve()
CATALOG = HERE.parents[2] / "templates" / "video_catalog.json"
MIN_SHOW = 6.0      # パネルを出す最短の秒（短いせりふでも読める長さ）
MAX_REFS = 5        # YouTube のカードの上限
CUE = ("カード", "概要欄")


def refs_of(script: dict) -> list:
    """[(場面の位置, 動画ID, 画面用の題名 or None)]"""
    out = []
    for i, sc in enumerate(script["scenes"]):
        r = sc.get("ref")
        if r:
            out.append((i, r if isinstance(r, str) else r["id"], None if isinstance(r, str) else r.get("title")))
    return out


def catalog() -> dict:
    return {v["id"]: v for v in json.loads(CATALOG.read_text(encoding="utf-8"))["videos"]} if CATALOG.exists() else {}


def is_public(vid: str) -> bool:
    try:
        urllib.request.urlopen(f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={vid}&format=json", timeout=15)
        return True
    except Exception:
        return False


def groups(script: dict) -> list:
    """続いている同じ ref を1つにまとめる → [{id, title, first, last}]（first・last は場面の位置）"""
    out = []
    for i, vid, title in refs_of(script):
        if out and out[-1]["id"] == vid and out[-1]["last"] == i - 1:
            out[-1]["last"] = i
            out[-1]["title"] = out[-1]["title"] or title
        else:
            out.append({"id": vid, "title": title, "first": i, "last": i})
    return out


def check(sp: Path) -> int:
    script = json.loads(sp.read_text(encoding="utf-8"))
    c = script.get("canvas", {})
    tall = c.get("h", 1920) > c.get("w", 1080)
    gs, cat, ng, warn = groups(script), catalog(), [], []
    if tall:
        if gs:
            ng.append("縦の動画（ショート）にカードは張れません。ref を外し、関連動画（yt_related.sh）で本編につなぎます")
    elif not gs:
        ng.append("過去の動画を勧める場面（ref）が1つもありません。video_catalog.py find で中身の近い本編を探し、話が出る場面に入れます")
    ids = []
    for g in gs:
        if g["id"] not in ids:
            ids.append(g["id"])
        sc = script["scenes"]
        near = "".join(sc[j]["narration"] for j in range(max(0, g["first"] - 1), min(len(sc), g["last"] + 2)))
        no = sc[g["first"]]["id"]
        if not any(w in near for w in CUE):
            ng.append(f"場面{no}: 声の案内がありません（「右上のカードか、概要欄から見てください」のように言う）")
        if sc[g["first"]].get("speaker") not in (None, "asumeshi", "narrator"):
            warn.append(f"場面{no}: 勧めるのは解説役のせりふにします（聞き役に言わせない）")
        if g["first"] < 3:
            warn.append(f"場面{no}: 冒頭すぐに外へ案内すると、この動画から離れます。話が一段落した所に置きます")
        v = cat.get(g["id"])
        if v and v["kind"] == "short":
            warn.append(f"場面{no}: {g['id']} はショートです。勧めるのは本編にします")
        if not is_public(g["id"]):
            ng.append(f"場面{no}: {g['id']} は公開されていません（カードは公開済みの動画にしか張れません）")
        elif not v:
            warn.append(f"場面{no}: {g['id']} が一覧にありません（video_catalog.py update を回すか、動画IDを確かめる）")
        print(f"  場面{no}〜{sc[g['last']]['id']}  {g['id']}  {(g['title'] or (v or {}).get('title') or '？')[:40]}")
    if len(ids) > MAX_REFS:
        ng.append(f"勧める動画が{len(ids)}本あります。カードは{MAX_REFS}枚までです")
    if len(ids) != len(gs):
        warn.append("同じ動画を2回以上勧めています（カードは1つの動画に1枚でよい。2回目の場面は声だけにして ref を外す）")
    for m in warn:
        print("  ⚠ " + m)
    for m in ng:
        print("  NG " + m)
    print(f"{'NG ' + str(len(ng)) + '件' if ng else 'OK'}（勧める動画 {len(ids)}本）")
    return len(ng)


def font(size: int):
    from PIL import ImageFont
    cands = [os.environ.get("KVC_FONT_FILE"), "C:/Windows/Fonts/meiryob.ttc", "C:/Windows/Fonts/BIZ-UDGothicB.ttc",
             "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]
    for p in cands:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    sys.exit("日本語の太い字体が見つかりません。KVC_FONT_FILE に字体のファイルを指定してください")


def thumb(vid: str, cache: Path):
    from PIL import Image
    p = cache / f"{vid}.jpg"
    if not p.exists():
        for name in ("maxresdefault", "sddefault", "hqdefault"):
            try:
                data = urllib.request.urlopen(f"https://i.ytimg.com/vi/{vid}/{name}.jpg", timeout=20).read()
                if len(data) > 5000:
                    p.write_bytes(data)
                    break
            except Exception:
                continue
        else:
            sys.exit(f"サムネが取れませんでした: {vid}")
    im = Image.open(p).convert("RGB")
    w, h = im.size
    if w * 9 > h * 16 + 16:
        nw = h * 16 // 9
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    elif h * 16 > w * 9 + 16:      # 4:3 のサムネは上下の黒い帯を落とす
        nh = w * 9 // 16
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    return im


def wrap(draw, text: str, f, width: int, lines: int) -> list:
    out, cur = [], ""
    for ch in text:
        if draw.textlength(cur + ch, font=f) > width:
            out.append(cur)
            cur = ch
            if len(out) == lines:
                break
        else:
            cur += ch
    else:
        out.append(cur)
    if len(out) > lines or (len(out) == lines and "".join(out) != text):
        out = out[:lines]
        while out[-1] and draw.textlength(out[-1] + "…", font=f) > width:
            out[-1] = out[-1][:-1]
        out[-1] += "…"
    return out


def panel(vid: str, title: str, W: int, cache: Path) -> Path:
    """右上に出すパネル（見出し・サムネ・題名・リンク）。大きさは画面の幅 1920 を基準に伸び縮み"""
    from PIL import Image, ImageDraw
    k = W / 1920
    pw, pad = int(460 * k), int(14 * k)
    f_head, f_title, f_foot, f_url = font(int(27 * k)), font(int(25 * k)), font(int(21 * k)), font(int(23 * k))
    tw = pw - pad * 2
    th = tw * 9 // 16
    d0 = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    title = title.strip()
    tl = wrap(d0, title, f_title, tw, 2)
    head_h, line_h, foot_h = int(46 * k), int(33 * k), int(66 * k)
    ph = head_h + pad + th + pad // 2 + line_h * len(tl) + pad // 2 + foot_h + pad // 2
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(18 * k)
    d.rounded_rectangle((0, 0, pw - 1, ph - 1), r, fill=(16, 24, 44, 238), outline=(255, 214, 64, 255), width=max(2, int(4 * k)))
    d.rounded_rectangle((0, 0, pw - 1, head_h), r, fill=(255, 214, 64, 255))
    d.rectangle((0, head_h - r, pw - 1, head_h), fill=(255, 214, 64, 255))
    d.text((pw // 2, head_h // 2), "▶ あわせて見たい動画", font=f_head, fill=(20, 24, 40), anchor="mm")
    t = thumb(vid, cache).resize((tw, th), Image.LANCZOS)
    im.paste(t, (pad, head_h + pad))
    d.rectangle((pad, head_h + pad, pad + tw - 1, head_h + pad + th - 1), outline=(255, 255, 255, 255), width=max(1, int(2 * k)))
    y = head_h + pad + th + pad // 2
    for ln in tl:
        d.text((pad, y), ln, font=f_title, fill=(255, 255, 255))
        y += line_h
    y += pad // 2
    d.text((pad, y), "右上のカード・概要欄から見られます", font=f_foot, fill=(255, 214, 64))
    d.text((pad, y + int(30 * k)), f"youtu.be/{vid}", font=f_url, fill=(150, 215, 255))
    out = cache / f"panel_{vid}.png"
    im.save(out)
    return out


def burn(sp: Path, args: list):
    script = json.loads(sp.read_text(encoding="utf-8"))
    base, tag = sp.parent, sp.name.replace("script_", "").replace(".json", "")
    c = script.get("canvas", {})
    W, H = c.get("w", 1080), c.get("h", 1920)
    if H > W:
        sys.exit("縦の動画にはカードが張れないので、パネルも重ねません（関連動画でつなぐ）")
    gs = groups(script)
    if not gs:
        sys.exit("台本に ref の場面がありません")
    tm = json.loads((base / f"{tag}_timing.json").read_text(encoding="utf-8"))
    total, T = tm["total"], {t["id"]: t for t in tm["scenes"]}
    vid_in = Path(args[args.index("--in") + 1]) if "--in" in args else base / f"{tag}_{script.get('out_suffix', 'short')}.mp4"
    limit = float(args[args.index("--limit") + 1]) if "--limit" in args else None
    keep = vid_in.with_name(vid_in.stem + "_noref.mp4")
    src = keep if keep.exists() else vid_in        # やり直しは、いつも重ねる前の動画から
    cat, cache = catalog(), base / "_refcards"
    cache.mkdir(exist_ok=True)
    sc, items = script["scenes"], []
    for g in gs:
        a, b = T[sc[g["first"]]["id"]], T[sc[g["last"]]["id"]]
        st, en = a["start"], b["start"] + b["sec"]
        en = min(total - 0.5, max(en, st + MIN_SHOW))
        title = g["title"] or (cat.get(g["id"]) or {}).get("title")
        if not title:
            sys.exit(f"{g['id']} の題名が分かりません。台本の ref に title を書くか、video_catalog.py update を回してください")
        items.append({"id": g["id"], "title": title, "start": round(st, 2), "end": round(en, 2), "scene": sc[g["first"]]["id"],
                      "card_time": f"{int(st // 60)}:{int(st % 60):02d}:00", "png": str(panel(g["id"], title, W, cache))})
    for a, b in zip(items, items[1:]):
        if b["start"] < a["end"]:
            a["end"] = round(b["start"] - 0.1, 2)
    k = W / 1920
    x, y, fd = W - int(460 * k) - int(22 * k), int(112 * k), 0.35     # 右上。YouTube のカードの表示（右上の角）のすぐ下
    cmd = ["ffmpeg", "-y", "-threads", "1", "-i", str(src)]
    for it in items:
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{it['end'] + 0.1:.2f}", "-i", it["png"]]
    fc, last = [], "0:v"
    for n, it in enumerate(items, 1):
        fc.append(f"[{n}:v]format=rgba,fade=t=in:st={it['start']:.2f}:d={fd}:alpha=1,fade=t=out:st={it['end'] - fd:.2f}:d={fd}:alpha=1[p{n}]")
        fc.append(f"[{last}][p{n}]overlay={x}:{y}:eof_action=pass:enable='between(t,{it['start']:.2f},{it['end']:.2f})'[v{n}]")
        last = f"v{n}"
    part = Path(os.environ.get("KVC_LOCAL_TMP") or tempfile.gettempdir()) / f"kvc_{tag}_ref.part.mp4"
    cmd += ["-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "0:a?", "-c:v", "libx264", "-threads", "2", "-x264-params", "rc-lookahead=10",
            "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "copy"] + (["-t", str(limit)] if limit else []) + [str(part)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        print(r.stderr.decode("utf-8", "replace")[-1500:])
        sys.exit("パネルの重ね合わせに失敗しました")
    import shutil
    if limit:                                   # 試し（頭の数十秒だけ）。本番の動画は触らない
        out = vid_in.with_name(vid_in.stem + "_reftest.mp4")
        shutil.move(str(part), str(out))
        print(f"試し: {out}（確かめたら消す）")
        return
    if not keep.exists():
        vid_in.rename(keep)
    shutil.move(str(part), str(vid_in))
    desc = "▼動画の中で紹介した動画\n" + "\n".join(f"{it['title']}\nhttps://youtu.be/{it['id']}" for it in {i["id"]: i for i in items}.values())
    (base / f"{tag}_refcards.json").write_text(json.dumps({"cards": [{k2: v for k2, v in it.items() if k2 != "png"} for it in items], "desc": desc},
                                                          ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"✅ {vid_in}（重ねる前は {keep.name}。目で確かめたら消す）")
    print("\n■ カード（公開後・yt_cards の道具）: opencards.sh <この動画のID> →")
    for it in {i["id"]: i for i in items}.values():
        print(f"   addcard.sh <この動画のID> {it['id']} \"{it['title'][:12]}\" {it['card_time']}    # 場面{it['scene']}・{it['start']}〜{it['end']}秒")
    print("   → savecards.sh <この動画のID>\n\n■ 概要欄に足す\n" + desc)


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("check", "burn"):
        sys.exit(__doc__)
    sp = Path(sys.argv[2]).resolve()
    if sys.argv[1] == "check":
        sys.exit(1 if check(sp) else 0)
    burn(sp, sys.argv[3:])


if __name__ == "__main__":
    main()

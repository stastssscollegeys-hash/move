# -*- coding: utf-8 -*-
"""公開した動画の一覧（templates/video_catalog.json）を作る・その中から「いま作っている動画と中身が近い動画」を探す。2026-12-19
  ユーザー指示「過去に公開した動画で、作ってる動画と親和性のある内容の動画を勧める形で。いろんな動画の視聴を増やして登録者と再生数を増やしたい」

  python video_catalog.py update                # チャンネルの公開動画（本編・ショート）を取り直す（yt-dlp・ログイン不要・公開分だけ）
  python video_catalog.py find 3連複 買い方      # 題名に言葉が入る本編を、当たった言葉の多い順に出す（--all でショートも）
  python video_catalog.py list [分類]            # 分類ごとの一覧

  分類は題名から付ける目安（買い方／選び方／特集／1週前／枠順確定／最終結論／回顧／その他）。勧める動画を決めるのは台本を書く側（ref_cards.py check が確かめる）。
  チャンネルは環境変数 KEIBA_YT_CHANNEL（チャンネルID）で替えられる。"""
import json, os, re, subprocess, sys
from pathlib import Path

CHANNEL = os.environ.get("KEIBA_YT_CHANNEL", "UCgNvrQOqNGFh50To1mPTU4w")
OUT = Path(__file__).resolve().parents[2] / "templates" / "video_catalog.json"
GROUPS = [("回顧", r"回顧|振り返り|答え合わせ|的中】"), ("特集", r"特集"), ("最終結論", r"最終結論|最終予想|前日予想|当日|本命は|本命に"),
          ("枠順確定", r"枠順確定|枠"), ("1週前", r"1週前|１週前|1週間前|プレビュー|出走予定|想定\d+番人気|軸候補は"),
          ("買い方", r"買い方|フォーメーション|馬連|馬単|ワイド|3連複|3連単|単勝|複勝|馬券|回収率|断層"),
          ("選び方", r"選び方|騎手|産駒|血統|調教|追い切り|脚質|穴馬|人気馬|人気薄")]


def group_of(title: str) -> str:
    return next((g for g, pat in GROUPS if re.search(pat, title)), "その他")


def fetch(tab: str) -> list:
    r = subprocess.run(["yt-dlp", "--no-update", "--flat-playlist", "--print", "%(id)s\t%(title)s\t%(duration)s",
                        f"https://www.youtube.com/channel/{CHANNEL}/{tab}"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    rows = []
    for line in r.stdout.splitlines():
        p = line.split("\t")
        if len(p) == 3 and re.fullmatch(r"[\w-]{11}", p[0]):
            sec = int(float(p[2])) if p[2] not in ("NA", "None", "") else None
            rows.append({"id": p[0], "title": p[1], "sec": sec, "kind": "short" if tab == "shorts" else "long", "group": group_of(p[1])})
    if not rows and r.returncode:
        sys.exit("一覧が取れませんでした: " + r.stderr[-300:])
    return rows


def load() -> list:
    if not OUT.exists():
        sys.exit(f"一覧がありません。先に python {Path(__file__).name} update を回してください")
    return json.loads(OUT.read_text(encoding="utf-8"))["videos"]


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "update":
        vids = fetch("videos") + fetch("shorts")
        OUT.write_text(json.dumps({"channel": CHANNEL, "videos": vids}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"✅ {OUT}  本編 {sum(v['kind'] == 'long' for v in vids)}本・ショート {sum(v['kind'] == 'short' for v in vids)}本（新しい順）")
    elif cmd == "find":
        words = [w for w in sys.argv[2:] if not w.startswith("--")]
        pool = [v for v in load() if "--all" in sys.argv or v["kind"] == "long"]
        hit = sorted(((sum(w in v["title"] for w in words), -i, v) for i, v in enumerate(pool)), key=lambda x: (x[0], x[1]), reverse=True)
        for n, _, v in hit:
            if n:
                print(f"{n}語  {v['id']}  [{v['group']}]  {v['title']}")
        if not any(n for n, _, _ in hit):
            print("題名に当たる本編がありません。list で分類ごとに見てください")
    else:
        want = sys.argv[2] if len(sys.argv) > 2 else None
        for v in load():
            if v["kind"] == "long" and (not want or v["group"] == want):
                print(f"{v['id']}  [{v['group']}]  {v['title']}")


if __name__ == "__main__":
    main()

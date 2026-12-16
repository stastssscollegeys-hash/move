# -*- coding: utf-8 -*-
"""make_tiktok_short.py — YouTube のショートから TikTok 版を作る（2026-12-16 ユーザー指示「TikTok 用の最後の一言と説明文を足して」）

YouTube 版の最後の場面「チャンネル登録と高評価、よろしくお願いします。」だけを、TikTok 用の決まった声
  「本編は、プロフィールのリンクから見られます。フォローも、よろしくお願いします。」（assets/voice/asumeshi_tiktok_outro_raw.wav）
に差し替えた台本 script_{tag}_tiktok.json と声 {tag}_tiktok_NN.wav を作る。声の作り直しをしないので TTS の回数（1日100回）を使わない。
あわせて TikTok の説明文と固定コメント {tag}_tiktok_caption.txt を書き出す。

前提: 台本の最後の場面は「チャンネル登録と高評価、よろしくお願いします。」だけの場面にしておく（ほかの文と同じ場面に入れない）。

使い方:
  A) 声を作った直後（fix_greeting.py のあと・速さをかける前）:
       python scripts/video/make_tiktok_short.py <script.json>              # _raw から作る
     → 以後は script_{tag}_tiktok.json にも YouTube 版と同じ手順（速さ・音量・組み立て・add_bgm_se）をかける
  B) YouTube 版をもう組み立て終えたあと:
       python scripts/video/make_tiktok_short.py <script.json> --src audio --tempo 1.35   # 速さは YouTube 版と同じ値
     → YouTube 版と同じ組み立て（build_video.py。画像だけの古い形は build_short.py）→ add_bgm_se.py（同じ曲・同じ設定）
  組み立ては YouTube 版と同じ道具を使う。build_short.py は場面に mp4（3D）があると落ちる（2026-12-16 確認）
"""
import argparse, copy, json, re, shutil, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

REF = Path(__file__).resolve().parents[2] / "assets" / "voice" / "asumeshi_tiktok_outro_raw.wav"
OUTRO_NARRATION = "本編は、プロフィールのリンクから見られます。フォローも、よろしくお願いします。"
OUTRO_SUBTITLE = ["本編は", "<y>プロフィールのリンク</y>から", "<y>フォロー</y>も、", "よろしくお願いします。"]


def ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner"] + args, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def mean_db(p):
    m = re.search(r"mean_volume: (-?[\d.]+) dB", ff(["-i", str(p), "-af", "volumedetect", "-f", "null", "-"]))
    return float(m.group(1)) if m else None


def plain(lines):
    t = "".join(lines) if isinstance(lines, list) else str(lines)
    return re.sub(r"<[^>]+>", "", t)


ap = argparse.ArgumentParser()
ap.add_argument("script")
ap.add_argument("--src", default="_raw", help="声のフォルダ（_raw＝速さをかける前／audio＝仕上げたあと）")
ap.add_argument("--tempo", type=float, default=1.0, help="--src audio のとき YouTube 版と同じ速さ（例 1.35）")
a = ap.parse_args()

sp = Path(a.script).resolve()
S = json.load(open(sp, encoding="utf-8"))
tag = sp.name.replace("script_", "").replace(".json", "")
if tag.endswith("_tiktok"):
    sys.exit("NG: もう TikTok 版の台本です。YouTube 版の台本を渡してください")
last = S["scenes"][-1]
nar = last.get("narration", "")
rest = re.sub(r"チャンネル登録と?高評価[、,]?\s*(よろしく)?(お願いします|おねがいします)。?", "", nar).strip(" 。、")
if "チャンネル登録" not in nar or rest:
    sys.exit("NG: 最後の場面を「チャンネル登録と高評価、よろしくお願いします。」だけの場面に分けてください"
             f"（いまの最後の場面: {nar[:60]}）")

# 台本
T = copy.deepcopy(S)
T["note"] = (S.get("note", "") + " ／ TikTok版（最後の場面を TikTok 用の締めに差し替え・make_tiktok_short.py）").strip(" ／")
T["platform"] = "tiktok"
tl = T["scenes"][-1]
tl.update({"narration": OUTRO_NARRATION, "subtitle": OUTRO_SUBTITLE, "speaker": last.get("speaker") or "asumeshi"})
tl["sec"] = max(float(last.get("sec", 0) or 0), 4.5)
out_script = sp.with_name(f"script_{tag}_tiktok.json")
json.dump(T, open(out_script, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# 声
src = sp.parent / a.src
if not src.exists():
    sys.exit(f"NG: 声のフォルダがありません: {src}")
n = 0
for s in S["scenes"]:
    f = src / f"{tag}_{s['id']:02d}.wav"
    g = src / f"{tag}_tiktok_{s['id']:02d}.wav"
    if not f.exists():
        sys.exit(f"NG: 声がありません: {f.name}（先に声を作ってください）")
    if s is not last:
        shutil.copy2(f, g); n += 1
        continue
    gain = (mean_db(f) or -16.0) - (mean_db(REF) or -16.0)       # YouTube 版の締めと同じ大きさにそろえる
    af = f"volume={gain:.1f}dB" + (f",atempo={a.tempo}" if abs(a.tempo - 1.0) > 1e-6 else "")
    sr = re.search(r"(\d+) Hz", ff(["-i", str(f)]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(REF), "-af", af,
                    "-ar", sr.group(1) if sr else "24000", "-ac", "1", str(g)], check=True)
    n += 1

# 説明文と固定コメント
race = S.get("race", "").split(" 想定")[0].split(" 切り抜き")[0].strip()
race_tag = re.sub(r"[\s・（）()]", "", race)
grade = S.get("grade", "")
hook = S.get("tiktok_hook") or plain(S["scenes"][0].get("subtitle", ""))[:40]
tags = ["#競馬", "#競馬予想", f"#{race_tag}" if race_tag else "", f"#{grade}" if grade else "", "#AI予想", "#アスメシ競馬予想"]
caption = (f"【{race}】{hook}\n"
           "全頭の指数と印・買い目は本編で👉プロフィールのYouTubeから\n"
           "（YouTubeで「アスメシ競馬予想」と検索しても出ます）\n"
           "※馬券は20歳から。購入はご自身の判断で\n"
           + " ".join(t for t in tags if t))
pinned = "本編（全頭の指数・印・買い目）はプロフィールのYouTubeリンクから📺 あなたの本命もコメントで教えてください🐴"
cap = sp.parent / f"{tag}_tiktok_caption.txt"
cap.write_text("■ 説明文（キャプション）\n" + caption + "\n\n■ 固定コメント（投稿したら自分でコメントして固定）\n" + pinned + "\n", encoding="utf-8")

print(f"OK: {out_script.name}（最後の場面を TikTok 用の締めに差し替え）")
print(f"    声 {n} 本を {src.name}/{tag}_tiktok_NN.wav に作りました（締めの音量 {gain:+.1f}dB" + (f"・速さ ×{a.tempo}" if abs(a.tempo - 1.0) > 1e-6 else "") + "）")
print(f"    説明文と固定コメント: {cap.name}")
print("次: " + ("YouTube 版と同じ手順（速さ・音量・組み立て・add_bgm_se）を script_" + tag + "_tiktok.json にもかける" if a.src == "_raw"
             else f"python scripts/video/build_video.py {out_script} → add_bgm_se.py（YouTube 版と同じ組み立て・曲・設定）"))

# -*- coding: utf-8 -*-
"""finish.py: 章ごとの動画（out/ep01_a.mp4 … ep01_i.mp4）を1本につなぎ、BGM と効果音を入れて仕上げる。
  python ep01/finish.py            → out/ep01_full.mp4
  python ep01/finish.py --audio    → 音だけ作る（out/_mix.wav。聞いて確かめる用）
・声は -15 LUFS、BGM は -31 LUFS 前後（声のじゃまをしない大きさ）。BGM は章のまとまりごとに曲を替え、1.5秒で重ねて切り替える
・効果音は se_plan.json の [章, 行, 基準(S=行の頭/E=行の終わり/Q=キャラの声の頭), ずらすコマ数, ファイル, 音量]
・曲は output/shared-bgm、効果音は assets/se（効果音ラボの素材）"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
os.chdir(os.path.join(HERE, ".."))
TAGS = "abcdefghi"; FPS = 30
BGM_DIR = os.path.join(ROOT, "output", "shared-bgm"); SE_DIR = os.path.join(ROOT, "assets", "se")
# 章のまとまり → 曲
BGM = [("ab", "Socks on the Ceiling Fan.mp3"), ("cd", "Sun on My Sleeve.mp3"), ("e", "Corporate Descent.mp3"),
       ("fg", "Sun on My Sleeve.mp3"), ("h", "Corporate Descent.mp3"), ("i", "Morning Glow.mp3")]
TL = {t: json.load(open(f"ep01/public/timeline_{t}.json", encoding="utf-8")) for t in TAGS}
def dur(p): return float(subprocess.run(["ffprobe", "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: print(r.stderr[-1500:]); sys.exit(1)
vids = [f"out/ep01_{t}.mp4" for t in TAGS]
miss = [v for v in vids if not os.path.exists(v)]
if miss: print("まだ無い章:", miss); sys.exit(1)
D = {t: dur(v) for t, v in zip(TAGS, vids)}   # 実際の動画の長さで時刻を決める
OFF, acc = {}, 0.0
for t in TAGS: OFF[t] = acc; acc += D[t]
TOTAL = acc
print("全体 %.1f 秒（%d分%02d秒）" % (TOTAL, TOTAL // 60, TOTAL % 60))
# 概要欄に貼る目次の時刻（台本の "chapters"＝章の先頭の行）
for t in TAGS:
    for lid in json.load(open(f"ep01/script_{t}.json", encoding="utf-8")).get("chapters", []):
        s = OFF[t] + TL[t]["lines"][lid - 1]["start"] / FPS
        print("  %d:%02d  %s-%d  %s" % (s // 60, s % 60, t, lid, TL[t]["lines"][lid - 1]["text"][:16]))
# 1. 映像と声をつなぐ（作り直しなし）
open("out/_list.txt", "w", encoding="utf-8").write("".join(f"file 'ep01_{t}.mp4'\n" for t in TAGS))
if "--audio" not in sys.argv: run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "out/_list.txt", "-an", "-c", "copy", "out/_concat.mp4"])
# 声は動画の中の音ではなく public/voice_<章>.wav を、各章の動画の長さにそろえてつなぐ（動画は音なしで書き出してよい）
vi, vf = [], []
for k, t in enumerate(TAGS):
    vi += ["-i", f"ep01/public/voice_{t}.wav"]
    vf.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{D[t]:.4f}[v{k}]")
vf.append("".join(f"[v{k}]" for k in range(len(TAGS))) + f"concat=n={len(TAGS)}:v=0:a=1[out]")
run(["ffmpeg", "-y", "-v", "error"] + vi + ["-filter_complex", ";".join(vf), "-map", "[out]", "out/_voice.wav"])
# 2. BGM
XF = 1.5; ins, fc, t0 = [], [], 0.0
for k, (grp, name) in enumerate(BGM):
    d = sum(D[t] for t in grp); lastk = k == len(BGM) - 1
    ins += ["-stream_loop", "-1", "-t", "%.3f" % (d + (0 if lastk else XF)), "-i", os.path.join(BGM_DIR, name)]
    fc.append(f"[{k}:a]loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,afade=t=in:d={XF if k else 2.0},afade=t=out:st={d + (0 if lastk else XF) - (3.0 if lastk else XF):.3f}:d={3.0 if lastk else XF},adelay={int(t0 * 1000)}:all=1[b{k}]")
    t0 += d
fc.append("".join(f"[b{k}]" for k in range(len(BGM))) + f"amix=inputs={len(BGM)}:normalize=0:duration=longest,volume=-15dB[out]")
run(["ffmpeg", "-y", "-v", "error"] + ins + ["-filter_complex", ";".join(fc), "-map", "[out]", "-t", "%.3f" % TOTAL, "out/_bgm.wav"])
# 3. 効果音
plan = json.load(open("ep01/se_plan.json", encoding="utf-8")) if os.path.exists("ep01/se_plan.json") else []
ins, fc, n = [], [], 0
for tag, line, base, off, name, vol in plan:
    L = TL[tag]["lines"][line - 1]
    fr = {"S": L["start"], "E": L["end"], "Q": L.get("q", L["start"])}[base] + off
    p = os.path.join(SE_DIR, name)
    if not os.path.exists(p): print("効果音なし:", name); continue
    ins += ["-i", p]
    fc.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,volume={vol},adelay={int((OFF[tag] + fr / FPS) * 1000)}:all=1[s{n}]"); n += 1
if n:
    fc.append("".join(f"[s{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0:duration=longest[out]")
    run(["ffmpeg", "-y", "-v", "error"] + ins + ["-filter_complex", ";".join(fc), "-map", "[out]", "-t", "%.3f" % TOTAL, "out/_se.wav"])
# 4. 合わせる（声は -15 LUFS にそろえてから）
mixin = ["-i", "out/_voice.wav", "-i", "out/_bgm.wav"] + (["-i", "out/_se.wav"] if n else [])
f = "[0:a]loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[v];[v][1:a]" + ("[2:a]" if n else "") + f"amix=inputs={3 if n else 2}:normalize=0:duration=first,alimiter=limit=0.95[out]"
run(["ffmpeg", "-y", "-v", "error"] + mixin + ["-filter_complex", f, "-map", "[out]", "out/_mix.wav"])
print("効果音", n, "個")
if "--audio" in sys.argv: print("out/_mix.wav"); sys.exit(0)
run(["ffmpeg", "-y", "-v", "error", "-i", "out/_concat.mp4", "-i", "out/_mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "out/ep01_full.mp4"])
for p in ("out/_concat.mp4", "out/_voice.wav", "out/_bgm.wav", "out/_se.wav", "out/_mix.wav", "out/_list.txt"):
    if os.path.exists(p): os.remove(p)
print("out/ep01_full.mp4", round(os.path.getsize("out/ep01_full.mp4") / 1e6, 1), "MB")

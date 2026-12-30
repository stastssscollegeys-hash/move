#!/bin/bash
# 「動く図」の形を書き出す（2026-12-30）。メモリが少ないので約30秒ずつに分けて書き出し、つないでから声とBGMを入れる。
#   bash render_motion.sh <台本のフォルダ> <出力.mp4> [1つの長さ（コマ）=936]
# 先に build_props.py で <台本のフォルダ>/public/props.json・voice.wav（・bgm.mp3）を作っておく。
# できている部分（_parts/pN.mp4）は飛ばす。画面を直したら、その部分のファイルを消してから回す。
W="$(cd "$1" && (pwd -W 2>/dev/null || pwd))"; OUT="$2"; STEP=${3:-936}
R="$(cd "$(dirname "$0")/../../templates/race2d" && pwd)"; cd "$R" || exit 1
N=$(python -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8'))['frames'])" "$W/public/props.json") || exit 1
mkdir -p "$W/_parts"; : > "$W/_parts.txt"; i=1; a=0
while [ $a -lt $N ]; do b=$((a+STEP-1)); [ $b -ge $N ] && b=$((N-1))
  [ -s "$W/_parts/p$i.mp4" ] || npx remotion render src/motion-index.ts Motion "$W/_parts/p$i.mp4" --frames=$a-$b --public-dir="$W/public" --props="$W/public/props.json" --concurrency=2 --crf=18 --log=error 2>&1 | tail -2
  [ -s "$W/_parts/p$i.mp4" ] || { echo "p$i の書き出しに失敗"; exit 1; }
  echo "file '_parts/p$i.mp4'" >> "$W/_parts.txt"; echo "p$i $a-$b $(date +%H:%M:%S)"; i=$((i+1)); a=$((b+1)); done
cd "$W" && ffmpeg -v error -y -f concat -safe 0 -i _parts.txt -an -c copy _video_only.mp4 || exit 1
if [ -s public/bgm.mp3 ]; then
  ffmpeg -v error -y -i _video_only.mp4 -i public/voice.wav -stream_loop -1 -i public/bgm.mp3 -filter_complex "[2:a]volume=0.10[b];[1:a][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -shortest "$OUT"
else
  ffmpeg -v error -y -i _video_only.mp4 -i public/voice.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "$OUT"
fi
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"

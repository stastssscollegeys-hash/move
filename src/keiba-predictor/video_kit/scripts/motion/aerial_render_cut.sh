#!/bin/bash
# 3D のパターンC「写実の空撮カット」を1カット書き出し、動きのぶれを重ねる（2026-12-30）
#   SIM_DIR=<作業フォルダ> bash aerial_render_cut.sh <カット番号> [sub=6]
# SIM_DIR/public（素材と sim_A.json）・SIM_DIR/cuts/c<番号>.json を読み、SIM_DIR/out/c<番号>.mp4 を作る。
# 重ねるのはコマ 0〜sub-1・sub〜2sub-1 … の組（Aerial.tsx の文字はこの組のあいだ同じ時刻で描く。組がずれると数字がにじむ）
# cuts の sub と同じ数を渡す（30×sub コマ/秒で書き出し、sub コマずつ重ねて30コマ/秒にする）。sub=6 で6秒のカットが約4分半。
W="$(cd "${SIM_DIR:?SIM_DIR を指定}" && (pwd -W 2>/dev/null || pwd))"; i=$1; sub=${2:-6}
cd "$(dirname "$0")/../../templates/race2d" || exit 1; mkdir -p "$W/out"
npx remotion render src/aerial-index.ts Aerial "$W/out/_c$i.mp4" --public-dir="$W/public" --props="$W/cuts/c$i.json" --gl=angle --concurrency=1 --crf=14 --log=error 2>&1 | tail -3
ffmpeg -v error -y -i "$W/out/_c$i.mp4" -vf "tmix=frames=$sub,select='not(mod(n-$((sub-1))\,$sub))',setpts=N/30/TB" -r 30 -c:v libx264 -crf 17 -pix_fmt yuv420p "$W/out/c$i.mp4" && rm "$W/out/_c$i.mp4" && ffprobe -v error -show_entries format=duration -of csv=p=0 "$W/out/c$i.mp4"

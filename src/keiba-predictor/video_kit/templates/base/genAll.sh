#!/bin/bash
# 残りの画像を順に作る（できているものは飛ばす）。 bash genAll.sh K06 K05 …
D="C:/Users/User/Desktop/競馬予想レポート/20261213/long_kb"; cd /c/Users/User/dev/move
C=.claude/skills/chatgpt-image-devtools-ss/scripts/cdp_chatgpt.mjs
for k in "$@"; do
  out="$D/images/$k.png"
  wh=$(ffprobe -v error -show_entries stream=width,height -of csv=p=0 "$out" 2>/dev/null); w=${wh%%,*}; h=${wh##*,}
  [ -n "$w" ] && [ "$w" -gt "$h" ] && { echo "$k skip"; continue; }
  rm -f "$out"; r=$(timeout 420 node $C batch "$D/prompts/batch_$k.json" 2>&1 | tail -1)
  wh=$(ffprobe -v error -show_entries stream=width,height -of csv=p=0 "$out" 2>/dev/null)
  echo "$(date +%H:%M) $k $wh $r"
  sleep 10
done
echo ALLDONE

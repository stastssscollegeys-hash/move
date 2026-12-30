#!/bin/bash
# 全カットを1本ずつ書き出す（メモリ節約）。出来ているものは飛ばす。コードを直したら clips の該当を消してから
W="${SIM_DIR:?作業フォルダを SIM_DIR に入れてください}"; mkdir -p "$W/stills" "$W/clips" "$W/data"
cd /c/Users/User/dev/move/src/keiba-predictor/video_kit/templates/race2d || exit 1
for s in ${@:-sky gate lead mid rail topA topB close goalA goalB}; do [ -s "$W/clips/$s.mp4" ] && continue
echo "{\"shot\":\"$s\"}" > "$W/data/p_$s.json"; a=$(date +%s)
npx remotion render "$W/bundle" View "$W/clips/$s.mp4" --props="$W/data/p_$s.json" --gl=angle --concurrency=1 --crf=18 --log=error --timeout=240000 2>&1 | tail -4
echo "$s $(( $(date +%s)-a ))秒 $(ls -la "$W/clips/$s.mp4" | awk '{print $5}') 空き$(df -h /c | tail -1 | awk '{print $4}')"; done
npx remotion render "$W/bundle" End "$W/clips/end.mp4" --concurrency=1 --crf=18 --log=error
for k in top goal; do echo "{\"kind\":\"$k\"}" > "$W/data/pl_$k.json"; npx remotion still "$W/bundle" Plate "$W/clips/plate_$k.png" --props="$W/data/pl_$k.json" --image-format=png --log=error; done
echo DONE

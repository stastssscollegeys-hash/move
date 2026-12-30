#!/bin/bash
# 使い方: bash stills.sh [カット:コマ ...]  （コードを変えたあとは最初に束ね直す）
W="${SIM_DIR:?作業フォルダを SIM_DIR に入れてください}"; mkdir -p "$W/stills" "$W/clips" "$W/data"
(cd /c/Users/User/dev/move/src/keiba-predictor/video_kit/templates/race2d || exit 1
rm -rf "$W/bundle"; npx remotion bundle src/views-index.ts --out-dir="$W/bundle" --public-dir="$W/public" --log=error
for q in "$@"; do s=${q%%:*}; f=${q##*:}; echo "{\"shot\":\"$s\"}" > "$W/data/p_$s.json"
npx remotion still "$W/bundle" View "$W/stills/${s}_$f.jpg" --frame=$f --props="$W/data/p_$s.json" --gl=angle --image-format=jpeg --log=error --timeout=240000 2>&1 | tail -4; done)

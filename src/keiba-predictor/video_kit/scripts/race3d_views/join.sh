#!/bin/bash
# カットをつなぐ（2画面は左右に並べて帯をかぶせる）→ BGM を小さく足す
W="${SIM_DIR:?作業フォルダを SIM_DIR に入れてください}"; BGM="${BGM:?BGM の mp3 を BGM に入れてください}"; OUT="${OUT:-3D視点.mp4}"
cd "$W/clips" || exit 1
V="-c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -r 30 -video_track_timescale 30000 -an"
for k in top goal; do ffmpeg -v error -y -i ${k}A.mp4 -i ${k}B.mp4 -i plate_$k.png -filter_complex "[0:v]pad=1920:1080:0:0[a];[a][1:v]overlay=962:0[b];[b][2:v]overlay=0:0,setsar=1,format=yuv420p" $V $k.mp4; done
L="sky gate lead mid rail top close goal end"; I=""; F=""; n=0
for s in $L; do I="$I -i $s.mp4"; F="$F[$n:v]setsar=1,format=yuv420p,fps=30[v$n];"; C="$C[v$n]"; n=$((n+1)); done
T=$(for s in $L; do ffprobe -v error -show_entries stream=duration -select_streams v -of csv=p=0 $s.mp4; done | awk '{s+=$1} END{print s}')
ffmpeg -v error -y $I -i "$BGM" -filter_complex "$F${C}concat=n=$n:v=1:a=0[v];[$n:a]atrim=0:$T,volume=0.5,afade=t=in:d=1,afade=t=out:st=$(awk "BEGIN{print $T-2.5}"):d=2.5[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 25 -preset medium -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "../$OUT"
ffprobe -v error -show_entries format=duration,size -of csv "../$OUT"
ffmpeg -v error -y -i "../$OUT" -vf "fps=1/2.5,scale=384:-1,tile=5x7" -frames:v 1 ../stills/_final.jpg
ffmpeg -hide_banner -i "../$OUT" -af volumedetect -vn -f null - 2>&1 | grep -E "mean_volume|max_volume"

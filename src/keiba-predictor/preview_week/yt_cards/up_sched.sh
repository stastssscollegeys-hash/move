#!/bin/bash
# up_sched.sh <mp4> <title.txt> <desc.txt> <thumb.jpg|""> <tags.txt|""> <YYYY/MM/DD> <HH:MM> : 動画を上げて公開予約する（広告オン）。up_private.sh と up_short.sh を合わせたもの
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; U="https://studio.youtube.com/channel/UCgNvrQOqNGFh50To1mPTU4w/videos/upload"; SP="$D"; Y="node yt_studio_cdp.mjs"
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-button, button')].filter(e=>e.offsetParent&&(e.innerText||'').trim().startsWith('作成')); if(b[0]) b[0].click(); return b.length})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{const u=[...document.querySelectorAll('tp-yt-paper-item')].filter(e=>e.offsetParent).find(e=>e.innerText.includes('動画をアップロード')); if(u) u.click(); return !!u})()" >/dev/null; sleep 3
r=$($Y eval "$U" "[!!document.querySelector('ytcp-uploads-file-picker'), !!document.querySelector('#title-textarea')].join()"); [ "$r" = '"true,false"' ] || { echo "画面が違う $r"; exit 1; }
$Y files "$U" "ytcp-uploads-file-picker input[type=file]" "$1" >/dev/null; sleep 12
$Y type "$U" "#title-textarea #textbox" "$2" | cut -c1-70; $Y type "$U" "#description-textarea #textbox" "$3" >/dev/null
$Y eval "$U" "(()=>{const k=document.querySelector('[name=VIDEO_MADE_FOR_KIDS_NOT_MFK]'); k.click(); return 1})()" >/dev/null
if [ -n "$4" ]; then $Y files "$U" "ytcp-uploads-dialog #file-loader" "$4" >/dev/null; sleep 4; fi
if [ -n "$5" ]; then $Y eval "$U" "(()=>{const b=document.querySelector('ytcp-uploads-dialog #toggle-button'); b.click(); return 1})()" >/dev/null; sleep 2; $Y tags "$U" "$5" | cut -c1-80; fi
$Y eval "$U" "[!!document.querySelector('ytcp-uploads-dialog ytcp-thumbnail-uploader img, ytcp-uploads-dialog #still-picker img'), document.querySelectorAll('ytcp-uploads-dialog ytcp-chip').length].join()"
$Y eval "$U" "(()=>{document.querySelector('#next-button').click(); return 1})()" >/dev/null; sleep 4
# 収益化: ショートは「オフ」、長い動画は「選択」と出ている欄を開いて「オン」→完了
$Y eval "$U" "(()=>{const d=document.querySelector('ytcp-uploads-dialog'); const e=[...d.querySelectorAll('div, span')].filter(x=>x.offsetParent&&['オフ','選択'].includes(x.innerText.trim())); if(e.length) e[e.length-1].click(); return e.length})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{const r=[...document.querySelectorAll('tp-yt-paper-radio-button, [role=radio]')].filter(x=>x.offsetParent&&x.innerText.trim()==='オン'); if(r[0]) r[0].click(); return r.length})()" >/dev/null; sleep 1
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-button, button')].filter(x=>x.offsetParent&&x.innerText.trim()==='完了'); if(b.length) b[b.length-1].click(); return b.length})()" >/dev/null; sleep 3
PV="[...document.querySelectorAll('ytcp-uploads-dialog tp-yt-paper-radio-button')].filter(r=>r.offsetParent&&['PRIVATE','UNLISTED','PUBLIC'].includes(r.getAttribute('name')))"
for k in 1 2 3 4 5 6; do
  s=$($Y eval "$U" "(()=>{if($PV.length) return 'vis'; const d=document.querySelector('ytcp-uploads-dialog'); const c=[...d.querySelectorAll('[role=checkbox]')].filter(x=>x.offsetParent&&(x.innerText||x.getAttribute('aria-label')||'').includes('上記のいずれも含まない')); if(c.length){const e=c[c.length-1]; if(e.getAttribute('aria-checked')!=='true'){e.click(); return 'chk'} const b=[...d.querySelectorAll('ytcp-button')].filter(x=>x.offsetParent&&x.innerText.trim()==='評価を送信'&&!x.hasAttribute('disabled')); if(b[0]){b[0].click(); return 'sent'}} document.querySelector('#next-button').click(); return 'next'})()"); echo -n "$s "; [ "$s" = '"vis"' ] && break; sleep 4; done; echo
$Y eval "$U" "(()=>{const s=document.querySelector('#second-container-expand-button'); s.click(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{document.querySelector('ytcp-uploads-dialog #datepicker-trigger').click(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{const a=[...document.querySelectorAll('input')].filter(i=>i.offsetParent&&/^\\d{4}\\/\\d+\\/\\d+$/.test(i.value)); a[0].id='__dt'; const b=[...document.querySelectorAll('input')].filter(i=>i.offsetParent&&/^\\d+:\\d\\d$/.test(i.value)); b[0].id='__tm'; return 1})()" >/dev/null
node "$SP/key.mjs" "$U" "#__dt" "$6" Enter >/dev/null; sleep 2; node "$SP/key.mjs" "$U" "#__tm" "$7" Enter >/dev/null; sleep 2
r=$($Y eval "$U" "[document.querySelector('#datepicker-trigger').innerText.trim(), [...document.querySelectorAll('ytcp-uploads-dialog input')].filter(i=>i.offsetParent).map(i=>i.value).join(), document.querySelector('ytcp-uploads-dialog #done-button').innerText.trim()].join('|')"); echo "$r"
[ "$r" = "\"$6|$7|スケジュールを設定\"" ] || { echo "日時が入っていない→止める"; exit 1; }
for k in $(seq 1 90); do p=$($Y eval "$U" "(document.querySelector('ytcp-uploads-dialog .progress-label')||{innerText:''}).innerText.trim()"); echo "$p" | grep -q "アップロード中" || break; sleep 10; done; echo "$p"
$Y eval "$U" "(document.querySelector('ytcp-uploads-dialog .video-url-fadeable a')||{href:''}).href"
$Y eval "$U" "(()=>{document.querySelector('ytcp-uploads-dialog #done-button').click(); return 1})()" >/dev/null; sleep 6
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-prechecks-warning-dialog ytcp-button, ytcp-prechecks-warning-dialog button')].filter(x=>x.offsetParent&&x.innerText.trim()==='OK'); if(b[0]) b[0].click(); return b.length})()" >/dev/null; sleep 6
$Y eval "$U" "[...document.querySelectorAll('ytcp-video-share-dialog')].filter(e=>e.offsetParent).map(e=>e.innerText.replace(/\\n+/g,' | ').slice(0,60)+' … '+(e.innerText.match(/https:\\S+/)||[''])[0]).join()"
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-video-share-dialog ytcp-button')].filter(x=>x.offsetParent&&(x.innerText||'').trim()==='閉じる'); b[0]&&b[0].click(); return b.length})()" >/dev/null; sleep 3

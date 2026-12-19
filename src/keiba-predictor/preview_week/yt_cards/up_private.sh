#!/bin/bash
# up_private.sh <mp4(Windowsパス)> <title.txt> <desc.txt> [thumb.jpg] [tags.txt] : 動画を上げて「非公開」で保存する（広告オン）。公開の予約はしない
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
$Y eval "$U" "(()=>{const r=$PV.find(r=>r.getAttribute('name')==='PRIVATE'); r.click(); return 1})()" >/dev/null; sleep 2
r=$($Y eval "$U" "[$PV.map(r=>r.getAttribute('name')+':'+r.getAttribute('aria-checked')).join(','), document.querySelector('ytcp-uploads-dialog #done-button').innerText.trim()].join('|')"); echo "$r"
[ "$r" = '"PRIVATE:true,UNLISTED:false,PUBLIC:false|保存"' ] || { echo "非公開になっていない→止める"; exit 1; }
for k in $(seq 1 60); do p=$($Y eval "$U" "(document.querySelector('ytcp-uploads-dialog .progress-label')||{innerText:''}).innerText.trim()"); echo "$p" | grep -q "アップロード中" || break; sleep 10; done; echo "$p"
$Y eval "$U" "(document.querySelector('ytcp-uploads-dialog .video-url-fadeable a')||{href:''}).href"
$Y eval "$U" "(()=>{document.querySelector('ytcp-uploads-dialog #done-button').click(); return 1})()" >/dev/null; sleep 7
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-dialog ytcp-button, ytcp-video-share-dialog ytcp-button')].filter(x=>x.offsetParent&&(x.innerText||'').trim()==='閉じる'); b[0]&&b[0].click(); return !!document.querySelector('ytcp-uploads-dialog[opened], ytcp-uploads-dialog tp-yt-paper-dialog:not([aria-hidden])')})()"

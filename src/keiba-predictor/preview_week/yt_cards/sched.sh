#!/bin/bash
# sched.sh <videoId> <YYYY/MM/DD> <HH:MM> : 非公開で保存してある動画を公開予約にする（編集画面→公開設定→スケジュールを設定→日時→完了→保存）。開いたタブは閉じる
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
id=$($Y open "$U" | python -c "import json,sys; print(json.load(sys.stdin)['id'])"); sleep 12
$Y eval "$U" "(()=>{const v=document.querySelector('ytcp-video-metadata-visibility'); (v.querySelector('#select-button, ytcp-icon-button, [role=button]')||v).click(); return 1})()" >/dev/null; sleep 3
$Y eval "$U" "(()=>{const s=[...document.querySelectorAll('#second-container-expand-button')].filter(x=>x.offsetParent); s[0].click(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{[...document.querySelectorAll('#datepicker-trigger')].filter(x=>x.offsetParent)[0].click(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{const a=[...document.querySelectorAll('input')].filter(i=>i.offsetParent&&/^\\d{4}\\/\\d+\\/\\d+$/.test(i.value)); a[0].id='__dt'; const b=[...document.querySelectorAll('input')].filter(i=>i.offsetParent&&/^\\d+:\\d\\d$/.test(i.value)); b[0].id='__tm'; return 1})()" >/dev/null
node "$D/key.mjs" "$U" "#__dt" "$2" Enter >/dev/null; sleep 2; node "$D/key.mjs" "$U" "#__tm" "$3" Enter >/dev/null; sleep 2
r=$($Y eval "$U" "[[...document.querySelectorAll('#datepicker-trigger')].filter(x=>x.offsetParent)[0].innerText.trim(), document.querySelector('#__tm').value, [...document.querySelectorAll('ytcp-button#save-button')].filter(b=>b.offsetParent)[0].innerText.trim()].join('|')"); echo "$r"
[ "$r" = "\"$2|$3|完了\"" ] || { echo "日時が入っていない→止める"; exit 1; }
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-button#save-button')].filter(b=>b.offsetParent&&b.innerText.trim()==='完了'); b[0].click(); return b.length})()" >/dev/null; sleep 3
$Y eval "$U" "(()=>{const b=document.querySelector('ytcp-button#save'); const d=b.hasAttribute('disabled'); if(!d) b.click(); return 'save disabled:'+d})()"; sleep 8
$Y eval "$U" "[...document.querySelectorAll('ytcp-dialog, ytcp-video-share-dialog, ytcp-prechecks-warning-dialog')].filter(e=>e.offsetParent).map(e=>e.tagName+':'+e.innerText.replace(/\\n+/g,' | ').slice(0,120)).join(' ## ')"
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-video-share-dialog ytcp-button, ytcp-prechecks-warning-dialog ytcp-button')].filter(x=>x.offsetParent&&['閉じる','OK'].includes((x.innerText||'').trim())); if(b[0]) b[0].click(); return b.length})()" >/dev/null; sleep 3
$Y eval "$U" "(document.querySelector('ytcp-video-metadata-visibility')||{innerText:''}).innerText.replace(/\\n+/g,' / ').slice(0,80)"
curl -s "http://localhost:9222/json/close/$id" >/dev/null

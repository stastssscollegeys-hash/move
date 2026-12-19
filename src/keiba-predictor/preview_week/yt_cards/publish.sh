#!/bin/bash
# publish.sh <videoId> [force] : 非公開の動画を「公開」に切り替える（編集画面→公開設定→公開→完了→保存）。force＝広告のチェック中でも待たずに公開する。タブは呼び出し側で閉じる
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
id=$($Y open "$U" | python -c "import json,sys; print(json.load(sys.stdin)['id'])"); sleep 10
$Y eval "$U" "(()=>{const v=document.querySelector('ytcp-video-metadata-visibility'); (v.querySelector('#select-button, ytcp-icon-button, [role=button]')||v).click(); return 1})()" >/dev/null; sleep 3
R="[...document.querySelectorAll('tp-yt-paper-radio-button')].filter(r=>r.offsetParent&&['PRIVATE','UNLISTED','PUBLIC'].includes(r.getAttribute('name')))"
$Y eval "$U" "(()=>{$R.find(r=>r.getAttribute('name')==='PUBLIC').click(); return 1})()" >/dev/null; sleep 2
r=$($Y eval "$U" "$R.map(r=>r.getAttribute('name')+':'+r.getAttribute('aria-checked')).join(',')"); echo "$r"
[ "$r" = '"PRIVATE:false,UNLISTED:false,PUBLIC:true"' ] || { echo "公開が選べていない→止める"; exit 1; }
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-button#save-button')].filter(b=>b.offsetParent&&b.innerText.trim()==='完了'); b[0].click(); return b.length})()" >/dev/null; sleep 3
$Y eval "$U" "(()=>{const b=document.querySelector('ytcp-button#save'); const d=b.hasAttribute('disabled'); if(!d) b.click(); return 'save disabled:'+d+' '+b.innerText.trim()})()"; sleep 8
$Y eval "$U" "[...document.querySelectorAll('ytcp-dialog, ytcp-video-share-dialog, ytcp-prechecks-warning-dialog')].filter(e=>e.offsetParent).map(e=>e.tagName+':'+e.innerText.replace(/\\n+/g,' | ').slice(0,200)).join(' ## ')"
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-prechecks-warning-dialog ytcp-button, ytcp-dialog ytcp-button, ytcp-video-share-dialog ytcp-button')].filter(x=>x.offsetParent&&['公開','閉じる','OK'].includes((x.innerText||'').trim())); return b.map(x=>x.innerText.trim()).join()})()"
if [ "$2" = "force" ]; then $Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-prechecks-warning-dialog ytcp-button')].filter(x=>x.offsetParent&&(x.innerText||'').trim()==='公開'); if(b[0]) b[0].click(); return 'チェックを待たずに公開:'+b.length})()"; sleep 8; fi
$Y eval "$U" "(document.querySelector('ytcp-video-metadata-visibility')||{innerText:''}).innerText.replace(/\\n+/g,' / ').slice(0,80)"
echo "$id" > /tmp/_pubtab

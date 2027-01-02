#!/bin/bash
# private.sh <videoId> : 公開中の動画を「非公開」に切り替える（publish.sh の写し・2026-12-25）
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
id=$($Y open "$U" | python -c "import json,sys; print(json.load(sys.stdin)['id'])"); sleep 10
$Y eval "$U" "(()=>{const v=document.querySelector('ytcp-video-metadata-visibility'); (v.querySelector('#select-button, ytcp-icon-button, [role=button]')||v).click(); return 1})()" >/dev/null; sleep 3
R="[...document.querySelectorAll('tp-yt-paper-radio-button')].filter(r=>r.offsetParent&&['PRIVATE','UNLISTED','PUBLIC'].includes(r.getAttribute('name')))"
$Y eval "$U" "(()=>{$R.find(r=>r.getAttribute('name')==='PRIVATE').click(); return 1})()" >/dev/null; sleep 2
r=$($Y eval "$U" "$R.map(r=>r.getAttribute('name')+':'+r.getAttribute('aria-checked')).join(',')"); echo "$r"
[ "$r" = '"PRIVATE:true,UNLISTED:false,PUBLIC:false"' ] || { echo "非公開が選べていない→止める"; exit 1; }
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-button#save-button')].filter(b=>b.offsetParent&&b.innerText.trim()==='完了'); b[0].click(); return b.length})()" >/dev/null; sleep 3
$Y eval "$U" "(()=>{const b=document.querySelector('ytcp-button#save'); const d=b.hasAttribute('disabled'); if(!d) b.click(); return 'save disabled:'+d+' '+b.innerText.trim()})()"; sleep 8
$Y eval "$U" "[...document.querySelectorAll('ytcp-dialog, ytcp-video-share-dialog, ytcp-prechecks-warning-dialog')].filter(e=>e.offsetParent).map(e=>e.tagName+':'+e.innerText.replace(/\\n+/g,' | ').slice(0,200)).join(' ## ')"
$Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-prechecks-warning-dialog ytcp-button, ytcp-dialog ytcp-button, ytcp-video-share-dialog ytcp-button')].filter(x=>x.offsetParent&&['公開','閉じる','OK'].includes((x.innerText||'').trim())); return b.map(x=>x.innerText.trim()).join()})()"
if [ "$2" = "force" ]; then $Y eval "$U" "(()=>{const b=[...document.querySelectorAll('ytcp-prechecks-warning-dialog ytcp-button')].filter(x=>x.offsetParent&&(x.innerText||'').trim()==='公開'); if(b[0]) b[0].click(); return 'チェックを待たずに公開:'+b.length})()"; sleep 8; fi
$Y eval "$U" "(document.querySelector('ytcp-video-metadata-visibility')||{innerText:''}).innerText.replace(/\\n+/g,' / ').slice(0,80)"
echo "$id" > /tmp/_pubtab

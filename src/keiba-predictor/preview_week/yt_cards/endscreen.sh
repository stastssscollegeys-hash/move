#!/bin/bash
# endscreen.sh <動画ID> <開始 mm:ss:ff> <参照先ID> <題名の一部> [skiptemplate] : 終了画面＝動画1本（特定の動画）＋チャンネル登録。最後の締めの場面だけ
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"; SP="$D"
M="document.querySelector('ytve-endscreen-modal')"
st(){ $Y eval "$U" "(()=>{document.querySelectorAll('#__es').forEach(e=>e.removeAttribute('id')); const a=[...$M.querySelectorAll('input')].filter(i=>i.offsetParent&&i.getAttribute('aria-label')==='分 : 秒 : フレーム'); a[0].id='__es'; return a.length})()" >/dev/null; node "$SP/key.mjs" "$U" "#__es" "$2" Enter >/dev/null; sleep 1; $Y eval "$U" "(()=>{document.activeElement.blur(); return 1})()" >/dev/null; sleep 1; }
sel(){ $Y eval "$U" "(()=>{const r=[...$M.querySelectorAll('ytve-endscreen-row')][$1]; r.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); r.dispatchEvent(new MouseEvent('mouseup',{bubbles:true})); r.click(); return 1})()" >/dev/null; sleep 2; }
if [ "$5" != "skiptemplate" ]; then
$Y open "$U" >/dev/null; sleep 9; $Y eval "$U" "(()=>{document.querySelector('#endscreen-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null; sleep 7
r=$($Y eval "$U" "$M.querySelectorAll('ytve-endscreen-row').length"); [ "$r" = "0" ] || { echo "すでに要素がある $r"; exit 1; }
$Y eval "$U" "(()=>{$M.querySelector('ytve-endscreen-template-picker .card').click(); return 1})()" >/dev/null; sleep 4
sel 0; st x "$2"
fi
sel 1; st x "$2"
$Y eval "$U" "(()=>{$M.querySelector('tp-yt-paper-radio-button[name=VIDEO_TYPE_FIXED]').click(); return 1})()" >/dev/null; sleep 4
r=$($Y eval "$U" "(()=>{const a=[...document.querySelectorAll('ytcp-video-pick-dialog')]; a.forEach(e=>e.removeAttribute('data-cur')); const v=a.filter(e=>e.querySelector('#search-any').offsetParent); if(v.length!==1) return 'vis'+v.length; v[0].setAttribute('data-cur','1'); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "選択画面が開いていない $r"; exit 1; }
node "$SP/key.mjs" "$U" "ytcp-video-pick-dialog[data-cur] #search-any" "https://www.youtube.com/watch?v=$3" Enter >/dev/null; sleep 7
r=$($Y eval "$U" "(()=>{const d=document.querySelector('ytcp-video-pick-dialog[data-cur]'); const c=[...d.querySelectorAll('ytcp-entity-card')].filter(x=>x.innerHTML.includes('$3')); if(c.length!==1) return 'cand'+c.length; if(!c[0].innerText.includes('$4')) return 'title?'; c[0].querySelector('#content').click(); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "候補が1つに決まらない $r"; exit 1; }
sleep 4
$Y eval "$U" "[...$M.querySelectorAll('ytve-endscreen-row')].map(r=>r.innerText.replace(/\\n+/g,' ').slice(0,34)+'〔左端'+Math.round(r.getBoundingClientRect().left)+'〕').join(' | ')+' 保存可:'+($M.querySelector('#save-button').getAttribute('aria-disabled')!=='true')"

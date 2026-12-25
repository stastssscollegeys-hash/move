#!/bin/bash
# es_swap.sh <動画ID> <今の左の題名の一部> <新しい左の動画ID> <新しい題名の一部> : すでにある終了画面の「特定の動画」だけを別の動画に差し替える（時刻・ほかの要素はそのまま）
# 2026-12-25 追加。過去のヒット動画から新しい動画へ送り直すときに使う。保存 → 開き直して確認 → 自分のタブを閉じる
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"; SP="$D"; M="document.querySelector('ytve-endscreen-modal')"
ROWS="[...$M.querySelectorAll('ytve-endscreen-row')].map(r=>r.innerText.replace(/\\n+/g,' ').slice(0,40)).join(' | ')+' || '+[...$M.querySelectorAll('input')].filter(i=>i.offsetParent&&i.getAttribute('aria-label')==='分 : 秒 : フレーム').map(i=>i.value).join('–')"
closetab(){ curl -s -m 8 http://localhost:9222/json | python -c "
import sys,json,urllib.request
for t in json.load(sys.stdin):
    if t['type']=='page' and '/video/$1/' in t['url']: urllib.request.urlopen('http://localhost:9222/json/close/'+t['id'],timeout=5).read()"; }
closetab "$1"; $Y open "$U" >/dev/null 2>&1; sleep 12
$Y eval "$U" "(()=>{document.querySelector('#endscreen-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null 2>&1; sleep 8
echo "前: $($Y eval "$U" "$ROWS" 2>/dev/null)"
r=$($Y eval "$U" "(()=>{const a=[...$M.querySelectorAll('ytve-endscreen-row')]; const i=a.findIndex(x=>x.innerText.includes('$2')); if(i<0) return 'norow'; const r=a[i]; r.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); r.dispatchEvent(new MouseEvent('mouseup',{bubbles:true})); r.click(); return 'ok'})()" 2>/dev/null); [ "$r" = '"ok"' ] || { echo "今の左の動画が見つからない $r"; closetab "$1"; exit 1; }
sleep 3
$Y eval "$U" "(()=>{$M.querySelector('tp-yt-paper-radio-button[name=VIDEO_TYPE_FIXED]').click(); return 1})()" >/dev/null 2>&1; sleep 4
r=$($Y eval "$U" "(()=>{const a=[...document.querySelectorAll('ytcp-video-pick-dialog')]; a.forEach(e=>e.removeAttribute('data-cur')); const v=a.filter(e=>e.querySelector('#search-any').offsetParent); if(v.length!==1) return 'vis'+v.length; v[0].setAttribute('data-cur','1'); return 'ok'})()" 2>/dev/null); [ "$r" = '"ok"' ] || { echo "選択画面が開いていない $r"; closetab "$1"; exit 1; }
node "$SP/key.mjs" "$U" "ytcp-video-pick-dialog[data-cur] #search-any" "https://www.youtube.com/watch?v=$3" Enter >/dev/null 2>&1; sleep 7
r=$($Y eval "$U" "(()=>{const d=document.querySelector('ytcp-video-pick-dialog[data-cur]'); const c=[...d.querySelectorAll('ytcp-entity-card')].filter(x=>x.innerHTML.includes('$3')); if(c.length!==1) return 'cand'+c.length; if(!c[0].innerText.includes('$4')) return 'title?'; c[0].querySelector('#content').click(); return 'ok'})()" 2>/dev/null); [ "$r" = '"ok"' ] || { echo "候補が1つに決まらない $r"; closetab "$1"; exit 1; }
sleep 4
r=$($Y eval "$U" "$ROWS" 2>/dev/null); echo "差し替え後（保存前）: $r"
echo "$r" | grep -q "$4" || { echo "差し替わっていない→保存しない"; closetab "$1"; exit 1; }
$Y eval "$U" "(()=>{const s=$M.querySelector('#save-button'); const d=s.getAttribute('aria-disabled'); if(d!=='true') s.click(); return 'disabled:'+d})()" 2>/dev/null; sleep 8
closetab "$1"; $Y open "$U" >/dev/null 2>&1; sleep 12
$Y eval "$U" "(()=>{document.querySelector('#endscreen-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null 2>&1; sleep 8
echo "保存後: $($Y eval "$U" "$ROWS" 2>/dev/null)"
closetab "$1"

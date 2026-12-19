#!/bin/bash
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
$Y eval "$U" "(()=>{const s=document.querySelector('ytve-info-cards-modal #save-button'); const d=s.getAttribute('aria-disabled'); if(d!=='true') s.click(); return 'disabled:'+d})()"; sleep 7
$Y open "$U" >/dev/null; sleep 9; $Y eval "$U" "(()=>{document.querySelector('#info-cards-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null; sleep 6
$Y eval "$U" "'$1 保存後 '+[...document.querySelectorAll('ytve-info-cards-modal input')].filter(i=>i.offsetParent&&(i.getAttribute('aria-label')||'').startsWith('ティーザーの開始時間')).map(i=>i.getAttribute('aria-label').replace('ティーザーの開始時間: ','').replace(' 0 個のフレーム','')).join(' , ')"

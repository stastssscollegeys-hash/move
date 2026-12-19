#!/bin/bash
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
$Y eval "$U" "(()=>{const s=document.querySelector('ytve-endscreen-modal #save-button'); const d=s.getAttribute('aria-disabled'); if(d!=='true') s.click(); return 'disabled:'+d})()" >/dev/null; sleep 7
$Y open "$U" >/dev/null; sleep 9; $Y eval "$U" "(()=>{document.querySelector('#endscreen-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null; sleep 7
$Y eval "$U" "'$1 保存後 '+[...document.querySelectorAll('ytve-endscreen-modal ytve-endscreen-row')].map(r=>r.innerText.replace(/\\n+/g,' ').slice(0,30)+'〔左端'+Math.round(r.getBoundingClientRect().left)+'〕').join(' | ')"

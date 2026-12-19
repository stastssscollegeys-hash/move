#!/bin/bash
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"
$Y open "$U" >/dev/null; sleep 9; $Y eval "$U" "(()=>{document.querySelector('#info-cards-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null; sleep 6
$Y eval "$U" "'既存のカード '+[...document.querySelectorAll('ytve-info-cards-modal input')].filter(i=>i.offsetParent&&(i.getAttribute('aria-label')||'').startsWith('ティーザーの開始時間')).length"

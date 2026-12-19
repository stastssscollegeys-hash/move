#!/bin/bash
# ショートの「関連動画」に本編を付ける: yt_related.sh <本編ID> <ショートID> …
# 🔴 URLに ?c=<チャンネルID> が要る（無いと編集者本人のアカウントで開き、「自分の動画」が空になる・2026-12-16）
cd /c/Users/User/dev/move/src/keiba-predictor/preview_week; Y="node yt_studio_cdp.mjs"; C=UCgNvrQOqNGFh50To1mPTU4w; L=$1; shift
for V in "$@"; do U="https://studio.youtube.com/video/$V/edit?c=$C"
$Y eval "$U" "1" | grep -q "no tab" && { $Y open "$U" >/dev/null; sleep 10; }
$Y eval "$U" "(async()=>{const w=ms=>new Promise(r=>setTimeout(r,ms)); const q=()=>[...document.querySelectorAll('ytcp-video-pick-dialog ytcp-entity-card')].find(c=>c.outerHTML.includes('/$L/')); if(!q()) document.querySelector('#linked-video-editor-link').click(); for(let i=0;i<10&&!q();i++) await w(1000); const c=q(); if(!c) return 'STOP 本編が一覧に無い'; (c.querySelector('#content')||c).click(); await w(2500); const rel=document.querySelector('#linked-video-editor-link').innerText.replace(/\s+/g,' '); const s=[...document.querySelectorAll('ytcp-button#save, #save')].find(e=>e.offsetParent&&/保存/.test(e.innerText)); if(s.getAttribute('aria-disabled')==='true') return 'STOP 保存できない '+rel; s.click(); await w(5000); return JSON.stringify({id:'$V',rel,saved:s.getAttribute('aria-disabled')})})()"
done
echo "--- 開き直して確認"
for V in "$@"; do U="https://studio.youtube.com/video/$V/edit?c=$C"; $Y eval "$U" "setTimeout(()=>location.reload(),200);1" >/dev/null; done; sleep 12
for V in "$@"; do U="https://studio.youtube.com/video/$V/edit?c=$C"; $Y eval "$U" "(async()=>{for(let i=0;i<10&&!document.querySelector('#linked-video-editor-link');i++) await new Promise(r=>setTimeout(r,1000)); await new Promise(r=>setTimeout(r,1500)); return '$V '+document.querySelector('#linked-video-editor-link').innerText.replace(/\s+/g,' ')+' ／ '+document.querySelector('ytcp-video-metadata-visibility').innerText.replace(/\s+/g,' ')})()"; done

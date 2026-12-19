#!/bin/bash
# addcard.sh <編集中の動画ID> <参照先ID> <題名の一部> <mm:ss:00> : カードの編集画面が開いている状態で動画カードを1枚足す（ティーザー文は既定＝動画の題名）
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"; SP="$D"
TI="[...document.querySelectorAll('ytve-info-cards-modal input')].filter(i=>i.offsetParent&&(i.getAttribute('aria-label')||'').startsWith('ティーザーの開始時間'))"
n0=$($Y eval "$U" "$TI.length")
$Y eval "$U" "(()=>{const m=document.querySelector('ytve-info-cards-modal'); const o=[...m.querySelectorAll('.info-card-type-option-container')].filter(x=>x.offsetParent).find(x=>x.innerText.trim()==='動画'); if(o){o.querySelector('ytcp-icon-button').click(); return 'opt'} m.querySelector('#add-card-button').click(); return 'btn'})()" >/dev/null; sleep 3
$Y eval "$U" "(()=>{const i=[...document.querySelectorAll('tp-yt-paper-item, [role=menuitem], [role=option]')].filter(x=>x.offsetParent&&x.innerText.trim()==='動画'); if(i[0]) i[0].click(); return 'menu'+i.length})()" >/dev/null; sleep 4
r=$($Y eval "$U" "(()=>{const a=[...document.querySelectorAll('ytcp-video-pick-dialog')]; a.forEach(e=>e.removeAttribute('data-cur')); const v=a.filter(e=>e.querySelector('#search-any').offsetParent); if(v.length!==1) return 'vis'+v.length; v[0].setAttribute('data-cur','1'); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "選択画面が開いていない $r"; exit 1; }
node "$SP/key.mjs" "$U" "ytcp-video-pick-dialog[data-cur] #search-any" "https://www.youtube.com/watch?v=$2" Enter >/dev/null; sleep 7
r=$($Y eval "$U" "(()=>{const d=document.querySelector('ytcp-video-pick-dialog[data-cur]'); const c=[...d.querySelectorAll('ytcp-entity-card')].filter(x=>x.innerHTML.includes('$2')); if(c.length!==1) return 'cand'+c.length+':'+d.querySelectorAll('ytcp-entity-card').length; if(!c[0].innerText.includes('$3')) return 'title?'+c[0].innerText.slice(0,30); c[0].querySelector('#content').click(); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "候補が1つに決まらない $r"; exit 1; }
sleep 4
r=$($Y eval "$U" "(()=>{document.querySelectorAll('#__ct').forEach(e=>e.removeAttribute('id')); const t=$TI; const z=t.filter(i=>i.getAttribute('aria-label').includes(': 0 分 0 秒 0 個')); if(t.length!==$n0+1||z.length!==1) return 'rows'+t.length+' zero'+z.length; z[0].id='__ct'; return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "新しいカードの行が決まらない $r"; exit 1; }
node "$SP/key.mjs" "$U" "#__ct" "$4" Enter >/dev/null; sleep 1; $Y eval "$U" "(()=>{document.activeElement.blur(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{const m=document.querySelector('ytve-info-cards-modal'); return $TI.map(i=>i.getAttribute('aria-label').replace('ティーザーの開始時間: ','').replace(' 0 個のフレーム','')).join(' , ')+' | 開いている行: '+((m.innerText.match(/動画: [^\\n]{0,24}/)||['?'])[0])})()"

#!/bin/bash
# es_rule.sh <動画ID> <取り込み元ID> <取り込み元の検索語> <左の動画ID> <左の検索語> : 終了画面を決まりの形（左＝指定の動画／真ん中＝登録／右＝最新のアップロード・最後の20秒）で付ける。
# 決まりどおりの終了画面が入っている動画から「動画からインポート」→ 左の動画だけ差し替え → 保存 → 開き直して確認。すでに要素がある動画は触らずに止まる
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/.."; Y="node yt_studio_cdp.mjs"; U="https://studio.youtube.com/video/$1/edit"; SP="$D"; M="document.querySelector('ytve-endscreen-modal')"
pick(){ r=$($Y eval "$U" "(()=>{const a=[...document.querySelectorAll('ytcp-video-pick-dialog')]; a.forEach(e=>e.removeAttribute('data-cur')); const v=a.filter(e=>e.querySelector('#search-yours').offsetParent); if(v.length!==1) return 'vis'+v.length; v[0].setAttribute('data-cur','1'); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "選択画面が開いていない $r"; exit 1; }
  node "$SP/key.mjs" "$U" "ytcp-video-pick-dialog[data-cur] #search-yours" "$2" Enter >/dev/null; sleep 6
  r=$($Y eval "$U" "(()=>{const d=document.querySelector('ytcp-video-pick-dialog[data-cur]'); const c=[...d.querySelectorAll('ytcp-entity-card')].filter(x=>x.offsetParent&&x.innerHTML.includes('$1')); if(c.length!==1) return 'cand'+c.length; c[0].querySelector('#content').click(); return 'ok'})()"); [ "$r" = '"ok"' ] || { echo "候補が1つに決まらない $1 $r"; exit 1; }; sleep 6; }
$Y open "$U?c=UCgNvrQOqNGFh50To1mPTU4w" >/dev/null; sleep 10; $Y eval "$U" "(()=>{document.querySelector('#endscreen-editor-link ytcp-dropdown-trigger').click(); return 1})()" >/dev/null; sleep 7
r=$($Y eval "$U" "$M.querySelectorAll('ytve-endscreen-row').length"); [ "$r" = "0" ] || { echo "すでに要素がある $r"; exit 1; }
$Y eval "$U" "(()=>{const b=[...$M.querySelectorAll('ytcp-button')].find(x=>x.innerText.trim()==='動画からインポート'); b.click(); return 1})()" >/dev/null; sleep 5
pick "$2" "$3"
r=$($Y eval "$U" "[...$M.querySelectorAll('ytve-endscreen-row')].map(r=>r.innerText.replace(/\\n+/g,' ').slice(0,12)).join('|')"); echo "取り込み後 $r"
echo "$r" | grep -q '^"動画: .*|動画: 最新のアップロー|チャンネル登録' || { echo "取り込んだ形が決まりと違う→止める"; exit 1; }
$Y eval "$U" "(()=>{const r=[...$M.querySelectorAll('ytve-endscreen-row')][0]; r.dispatchEvent(new MouseEvent('mousedown',{bubbles:true})); r.dispatchEvent(new MouseEvent('mouseup',{bubbles:true})); r.click(); return 1})()" >/dev/null; sleep 2
$Y eval "$U" "(()=>{$M.querySelector('tp-yt-paper-radio-button[name=VIDEO_TYPE_FIXED]').click(); return 1})()" >/dev/null; sleep 4
pick "$4" "$5"
$Y eval "$U" "[...$M.querySelectorAll('ytve-endscreen-row')].map(r=>r.innerText.replace(/\\n+/g,' ').slice(0,40)).join(' | ')+' || '+[...$M.querySelectorAll('input')].filter(i=>i.offsetParent&&i.getAttribute('aria-label')==='分 : 秒 : フレーム').map(i=>i.value).join('–')"
bash "$SP/saveend.sh" "$1"
curl -s -m 8 http://localhost:9222/json | python -c "
import sys,json,urllib.request
for t in json.load(sys.stdin):
    if t['type']=='page' and '/video/$1/' in t['url']: urllib.request.urlopen('http://localhost:9222/json/close/'+t['id'],timeout=5).read()"

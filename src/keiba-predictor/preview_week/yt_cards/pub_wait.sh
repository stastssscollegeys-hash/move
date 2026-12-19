#!/bin/bash
# pub_wait.sh <videoId> [回数] : チェックが終わるまで待って公開に切り替える（90秒おき）
S="$(cd "$(dirname "$0")" && pwd)"
cl(){ curl -s http://localhost:9222/json | python -c "
import json,sys,urllib.request
T=[t for t in json.load(sys.stdin) if t['type']=='page']; L=[t for t in T if '/video/' not in t['url']]
for t in T:
    if '/video/' in t['url'] or t in L[1:]: urllib.request.urlopen('http://localhost:9222/json/close/'+t['id']).read()"; }
for k in $(seq 1 ${2:-14}); do r=$(bash "$S/publish.sh" $1 2>&1 | tail -4 | tr '\n' ' '); cl
  if echo "$r" | grep -q "チェックしています"; then echo "$(date +%H:%M) $1 まだチェック中"; sleep 90
  elif echo "$r" | grep -q "PUBLIC:true"; then echo "$(date +%H:%M) $1 公開にした"; exit 0
  else echo "$(date +%H:%M) $1 想定外: ${r:0:200}"; exit 1; fi; done; exit 2

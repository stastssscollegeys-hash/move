#!/bin/bash
# 章の画面を、各行の終わりの少し前のコマで小さく書き出して一覧（out/ks_<章>.jpg）にする
#   bash ep01/preview.sh c d     （src/if-channel で実行）
cd "$(dirname "$0")/.." || exit 1
for t in "$@"; do
  U=$(echo "$t" | tr a-z A-Z)
  rm -rf out/bundle_$t out/k_${t}_*.jpg
  npx remotion bundle src/ep01$t.tsx --out-dir out/bundle_$t --public-dir ep01/public --log=error 2>&1 | tail -3
  for fr in $(python -c "
import json
L=json.load(open('ep01/public/timeline_$t.json',encoding='utf-8'))['lines']
print(' '.join(str(max(x['start']+2,x['end']-3)) for x in L))"); do
    npx remotion still out/bundle_$t Ep01$U out/k_${t}_$fr.jpg --frame=$fr --scale=0.34 --log=error 2>&1 | tail -2
  done
  python -c "
from PIL import Image
import glob
fs=sorted(glob.glob('out/k_${t}_*.jpg'),key=lambda p:int(p.rsplit('_',1)[1][:-4]))
W,H=Image.open(fs[0]).size
sh=Image.new('RGB',(W*4,H*((len(fs)+3)//4)))
for i,f in enumerate(fs): sh.paste(Image.open(f),((i%4)*W,(i//4)*H))
sh.save('out/ks_$t.jpg',quality=80); print('$t',len(fs))"
  rm -rf out/k_${t}_*.jpg out/bundle_$t
done

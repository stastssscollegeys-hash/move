# 京都金杯 展開1「平均の流れ」を、斜め上から追う5カットに割る（2026-12-30）。python make_cuts.py [sub] → cuts/c1..c5.json
import json, os, sys
sub = int(sys.argv[1]) if len(sys.argv) > 1 else 6
here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(here, 'cuts'), exist_ok=True)
C = {1: '#ff7a59', 12: '#c9a6ff', 17: '#ff8fc0', 10: '#ffd24a', 11: '#6fd3ff', 13: '#b9f27c'}
base = dict(sim='sim_A.json', sub=sub, sun=[80, 40, 34], sunAt=80, ui=True, silk=True, label='平均の流れなら、どうなる？', note='展開の見込み（イメージ）・馬番と枠は仮です。印ではありません')
def tag(u, role, dx, dy, at): return dict(u=u, role=role, color=C[u], dx=dx, dy=dy, **{'from': at})
cuts = [
 dict(sec=6, t=[[0, 4], [6, 10]], follow=[1, 12, 17], side=22, ahead=7, h=12, fov=30, lookAhead=-1,
      tags=[tag(1, '逃げる', -170, -150, .5), tag(12, '2番手', 170, -160, 1.5), tag(17, '好位の3番手', 150, 160, 2.6)]),
 dict(sec=6, t=[[0, 28], [6, 34]], follow=[1, 12, 17, 10], side=30, ahead=5, h=18, fov=30, lookAhead=-2,
      tags=[tag(1, '自分のペースで逃げる', -160, -150, .4), tag(17, '3番手', -90, 170, 1.4), tag(10, '6番手で脚をためる', 170, 150, 2.6), tag(11, '中団の後ろ', 170, -150, 3.8)]),
 dict(sec=7, t=[[0, 60], [7, 68]], follow=[1, 10, 17], side=28, ahead=9, h=16, fov=30, lookAhead=-1,
      tags=[tag(1, 'まだ先頭', -160, -150, .4), tag(10, '外から上がっていく', -110, 170, 1.6), tag(17, '好位のまま', 170, -150, 3.0)]),
 dict(sec=8, t=[[0, 74], [8, 84]], follow=[1, 10, 13, 11], side=26, ahead=9, h=15, fov=30, lookAhead=-1,
      tags=[tag(1, '逃げてねばる', -150, -150, .4), tag(10, '好位から抜け出す', -120, 170, 1.4), tag(11, '外から差す', 160, 150, 3.0), tag(17, '伸びきれない', 170, -140, 4.6)]),
 dict(sec=7, t=[[0, 88.4], [7, 93.3]], follow=[10, 11, 1], side=19, ahead=7, h=8, fov=30, lookAhead=0,
      tags=[tag(10, '先に抜け出す', -140, 170, .4), tag(11, '外から2番手へ', 170, 150, 1.6), tag(1, 'ねばって3番手', -150, -150, 3.0)]),
]
for i, c in enumerate(cuts, 1):
    json.dump({**base, **c}, open(os.path.join(here, 'cuts', f'c{i}.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print(sum(c['sec'] for c in cuts), '秒', sum(c['sec'] for c in cuts) * 30 * sub, 'コマ')

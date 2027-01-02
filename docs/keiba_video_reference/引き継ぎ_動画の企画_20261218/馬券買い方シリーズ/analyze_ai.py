# -*- coding: utf-8 -*-
"""AIの穴を馬連の相手に入れると？／AIが1番人気を低く見たとき1番人気はどうなる？（2026-12-08）
AI＝本番の◎と同じ能力モデル exp_abl_20250701（オッズ・人気を使わない・2025-07-01より前だけで学習）。
評価＝学習に使っていない 2025-07〜2026-03。1点100円。95%の幅はレース単位のブートストラップ1,000回。
使い方: OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_ai.py
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import KP  # 予想AIの置き場＝_paths.py（KEIBA_KP で変えられる）
sys.path.insert(0, os.path.join(KP, 'scripts')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp_ana_vs_ability as E
from analyze_aibet import load_pay
OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない
df = E.load_eval('20250701'); df = df[df.race_id.str[:8] < '20260401']
pay = load_pay(); df = df[df.race_id.isin(pay.keys())]
df['s_ai'] = E.score(df, 'exp_abl_20250701', [f'exp_abl_20250701_ability_{i}.txt' for i in range(3)])
df = df[df.groupby('race_id').race_id.transform('size') >= 8]
print('columns', [c for c in df.columns if c in ('ninki', 'odds', 'tan_odds', 'umaban', 'kakutei_jyuni')])
rows = {}
def add(k, cost, ret):
    rows.setdefault(k, []).append((cost, ret))
z = lambda x: str(int(x)).zfill(2)
for rid, g in df.groupby('race_id'):
    p = pay[rid]
    g = g.copy(); g['ninki'] = g.ninki.astype(int)
    if set(g.ninki) != set(range(1, len(g) + 1)):
        continue
    g['ai_rank'] = g.s_ai.rank(ascending=False, method='first').astype(int)
    f1 = g[g.ninki == 1].iloc[0]
    um = lambda a, b: p['umaren'].get(''.join(sorted([z(a), z(b)])), 0)
    fk = lambda a: p['fukusho'].get(z(a), 0)
    for lo in (6, 8):
        ana = g[g.ninki >= lo]
        if not len(ana):
            continue
        best = ana.sort_values('s_ai', ascending=False).iloc[0]
        add(f'馬連 1番人気-AIの穴（{lo}番人気以下でAI最上位）1点', 100, um(f1.umaban, best.umaban))
        top_pop = ana.sort_values('ninki').iloc[0]
        add(f'馬連 1番人気-{lo}番人気（人気順で一番上の穴）1点', 100, um(f1.umaban, top_pop.umaban))
        add(f'馬連 1番人気-{lo}番人気以下の全部（平均）', 100 * len(ana), sum(um(f1.umaban, x) for x in ana.umaban))
        add(f'複勝 AIの穴（{lo}番人気以下でAI最上位）', 100, fk(best.umaban))
        add(f'複勝 {lo}番人気以下の全部（平均）', 100 * len(ana), sum(fk(x) for x in ana.umaban))
    # 1番人気の扱い：AIの順位別
    r = int(f1.ai_rank)
    grp = 'AIも1位' if r == 1 else ('AIは2〜3位' if r <= 3 else 'AIは4位以下（危険）')
    add(f'1番人気の複勝｜{grp}', 100, fk(f1.umaban))
    add(f'1番人気の単勝｜{grp}', 100, p['tansho'].get(z(f1.umaban), 0))
    add(f'馬連 1番人気-2番人気｜{grp}', 100, um(f1.umaban, g[g.ninki == 2].iloc[0].umaban))
    add(f'1番人気の複勝｜全体', 100, fk(f1.umaban))
    # 危険なとき：1番人気を外して2〜4番人気のボックス
    if r >= 4:
        t = [g[g.ninki == k].iloc[0].umaban for k in (2, 3, 4)]
        add('危険なとき 2〜4番人気の馬連ボックス（3点）', 300, um(t[0], t[1]) + um(t[0], t[2]) + um(t[1], t[2]))
        add('危険なとき 1〜4番人気の馬連ボックス（6点）', 600, sum(um(a, b) for i, a in enumerate([f1.umaban] + t) for b in ([f1.umaban] + t)[i + 1:]))
rng = np.random.default_rng(0); res = []
for k, v in rows.items():
    a = np.array(v, float); roi = a[:, 1].sum() / a[:, 0].sum()
    idx = rng.integers(0, len(a), size=(1000, len(a))); bs = a[idx, 1].sum(1) / a[idx, 0].sum(1)
    res.append({'買い方': k, 'レース数': len(a), '回収率': round(roi * 100, 1), '幅95': [round(np.percentile(bs, 2.5) * 100, 1), round(np.percentile(bs, 97.5) * 100, 1)],
                'レースの的中率': round(100 * (a[:, 1] > 0).mean(), 1)})
for r in sorted(res, key=lambda x: x['買い方']):
    print(f"{r['買い方']:44s} {r['レース数']:5d}R 回収{r['回収率']:6.1f}% 幅{r['幅95']} 的中{r['レースの的中率']}%")
json.dump(res, open(os.path.join(OUT, 'results_ai.json'), 'w'), ensure_ascii=False, indent=1)

# -*- coding: utf-8 -*-
"""AIの穴は当たるのか（穴を当てられるようになった5つの理由・2026-12-10）
AI＝本番の◎と同じ能力モデル exp_abl_20250701（オッズ・人気を使わない・2025-07-01より前だけで学習）。
評価＝学習に使っていない 2025-07〜2026-03（8頭以上）。穴＝6番人気以下（と8番人気以下）。
比べるもの：AIが穴の中で1位にした馬／人気順で一番上の穴／穴の平均／無作為
 3着内率・1着率・複勝と単勝の回収率（100円）、馬連 1番人気-その穴 1点の回収率
 AIの穴が3着以内に来た回数（全体・1週あたり）。95%の幅はレース単位のブートストラップ1,000回
使い方: OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_ana_ai.py
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import KP  # 予想AIの置き場＝_paths.py（KEIBA_KP で変えられる）
sys.path.insert(0, os.path.join(KP, 'scripts')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exp_ana_vs_ability as E
from analyze_aibet import load_pay
OUT = os.environ.get("OUT_DIR", os.getcwd())
df = E.load_eval('20250701'); df = df[df.race_id.str[:8] < '20260401']
pay = load_pay(); df = df[df.race_id.isin(pay.keys())]
df['s_ai'] = E.score(df, 'exp_abl_20250701', [f'exp_abl_20250701_ability_{i}.txt' for i in range(3)])
df = df[df.groupby('race_id').race_id.transform('size') >= 8]
z = lambda x: str(int(x)).zfill(2)
rows = {}; weeks = set(); hits_by_week = {}
def add(k, rid, top3, win, fk, tn, um):
    rows.setdefault(k, []).append((top3, win, fk, tn, um))
nr = 0
for rid, g in df.groupby('race_id'):
    p = pay[rid]
    g = g.copy(); g['ninki'] = g.ninki.astype(int); g['kj'] = g.kakutei_jyuni.astype(int)
    if set(g.ninki) != set(range(1, len(g) + 1)):
        continue
    nr += 1
    f1 = g[g.ninki == 1].iloc[0]
    wk = rid[:8]; weeks.add(wk)
    um = lambda b: p['umaren'].get(''.join(sorted([z(f1.umaban), z(b)])), 0)
    def rec(k, h):
        add(k, rid, int(h.kj <= 3), int(h.kj == 1), p['fukusho'].get(z(h.umaban), 0), p['tansho'].get(z(h.umaban), 0), um(h.umaban))
    for lo in (6, 8):
        ana = g[g.ninki >= lo]
        if not len(ana):
            continue
        best = ana.sort_values('s_ai', ascending=False).iloc[0]
        rec(f'{lo}番人気以下 AIが1位にした穴', best)
        rec(f'{lo}番人気以下 人気順で一番上の穴', ana.sort_values('ninki').iloc[0])
        for _, h in ana.iterrows():
            rec(f'{lo}番人気以下 全部（1頭あたり）', h)
        if lo == 6 and best.kj <= 3:
            hits_by_week[wk] = hits_by_week.get(wk, 0) + 1
        # AIの全体の順位で上位にいる穴（AI 5位以内）
        g2 = g.assign(r=g.s_ai.rank(ascending=False, method='first'))
        for _, h in g2[(g2.ninki >= lo) & (g2.r <= 3)].iterrows():
            rec(f'{lo}番人気以下 AIの全体の順位で3位以内の穴', h)
        for _, h in g2[(g2.ninki >= lo) & (g2.r <= 5)].iterrows():
            rec(f'{lo}番人気以下 AIの全体の順位で5位以内の穴', h)
        if lo == 6:  # 同じ人気の中で、AIの順位で分かれるか
            for _, h in g2[g2.ninki.between(6, 9)].iterrows():
                tag = 'AI5位以内' if h.r <= 5 else 'AI6位以下'
                rec(f'同じ人気で比べる {int(h.ninki)}番人気 {tag}', h)
                rec(f'同じ人気で比べる 6〜9番人気 {tag}', h)
rng = np.random.default_rng(0); res = []
for k, v in rows.items():
    a = np.array(v, float)
    idx = rng.integers(0, len(a), size=(1000, len(a)))
    bt = a[idx, 0].mean(1)
    res.append({'対象': k, '頭数': len(a), '3着内率': round(100 * a[:, 0].mean(), 1), '3着内率の幅95': [round(100 * np.percentile(bt, 2.5), 1), round(100 * np.percentile(bt, 97.5), 1)],
                '3着内の回数': int(a[:, 0].sum()), '1着率': round(100 * a[:, 1].mean(), 1), '1着の回数': int(a[:, 1].sum()),
                '複勝の回収率': round(a[:, 2].mean(), 1), '単勝の回収率': round(a[:, 3].mean(), 1), '馬連 1番人気-この馬 の回収率': round(a[:, 4].mean(), 1)})
# 開催日を週に直す（土日を1週末に）
import datetime as dt
wkset = set()
for d in weeks:
    x = dt.date(int(d[:4]), int(d[4:6]), int(d[6:]))
    wkset.add((x - dt.timedelta(days=x.weekday())).isoformat())
out = {'レース数': nr, '開催の週の数': len(wkset), '結果': res}
json.dump(out, open(os.path.join(OUT, 'results_ana_ai.json'), 'w'), ensure_ascii=False, indent=1)
print('races', nr, 'weeks', len(wkset))
for r in sorted(res, key=lambda x: x['対象']):
    print(f"{r['対象']:34s} {r['頭数']:6d}頭 3着内{r['3着内率']:5.1f}% {r['3着内率の幅95']} ({r['3着内の回数']}回) 1着{r['1着率']:4.1f}%({r['1着の回数']}) 複{r['複勝の回収率']:6.1f} 単{r['単勝の回収率']:6.1f} 馬連{r['馬連 1番人気-この馬 の回収率']:6.1f}")

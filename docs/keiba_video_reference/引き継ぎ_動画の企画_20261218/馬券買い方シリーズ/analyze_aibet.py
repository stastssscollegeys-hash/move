# -*- coding: utf-8 -*-
"""AIに最強の買い方を探させる（アスメシ競馬の発信用・2026-12-03）
AI＝本番の◎と同じ能力モデル（オッズ・人気を使わない。exp_abl_20250701＝2025-07-01より前だけで学習）。
評価＝学習に使っていない 2025-07〜2026-03 のレース（払い戻しのあるもの）。
券種ごとに「AIの順位どおりに買う」と「人気の順位どおりに買う」を同じ点数で並べ、1点100円の回収率を出す。
95%の幅はレース単位のブートストラップ（1,000回）。
使い方: OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_aibet.py
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import KP  # 予想AIの置き場＝_paths.py（KEIBA_KP で変えられる）
sys.path.insert(0, os.path.join(KP, 'scripts'))
import exp_ana_vs_ability as E  # noqa: E402

OUT = os.environ.get("OUT_DIR", os.getcwd())  # 結果の json は作業フォルダ（output/…）に書く。hokan には置かない
KEYS = ['tansho', 'fukusho', 'wide', 'umaren', 'umatan', 'sanrenpuku', 'sanrentan']


def load_pay():
    pay = {}
    for p in [os.path.join(KP, 'data', 'jvlink_v3', 'payoffs.jsonl'), os.path.join(KP, 'data', 'jvlink_v3_april_diff', 'payoffs.jsonl')]:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding='utf-8'):
            r = json.loads(line)
            d = {}
            for k in KEYS:
                m = {}
                for part in (r.get(k) or '').split('|'):
                    xs = part.split(':')
                    if len(xs) >= 2 and xs[0].strip():
                        try:
                            m[xs[0].strip()] = int(xs[1])
                        except ValueError:
                            pass
                d[k] = m
            # 2026-12-03 jvlink_v3 は 3連複が空で、3連単の欄に「3連複｜3連単」の順で2件入っている（2025-07〜2026-03 は全レース）
            #  → 2件なら先を3連複・後を3連単に分ける。同着で3件以上のレースは数えない
            if not d['sanrenpuku']:
                items = [x for x in (r.get('sanrentan') or '').split('|') if x.strip()]
                if len(items) != 2:
                    continue
                k1, v1 = items[0].split(':')[:2]; k2, v2 = items[1].split(':')[:2]
                d['sanrenpuku'] = {k1.strip(): int(v1)}; d['sanrentan'] = {k2.strip(): int(v2)}
            if d['tansho'] and d['sanrentan']:
                pay[r['race_id']] = d
    return pay


def tickets(order):
    """order＝買う順に並べた馬番（2桁の文字）。券種ごとの買い目（払い戻しの鍵の形）を返す"""
    a = order
    srt = lambda xs: ''.join(sorted(xs))  # noqa: E731
    T = {}
    T['単勝 1位の1点'] = [('tansho', a[0])]
    T['複勝 1位の1点'] = [('fukusho', a[0])]
    T['ワイド 1位-2位の1点'] = [('wide', srt([a[0], a[1]]))]
    T['ワイド 1位から2〜5位へ流し（4点）'] = [('wide', srt([a[0], x])) for x in a[1:5]]
    T['ワイド 上位3頭ボックス（3点）'] = [('wide', srt(c)) for c in itertools.combinations(a[:3], 2)]
    T['馬連 1位-2位の1点'] = [('umaren', srt([a[0], a[1]]))]
    T['馬連 1位から2〜5位へ流し（4点）'] = [('umaren', srt([a[0], x])) for x in a[1:5]]
    T['馬単 1位→2位の1点'] = [('umatan', a[0] + a[1])]
    T['3連複 上位3頭の1点'] = [('sanrenpuku', srt(a[:3]))]
    T['3連複 1位軸で2〜6位へ流し（10点）'] = [('sanrenpuku', srt((a[0],) + c)) for c in itertools.combinations(a[1:6], 2)]
    T['3連複 上位5頭ボックス（10点）'] = [('sanrenpuku', srt(c)) for c in itertools.combinations(a[:5], 3)]
    T['3連単 1位→2位→3位の1点'] = [('sanrentan', ''.join(a[:3]))]
    T['3連単 上位4頭ボックス（24点）'] = [('sanrentan', ''.join(p)) for p in itertools.permutations(a[:4], 3)]
    return T


def main():
    df = E.load_eval('20250701')
    df = df[df.race_id.str[:8] < '20260401']
    pay = load_pay()
    df = df[df.race_id.isin(pay.keys())]
    df['s_ai'] = E.score(df, 'exp_abl_20250701', [f'exp_abl_20250701_ability_{i}.txt' for i in range(3)])
    size = df.groupby('race_id').race_id.transform('size')
    df = df[size >= 6]
    races = sorted(df.race_id.unique())
    rows = {}  # (方式, 買い方) -> list of (投資, 払い戻し, 当たったか)
    for rid, g in df.groupby('race_id'):
        p = pay[rid]
        for who, key, asc in (('AI', 's_ai', False), ('人気', 'ninki', True)):
            order = list(g.sort_values(key, ascending=asc).umaban.astype(str).str.zfill(2))
            for name, tk in tickets(order).items():
                ret = sum(p[k].get(c, 0) for k, c in tk)
                rows.setdefault((who, name), []).append((100 * len(tk), ret, ret > 0))
    rng = np.random.default_rng(0)
    res = []
    n = len(races)
    for (who, name), v in rows.items():
        a = np.array(v, dtype=float)
        roi = a[:, 1].sum() / a[:, 0].sum()
        idx = rng.integers(0, len(a), size=(1000, len(a)))
        bs = a[idx, 1].sum(1) / a[idx, 0].sum(1)
        hit = a[:, 2].mean()
        hits = a[a[:, 2] > 0]
        res.append({'方式': who, '買い方': name, 'レース数': len(a), '回収率': round(roi * 100, 1),
                    '幅95_下': round(np.percentile(bs, 2.5) * 100, 1), '幅95_上': round(np.percentile(bs, 97.5) * 100, 1),
                    '的中率': round(hit * 100, 1), '当たった時の平均払い戻し': int(hits[:, 1].mean()) if len(hits) else 0,
                    '最大の払い戻し': int(a[:, 1].max())})
    t = pd.DataFrame(res).sort_values(['買い方', '方式'])
    pd.set_option('display.width', 250)
    print(f'{n}レース {races[0][:8]}〜{races[-1][:8]}')
    print(t.to_string(index=False))
    t.to_csv(os.path.join(OUT, 'results_aibet.csv'), index=False, encoding='utf-8-sig')
    json.dump({'races': n, 'from': races[0][:8], 'to': races[-1][:8], 'rows': res}, open(os.path.join(OUT, 'results_aibet.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()

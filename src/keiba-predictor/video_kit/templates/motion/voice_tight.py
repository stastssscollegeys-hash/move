# -*- coding: utf-8 -*-
"""場面ごとの声の間を詰めて、少し速くする（_raw/<tag>_NN.wav → fin/NN.wav）
使い方: python3 voice_tight.py <声のフォルダ> [--speed 1.17] [--only 32,54]
        python3 voice_tight.py <声のフォルダ> --src audio --check   … 2026-12-31 手元で足した。level_voices.py が高さ・大きさをそろえた声（audio/）から作り、
          声の検証（2回目）用に同じ声を fin_check/<tag>_NN.wav にも書く → python scripts/check/voice_check.py <script.json> --src fin_check --nogap
声のフォルダ＝split_chunks.py が _raw/ を作った所。頭と尻の無音を削り、文の間の 0.30秒より長い無音は 0.24秒にそろえる
"""
import glob, os, re, shutil, subprocess, sys
V = sys.argv[1]; g = lambda k, d='': sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
only = {int(x) for x in g('--only').split(',') if x}; os.makedirs(os.path.join(V, 'fin'), exist_ok=True); n = 0
AF = ('silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,'
      'silenceremove=stop_periods=-1:stop_threshold=-42dB:stop_duration=0.30:stop_silence=0.24,'
      f'areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.10,areverse,atempo={float(g("--speed", "1.17"))},aresample=48000')
SRC = g('--src', '_raw'); CHK = '--check' in sys.argv
if CHK: os.makedirs(os.path.join(V, 'fin_check'), exist_ok=True)
for f in sorted(glob.glob(os.path.join(V, SRC, '*.wav'))):
    m = re.search(r'_(\d+)\.wav$', f)
    if not m or (only and int(m[1]) not in only): continue
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-af', AF, os.path.join(V, 'fin', f'{int(m[1]):02d}.wav')], check=True); n += 1
    if CHK: shutil.copy2(os.path.join(V, 'fin', f'{int(m[1]):02d}.wav'), os.path.join(V, 'fin_check', os.path.basename(f)))
if not n: sys.exit(f'声が1つもありません（{SRC}/<tag>_NN.wav）')
print('できました', n, '場面')

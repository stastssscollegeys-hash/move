# -*- coding: utf-8 -*-
"""動く画面の本編の音：声（voice.wav・場面ごとに -15LUFS）＋ BGM（曲を章で替える・-30LUFS）＋ 効果音（外の素材を使わず ffmpeg で合成）
使い方: python3 mix.py <作業フォルダ（voice.wav・cues.json がある所）> --bgm "0=曲A.mp3,150.2=曲B.mp3" [--up 始まり-終わり:+dB]
"""
import json, re, subprocess, sys
W = sys.argv[1]; g = lambda k, d='': sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
c = json.load(open(W + '/cues.json')); END = c['end']; run = lambda *a: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
def lufs(p, *ss):
    t = subprocess.run(['ffmpeg', '-hide_banner', *ss, '-i', p, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', t)[-1])
B = [(float(x.split('=', 1)[0]), x.split('=', 1)[1]) for x in g('--bgm').split(',')]
a, f = [], []
for i, (t, p) in enumerate(B):
    e = B[i + 1][0] if i + 1 < len(B) else END; d = e - t + 1.0; v = -30 - lufs(p, '-t', '90')
    a += ['-stream_loop', '-1', '-i', p]; f.append(f"[{i}]atrim=0:{d},asetpts=PTS-STARTPTS,volume={v}dB,afade=t=in:d=0.8,afade=t=out:st={d - 1.6}:d=1.6,aresample=48000,aformat=channel_layouts=stereo,adelay={round(t * 1000)}:all=1[b{i}]")
up = re.match(r'([\d.]+)-([\d.]+):\+([\d.]+)', g('--up')); vol = f",volume='if(between(t,{up[1]},{up[2]}),{10 ** (float(up[3]) / 20)},1)':eval=frame" if up else ''
run(*a, '-filter_complex', ';'.join(f) + ';' + ''.join(f'[b{i}]' for i in range(len(B))) + f'amix=inputs={len(B)}:normalize=0{vol},apad=whole_dur={END},atrim=0:{END}[o]', '-map', '[o]', W + '/bgm.wav')
# 効果音：章の変わり目＝シュッ／札や数字が出る＝ポン（近すぎる音は間引く）
run('-f', 'lavfi', '-i', 'anoisesrc=d=0.55:c=pink:a=0.6:r=48000', '-af', 'highpass=f=500,lowpass=f=4500,afade=t=in:d=0.25,afade=t=out:st=0.25:d=0.30', W + '/se_w.wav')
run('-f', 'lavfi', '-i', "aevalsrc='0.6*sin(2*PI*(620+900*exp(-38*t))*t)*exp(-26*t)':d=0.2:s=48000", W + '/se_p.wav')
tv = c['tv']; pops, last = [], -9
for t in c['pops']:
    if t - last >= .28 and not tv[0] <= t < tv[1]: pops.append(t); last = t
wh = [max(0, t - .28) for t in c['chapters'] if t > .5] + [tv[1] - .2]
n, m = len(wh), len(pops)
fc = f"[0]volume=-13dB,asplit={n}" + ''.join(f'[w{i}]' for i in range(n)) + f";[1]volume=-17dB,asplit={m}" + ''.join(f'[p{i}]' for i in range(m)) + ';' + ';'.join([f'[w{i}]adelay={round(t * 1000)}[x{i}]' for i, t in enumerate(wh)] + [f'[p{i}]adelay={round(t * 1000)}[y{i}]' for i, t in enumerate(pops)]) + ';' + ''.join(f'[x{i}]' for i in range(n)) + ''.join(f'[y{i}]' for i in range(m)) + f'amix=inputs={n + m}:normalize=0,apad=whole_dur={END},atrim=0:{END}[o]'
run('-i', W + '/se_w.wav', '-i', W + '/se_p.wav', '-filter_complex', fc, '-map', '[o]', W + '/se.wav')
run('-i', W + '/voice.wav', '-i', W + '/bgm.wav', '-i', W + '/se.wav', '-filter_complex', '[0]aformat=channel_layouts=stereo[v];[1]aformat=channel_layouts=stereo[b];[2]aformat=channel_layouts=stereo[s];[v][b][s]amix=inputs=3:normalize=0,alimiter=limit=0.89:level=0[o]', '-map', '[o]', '-ar', '48000', W + '/mix.wav')
print('声', lufs(W + '/voice.wav'), 'BGM', lufs(W + '/bgm.wav'), 'まぜた音', lufs(W + '/mix.wav'), 'LUFS・効果音', n + m, '個')

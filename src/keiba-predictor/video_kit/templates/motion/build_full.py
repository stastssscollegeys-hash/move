# -*- coding: utf-8 -*-
"""動く画面の本編を、書き出しから1本につなぐまで続けてやる
使い方: python3 build_full.py <作業フォルダ> --tv <3D.mp4> [--bgm "曲1.mp3,曲2.mp3,曲3.mp3,曲4.mp3"] [--front <前半.mp4>] [--out <出力.mp4>]
        python3 build_full.py <作業フォルダ> --tv <3D.mp4> --stills            … 全部の図の終わりぎわを静止画にするだけ（書き出す前に必ず見る）
作業フォルダに要る物：plan.json・cues.json・voice.wav（図を作る道具が書き出す）。--front を付けるときは bar_front.json も
--bgm：曲の名前だけを並べると【頭・3つ目の章・3Dの始まり・3Dの終わり】で切り替える。「0=曲A.mp3,150.2=曲B.mp3」と秒を書いてもよい。付けなければ声だけ
--front：先に出来ている前半の動画。上の帯だけ描き直して（章の名前をそろえる）、後半の前につなぐ
"""
import json, os, shutil, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); R2 = os.path.join(os.path.dirname(H), 'race2d'); OV = os.path.join(os.path.dirname(H), 'overlay', 'assets')
W = os.path.abspath(sys.argv[1]); g = lambda k, d='': sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
w = lambda n: os.path.join(W, n); FPS = 24
def run(*c, cwd=None): subprocess.run([str(x) for x in c], cwd=cwd, check=True)
if not os.path.isdir(os.path.join(R2, 'node_modules')): sys.exit('先に templates/race2d で npm install を1回してください')
nm = os.path.join(H, 'node_modules')
if not os.path.exists(nm):  # 部品は race2d と同じ物を使う
    if os.path.islink(nm): os.unlink(nm)
    if os.name == 'nt': run('cmd', '/c', 'mklink', '/J', nm, os.path.join(R2, 'node_modules'))
    else: os.symlink(os.path.join('..', 'race2d', 'node_modules'), nm)
RM = os.path.join(R2, 'node_modules', '@remotion', 'cli', 'remotion-cli.js')
remotion = lambda *a: run('node', RM, *a, '--log=error', cwd=H)
P = json.load(open(w('plan.json'), encoding='utf-8')); C = json.load(open(w('cues.json'), encoding='utf-8'))
# 素材は実物で写す（リンクのままだと映像が読めずに止まる）
os.makedirs(w('pub'), exist_ok=True)
for f in os.listdir(os.path.join(H, 'public')): shutil.copy2(os.path.join(H, 'public', f), w('pub'))
for f in os.listdir(OV):
    if f.startswith('horse_') and f.endswith('.mp4'): shutil.copy2(os.path.join(OV, f), w('pub'))
tv = [b for b in P['boards'] if b['k'] == 'tv']
if tv:
    if not os.path.exists(g('--tv')): sys.exit('3Dの動画がありません：--tv <3D.mp4>')
    dst = os.path.join(w('pub'), tv[0]['src'])
    if os.path.abspath(g('--tv')) != dst: shutil.copy2(g('--tv'), dst)
remotion('bundle', 'src/index.tsx', '--out-dir', w('bundle'), '--public-dir', w('pub'))
n = round(P['dur'] * FPS)
if '--stills' in sys.argv:
    os.makedirs(w('stills'), exist_ok=True)
    for i, b in enumerate(P['boards']):
        remotion('still', w('bundle'), 'Motion', w(f'stills/{i:02d}.jpg'), f"--frame={min(n - 1, round(b['end'] * FPS) - 4)}", '--props=' + w('plan.json'), '--image-format=jpeg', '--scale=0.5')
    print('静止画', len(P['boards']), '枚 →', w('stills')); sys.exit()
# 画面：3Dの前・3D・後ろに分けて書き出す（途中で止まったときは、終わった分を使って続きから）
cut = [0] + ([round(tv[0]['start'] * FPS), round(tv[0]['end'] * FPS)] if tv else []) + [n]
stamp = json.dumps([os.path.getmtime(w('plan.json')), os.path.getmtime(g('--tv')) if tv else 0]); segs = []
for i, (a, b) in enumerate(zip(cut, cut[1:])):
    o = w(f'seg{i}.mp4'); ok = o + '.done'; segs.append(o)
    if os.path.exists(o) and os.path.exists(ok) and open(ok).read() == stamp: print('済み', o); continue
    remotion('render', w('bundle'), 'Motion', o, f'--frames={a}-{b - 1}', '--props=' + w('plan.json'), '--codec=h264', '--crf=16', '--muted')
    open(ok, 'w').write(stamp); print('書き出し', i + 1, '/', len(cut) - 1, flush=True)
open(w('segs.txt'), 'w', encoding='utf-8').write(''.join(f"file '{os.path.basename(s)}'\n" for s in segs))
# 音
snd = w('voice.wav')
if g('--bgm'):
    B = g('--bgm')
    if '=' not in B:
        ch = C['chapters']; at = [0, ch[2] if len(ch) > 2 else ch[-1], *C['tv']]
        B = ','.join(f'{t}={os.path.abspath(p.strip())}' for t, p in zip(at, B.split(',')))
    run(sys.executable, os.path.join(H, 'mix.py'), W, '--bgm', B, *(['--up', f"{C['tv'][0]}-{C['tv'][1]}:+5"] if tv else [])); snd = w('mix.wav')
back = w('back.mp4'); out = os.path.abspath(g('--out', w('full.mp4')))
run('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', w('segs.txt'), '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', back)
if g('--front'):
    F = json.load(open(w('bar_front.json'), encoding='utf-8'))['dur']
    remotion('render', w('bundle'), 'BarOnly', w('bar.mp4'), '--props=' + w('bar_front.json'), '--codec=h264', '--crf=16', '--muted')
    fc = (f'[0:v]fps={FPS},setsar=1[f];[2:v]fps={FPS},setsar=1[bar];[f][bar]overlay=0:0:eof_action=repeat,format=yuv420p[a];[1:v]fps={FPS},format=yuv420p,setsar=1[b];'
          f'[0:a]afade=t=out:st={F - .35}:d=0.3,aresample=48000[x];[1:a]aresample=48000[y];[a][x][b][y]concat=n=2:v=1:a=1[v][o]')
    run('ffmpeg', '-v', 'error', '-y', '-i', g('--front'), '-i', back, '-i', w('bar.mp4'), '-filter_complex', fc, '-map', '[v]', '-map', '[o]', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', out)
else: run('ffmpeg', '-v', 'error', '-y', '-i', back, '-c', 'copy', '-movflags', '+faststart', out)
print('できました', out)

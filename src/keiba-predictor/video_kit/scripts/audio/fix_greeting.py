# -*- coding: utf-8 -*-
"""fix_greeting.py — 冒頭の挨拶「アスメシ競馬予想です。」を、決まった声（assets/voice/asumeshi_greeting_raw.wav）に入れ替える
（2026-12-07。ユーザーから「挨拶がなまっている」と 12/5・12/7 の2回指摘。TTS は毎回アクセントが変わり、文字起こしでは訛りを見つけられないため、
 問題のなかった 12/5 ステイヤーズS本編の声を固定で使う）
素の声（_raw）の最初の場面で、挨拶のあとの最初の無音を探し、そこまでを決まった声に置き換える。元の声は _raw/_greet_orig_<名前> に残す。
level_voices.py の前に回す（本編・ショートとも。挨拶で始まらない台本は何もしない）。
使い方: python scripts/audio/fix_greeting.py <script.json> [--src _raw]
"""
import argparse, json, re, shutil, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
GREET = "アスメシ競馬予想です"
REF = Path(__file__).resolve().parents[2] / "assets" / "voice" / "asumeshi_greeting_raw.wav"


def run(args):
    return subprocess.run(["ffmpeg", "-hide_banner"] + args, capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def mean_db(p, t=None):
    r = run((["-t", str(t)] if t else []) + ["-i", str(p), "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r)
    return float(m.group(1)) if m else None


ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--src", default="_raw"); a = ap.parse_args()
sp = Path(a.script).resolve(); S = json.load(open(sp, encoding="utf-8"))
tag = sp.name.replace("script_", "").replace(".json", ""); s = S["scenes"][0]
if not s["narration"].startswith(GREET) or (s.get("speaker") or "asumeshi") != "asumeshi":
    print("挨拶で始まらない台本です。何もしません。"); sys.exit(0)
f = sp.parent / a.src / f"{tag}_{s['id']:02d}.wav"; bak = f.with_name("_greet_orig_" + f.name)
if not bak.exists():
    shutil.copy2(f, bak)          # 2回目以降は、残してある元の声から作り直す
r = run(["-i", str(bak), "-af", "silencedetect=noise=-38dB:d=0.15", "-f", "null", "-"])
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
only = s["narration"].strip("。 ") == GREET        # 場面が挨拶だけ
cut = None
if not only:
    if not st or not en or not (0.9 <= st[0] <= 2.4):
        sys.exit(f"NG: 挨拶のあとの無音が見つかりません（最初の無音 {st[:1]}）。場面1を「アスメシ競馬予想です。」で区切って読ませ直してください")
    cut = max(st[0], en[0] - 0.12)                 # 次の文の頭の少し前から残す
gain = (mean_db(bak, st[0] if st else None) or -16.0) - (mean_db(REF, 1.41) or -16.0)
if only:
    fc = f"[0:a]volume={gain:.1f}dB[o]"; ins = ["-i", str(REF)]
else:
    fc = f"[0:a]volume={gain:.1f}dB[a];[1:a]atrim=start={cut:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05[b];[a][b]concat=n=2:v=0:a=1[o]"
    ins = ["-i", str(REF), "-i", str(bak)]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", fc, "-map", "[o]", "-ar", "24000", "-ac", "1", str(f)], check=True)
print(f"OK: {f.name} の挨拶を決まった声に入れ替えました（元の挨拶 0〜{st[0] if st else 0:.2f}秒・続きは {cut if cut is not None else 0:.2f}秒から・音量 {gain:+.1f}dB）。元の声は {bak.name}")

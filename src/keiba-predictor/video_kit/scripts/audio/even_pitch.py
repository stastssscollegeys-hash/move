# -*- coding: utf-8 -*-
"""even_pitch.py — 解説役の声の高さが場面で外れているところを、真ん中に寄せる（2026-12-16 ユーザー指摘「アスメシくんの声がばんばん変わる」）
素の声（_raw）の場面ごとの高さ（F0の中央値）を測り、話し手の真ん中から --lim 半音より離れた場面だけ、--keep 半音のずれまで戻す（声の質は保つ＝rubberband formant=preserved）。
聞き役は、驚く・聞き返すで高さが動くのが自然なので触らない。元の声は _raw_pitch_orig/ に残す。split／realign のあと・level_voices.py の前に回す。
3半音より大きくずれた場面は直さずに知らせる（無理に動かすと不自然。作り直すか耳で確かめる）
使い方: python scripts/audio/even_pitch.py <script.json> [--lim 1.4] [--keep 0.6]
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "check"))
from voice_check import load, features
ap = argparse.ArgumentParser(); ap.add_argument("script"); ap.add_argument("--lim", type=float, default=1.4); ap.add_argument("--keep", type=float, default=0.6); a = ap.parse_args()
sp = Path(a.script).resolve(); S = json.load(open(sp, encoding="utf-8"))["scenes"]; tag = sp.stem.replace("script_", "", 1); raw, bak = sp.parent / "_raw", sp.parent / "_raw_pitch_orig"
f0 = {s["id"]: features(*load(raw / f"{tag}_{s['id']:02d}.wav"))[0] for s in S if s.get("speaker") != "fan"}; mid = np.nanmedian(list(f0.values()))
for i, f in f0.items():
    d = 12 * np.log2(f / mid)
    if not abs(d) > a.lim: continue
    if abs(d) > 3: print(f"場面{i}: {d:+.1f}半音＝大きすぎるので直さない。耳で確かめる"); continue
    p = raw / f"{tag}_{i:02d}.wav"; bak.mkdir(exist_ok=True)
    if not (bak / p.name).exists(): shutil.copy2(p, bak / p.name)
    r = 2 ** ((np.sign(d) * a.keep - d) / 12); t = p.with_suffix(".tmp.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-af", f"rubberband=pitch={r:.5f}:formant=preserved:pitchq=quality", "-ar", "24000", "-ac", "1", str(t)], check=True); t.replace(p)
    print(f"場面{i}: {d:+.1f} → {12 * np.log2(features(*load(p))[0] / mid):+.1f}半音")

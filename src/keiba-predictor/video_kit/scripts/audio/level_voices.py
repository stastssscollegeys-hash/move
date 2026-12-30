# -*- coding: utf-8 -*-
"""level_voices.py — 場面ごとの声の大きさ・速さ・高さをそろえる
素の声（_raw）を読み、高さを基準にそろえ、速さ（atempo）をかけ、平均の大きさを target dB にそろえて audio/ に書く。大きくしすぎて割れないようリミッターをかける。
聞き役（voices.json の role＝kikite）は、BGM・効果音に埋もれやすいので、さらに +kikite dB する。
- 大きさ: 2026-11-20（合いの手ありの動画で、聞き役の声が解説役より約6dB小さく「かき消される」とユーザー指摘）
- 高さ: 2026-12-30 ユーザー指示「アスメシくんの声が高くなる部分と低くなる部分がある。高いほうで一定にそろえて」
    voices.json の話し手に "pitch_hz"（基準の高さ）があれば、その話し手の全場面を、息つぎで区切ったまとまりごとに、高さ（声の出ている所の F0 の中央値）が基準になるように動かす（1つの場面の途中で高さが変わる所も直る）。
    動画ごとに決めるのではなく決まった値なので、動画が替わっても同じ高さになる。聞き役は驚き・聞き返しで高さが動くのが自然なので "pitch_hz" を付けない。
    動かし方は Praat の重ね合わせ（PSOLA・声の質＝フォルマントを保つ）。rubberband は二重に聞こえた（2026-12-18）ので使わない。
    --pitch-max 半音より大きく動かす場面は、そこまでで止めて知らせる（測りまちがいか、作り直したほうがよい声）。
    _raw_pitch_orig/ に元の声が残っている場面（前の道具 even_pitch.py が書き換えた場面）は、元の声から作る。
使い方: python scripts/audio/level_voices.py <script.json> [--tempo 1.4] [--target -15] [--kikite 1.5] [--src _raw] [--dst audio] [--pitch auto|off] [--pitch-max 5] [--pitch-method psola|rate]
要るもの: pip install praat-parselmouth（--pitch off なら不要）
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")

def mean_db(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    m = re.search(r"mean_volume: (-?[\d.]+) dB", r)
    return float(m.group(1)) if m else None

ap = argparse.ArgumentParser()
ap.add_argument("script"); ap.add_argument("--tempo", type=float, default=1.0); ap.add_argument("--target", type=float, default=-15.0)
ap.add_argument("--kikite", type=float, default=1.5); ap.add_argument("--src", default="_raw"); ap.add_argument("--dst", default="audio")
ap.add_argument("--pitch", default="auto", choices=["auto", "off"]); ap.add_argument("--pitch-max", type=float, default=5.0); ap.add_argument("--pitch-method", default="psola", choices=["psola", "rate"])
a = ap.parse_args()
sp = Path(a.script).resolve(); S = json.load(open(sp, encoding="utf-8"))
tag = sp.name.replace("script_", "").replace(".json", "")
vj = Path(__file__).resolve().parents[2] / "templates" / "voices.json"
spk = json.load(open(vj, encoding="utf-8"))["speakers"]; spk.update(S.get("speakers", {}))
src, dst = sp.parent / a.src, sp.parent / a.dst; dst.mkdir(exist_ok=True); orig = sp.parent / "_raw_pitch_orig"
use_pitch = a.pitch == "auto" and any(spk.get(s.get("speaker") or "narrator", {}).get("pitch_hz") for s in S["scenes"])
if use_pitch:
    try:
        import numpy as np, parselmouth
        from parselmouth.praat import call
    except ImportError:
        sys.exit("高さをそろえるには praat-parselmouth が要ります: pip install praat-parselmouth（そろえないなら --pitch off）")

def f0_med(p):
    """声の出ている所の高さ（F0）の中央値 Hz。声の出ている所が少なければ None"""
    v = parselmouth.Sound(str(p)).to_pitch(time_step=0.01, pitch_floor=120, pitch_ceiling=500).selected_array["frequency"]; v = v[v > 0]
    return float(np.median(v)) if len(v) >= 15 else None

def phrases(snd, gap=0.28, short=0.7):
    """声を、息つぎ（声の無い所が gap 秒以上）で区切ったまとまりに分ける → [(始まり, 終わり, 高さの中央値)]。声が short 秒より短いまとまりは、となりに足す"""
    pt = snd.to_pitch(time_step=0.01, pitch_floor=120, pitch_ceiling=500); f = pt.selected_array["frequency"]; t = pt.xs(); on = np.where(f > 0)[0]
    if len(on) < 15: return []
    cut = [0] + [k + 1 for k in range(len(on) - 1) if t[on[k + 1]] - t[on[k]] >= gap] + [len(on)]
    seg = [on[cut[k]:cut[k + 1]] for k in range(len(cut) - 1)]; k = 0
    while len(seg) > 1 and k < len(seg):
        if len(seg[k]) * 0.01 < short:
            j = k - 1 if k > 0 else 1; seg[min(j, k)] = np.concatenate([seg[min(j, k)], seg[max(j, k)]]); del seg[max(j, k)]; k = 0
        else: k += 1
    edge = [snd.xmin] + [(t[seg[k][-1]] + t[seg[k + 1][0]]) / 2 for k in range(len(seg) - 1)] + [snd.xmax]
    return [(edge[k], edge[k + 1], float(np.median(f[seg[k]]))) for k in range(len(seg))]

def shift(p, out, tgt):
    """p の高さを tgt Hz にそろえて out に書く（長さは変えない）→ (元の高さ, 動かした半音の一覧, 止めた所があるか)"""
    snd = parselmouth.Sound(str(p)); ph = phrases(snd)
    if not ph: return None
    f0 = float(np.median([m for _, _, m in ph])) if len(ph) > 1 else ph[0][2]; f0 = f0_med(p) or f0
    lim = lambda st: max(-a.pitch_max, min(a.pitch_max, st))
    if a.pitch_method == "rate":   # 場面まるごと・声の質ごと動く。1半音までの小さな直し向け
        st = 12 * np.log2(tgt / f0); r = 2 ** (lim(st) / 12); sr = 24000
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-af", f"asetrate={sr * r:.1f},aresample={sr},atempo={1 / r:.5f}", "-ar", str(sr), "-ac", "1", str(out)], check=True)
        return f0, [lim(st)], abs(st) > a.pitch_max
    # 息つぎで区切ったまとまりごとに基準へ（1つの場面の途中で高さが変わる所も直る）。切り替えは声の無い所なので、つなぎ目は聞こえない
    m = call(snd, "To Manipulation", 0.01, 120, 500); pt = call(m, "Extract pitch tier"); sts = []; over = False
    for t0, t1, med in ph:
        st = 12 * np.log2(tgt / med); over |= abs(st) > a.pitch_max; sts.append(lim(st)); call(pt, "Multiply frequencies", t0, t1, 2 ** (lim(st) / 12))
    call([pt, m], "Replace pitch tier"); call(m, "Get resynthesis (overlap-add)").save(str(out), "WAV")
    return f0, sts, over

moved = []
for s in S["scenes"]:
    f = f"{tag}_{s['id']:02d}.wav"; who = s.get("speaker") or "narrator"; inp = src / f; note = ""; tmp = dst / "_pitch_tmp.wav"
    tgt = spk.get(who, {}).get("pitch_hz") if use_pitch else None
    if tgt:
        if (orig / f).exists(): inp = orig / f
        r = shift(inp, tmp, tgt)
        if r:
            f0, sts, over = r; inp = tmp
            note = f" 高さ {f0:.0f}Hz → {f0_med(tmp) or 0:.0f}Hz（" + "／".join(f"{x:+.1f}" for x in sts) + "半音" + (f"・{a.pitch_max}半音で止めた所あり＝耳で確かめる" if over else "") + "）"
            moved += [(s["id"], x, over) for x in sts]
        else: note = " 高さは測れず（そのまま）"
    m = mean_db(inp)
    if m is None: sys.exit(f"測れません: {f}")
    gain = a.target - m + (a.kikite if spk.get(who, {}).get("role") == "kikite" else 0.0)
    af = (f"atempo={a.tempo}," if a.tempo != 1.0 else "") + f"volume={gain:.1f}dB,alimiter=limit=0.93:level=disabled"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(inp), "-af", af, "-ar", "24000", "-ac", "1", str(dst / f)], check=True)
    if tmp.exists(): tmp.unlink()
    print(f"  {f} {who:<9} {m:6.1f}dB → {mean_db(dst / f):6.1f}dB（{gain:+.1f}dB）{note}")
if moved:
    d = sorted(x for _, x, _ in moved); big = sorted({i for i, _, o in moved if o})
    print(f"高さ: {len({i for i, _, _ in moved})}場面・{len(moved)}まとまりを基準にそろえた（動かした幅 {d[0]:+.1f}〜{d[-1]:+.1f}半音・真ん中 {d[len(d) // 2]:+.1f}）" + (f"／🟡 {a.pitch_max}半音で止めた場面 {big}" if big else ""))

# -*- coding: utf-8 -*-
"""voice_check.py — 掛け合いの動画で「声が途中で変わっていないか」と「せりふの間が早すぎ・遅すぎないか」を測る（2026-12-16 ユーザー指摘）
  声: 場面ごとに、声の高さ（F0の中央値）・声の質（MFCC）・話す速さ（1秒の字数）を出し、話し手ごとの真ん中とくらべる。まとまり（_chunks）ごとの差も出す
  間: 組み立てに使う声（_tmp/{tag}_tNN.wav、無ければ audio/）の波形から、前のせりふの終わり〜次のせりふの始まりの実際の無音を測る
使い方: python scripts/check/voice_check.py <script.json> [--src audio|_raw] [--nogap]
これは測定だけ。最後は、まとまりのつなぎ目と外れた場面を耳で確かめる（耳で聞けないときは「聞いていない」と報告する）。
"""
import argparse, json, sys, wave
from pathlib import Path
import numpy as np
from scipy.fftpack import dct
sys.stdout.reconfigure(encoding="utf-8")


def load(p):
    with wave.open(str(p)) as w:
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return (x.reshape(-1, ch).mean(1) if ch > 1 else x), sr


def rms_db(x, sr, hop=0.01):
    n = int(sr * hop); m = len(x) // n
    return 20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-7) if m else np.array([-120.0])


def bounds(x, sr, rel=30.0):
    """声の始まりと終わり（秒）。その場面の大きい所から rel dB 下までを声とみなす（息や小さい雑音を声に数えない）"""
    d = rms_db(x, sr); on = np.where(d > np.percentile(d, 95) - rel)[0]
    return (on[0] * 0.01, (on[-1] + 1) * 0.01) if len(on) else (0.0, len(x) / sr)


def features(x, sr):
    N, hop = int(sr * 0.04), int(sr * 0.01)
    if len(x) < N * 3: return None
    fr = np.lib.stride_tricks.sliding_window_view(x, N)[::hop] * np.hanning(N)
    e = (fr ** 2).mean(1); fr = fr[e > np.percentile(e, 95) * 0.02]
    S = np.abs(np.fft.rfft(fr, 2048)) ** 2
    ac = np.fft.irfft(S)[:, :1024]; lo, hi = int(sr / 500), int(sr / 80)
    k = ac[:, lo:hi].argmax(1) + lo; good = ac[np.arange(len(k)), k] / (ac[:, 0] + 1e-12) > 0.45
    f0 = float(np.median(sr / k[good])) if good.sum() > 5 else float("nan")
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    pts = 700 * (10 ** (np.linspace(mel(100), mel(min(8000, sr / 2)), 28) / 2595) - 1); b = np.fft.rfftfreq(2048, 1 / sr)
    fb = np.array([np.clip(np.minimum((b - a) / (c - a), (d - b) / (d - c)), 0, None) for a, c, d in zip(pts, pts[1:], pts[2:])])
    mf = dct(np.log(S @ fb.T + 1e-9), norm="ortho", axis=1)[:, 1:13]
    return f0, mf.mean(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--src", default="audio"); ap.add_argument("--nogap", action="store_true")
    a = ap.parse_args(); sp = Path(a.script).resolve(); B = sp.parent
    S = json.load(open(sp, encoding="utf-8"))["scenes"]; tag = sp.stem.replace("script_", "", 1)
    cj = B / "_chunks" / f"{tag}_chunks.json"; ch = {i: c + 1 for c, ids in enumerate(json.load(open(cj))) for i in ids} if cj.exists() else {}
    rows = []
    for s in S:
        x, sr = load(B / a.src / f"{tag}_{s['id']:02d}.wav"); t0, t1 = bounds(x, sr); ft = features(x, sr)
        rows.append(dict(id=s["id"], who=s.get("speaker") or "narrator", ch=ch.get(s["id"], 0), f0=ft[0] if ft else np.nan, mf=ft[1] if ft else np.full(12, np.nan), rate=len(s["narration"]) / max(0.1, t1 - t0), sec=t1 - t0))
    bad = []
    for w in dict.fromkeys(r["who"] for r in rows):
        g = [r for r in rows if r["who"] == w]; mf0 = np.nanmedian([r["f0"] for r in g]); mr = np.median([r["rate"] for r in g])
        M = np.array([r["mf"] for r in g]); cen = np.nanmedian(M, 0); sd = np.nanstd(M, 0) + 1e-6
        for r in g: r["st"] = 12 * np.log2(r["f0"] / mf0); r["tim"] = float(np.sqrt(np.mean(((r["mf"] - cen) / sd) ** 2))); r["rr"] = r["rate"] / mr
        print(f"■ {w}: {len(g)}場面 高さの真ん中 {mf0:.0f}Hz／速さ {mr:.1f}字/秒")
        for c in sorted({r["ch"] for r in g}):
            q = [r for r in g if r["ch"] == c]
            print(f"   まとまり{c}（{len(q)}場面 {q[0]['id']}〜{q[-1]['id']}）: 高さ {np.nanmedian([r['st'] for r in q]):+.2f}半音／速さ {np.median([r['rr'] for r in q]):.2f}倍／声の質のずれ {np.nanmedian([r['tim'] for r in q]):.2f}")
        lim = 1.5 if w != "fan" else 4.0     # 聞き役は驚く・聞き返すで高さが動くので広めに見る
        for r in g:
            why = [t for t, c in ((f"高さ{r['st']:+.1f}半音", abs(r["st"]) > lim), (f"速さ{r['rr']:.2f}倍", r["sec"] > 2 and not 0.8 <= r["rr"] <= 1.25), (f"声の質{r['tim']:.1f}", r["tim"] > 2.0)) if c]
            if why: bad.append((r["id"], w, r["ch"], why))
    print(f"■ 声が外れている場面 {len(bad)}件"); [print(f"   場面{i}（{w}・まとまり{c}）{'・'.join(y)}") for i, w, c, y in bad]
    if a.nogap: return
    tj = B / f"{tag}_timing.json"
    if not tj.exists(): print("timing.json が無いので、間は測りません（組み立てのあとに測る）"); return
    T = {t["id"]: t for t in json.load(open(tj, encoding="utf-8"))["scenes"]}; G = []
    for s, n in zip(S, S[1:]):
        def bd(i):
            f = B / "_tmp" / f"{tag}_t{i:02d}.wav"; return bounds(*load(f if f.exists() else B / "audio" / f"{tag}_{i:02d}.wav"))
        gap = T[n["id"]]["start"] + bd(n["id"])[0] - (T[s["id"]]["start"] + bd(s["id"])[1])
        k = "画像が替わる" if s["image"] != n["image"] else "話し手が替わる" if s.get("speaker") != n.get("speaker") else "同じ話し手が続く"
        G.append((s["id"], n["id"], k, gap))
    for k in ("話し手が替わる", "同じ話し手が続く", "画像が替わる"):
        v = [g[3] for g in G if g[2] == k]
        if v: print(f"■ 間・{k}: {len(v)}か所 真ん中 {np.median(v):.2f}秒（最短 {min(v):.2f}・最長 {max(v):.2f}）")
    ng = [g for g in G if g[3] < 0.15 or g[3] > (1.0 if g[2] == "画像が替わる" else 0.75)]
    print(f"■ 早すぎ・遅すぎの間 {len(ng)}件"); [print(f"   場面{x}→{y}（{k}）{v:.2f}秒") for x, y, k, v in ng]


if __name__ == "__main__": main()

# -*- coding: utf-8 -*-
"""voice_check.py — 掛け合いの動画で「声が途中で変わっていないか」と「せりふの間が早すぎ・遅すぎないか」を測る（2026-12-16 ユーザー指摘）
  声: 場面ごとに、声の高さ（F0の中央値）・声の質（MFCC）・話す速さ（1秒の字数）を出し、話し手ごとの真ん中とくらべる。まとまり（_chunks）ごとの差も出す
  間: 組み立てに使う声（_tmp/{tag}_tNN.wav、無ければ audio/）の波形から、前のせりふの終わり〜次のせりふの始まりの実際の無音を測る
使い方: python scripts/check/voice_check.py <script.json> [--src audio|_raw] [--nogap]
2026-12-21 ユーザー指示「声の検証の精度を上げて、動画を作るたびに毎回やる」＝次の3つを足した。NG が1件でもあれば終了コード1（公開の前に直す）
  声の大きさ: 場面ごとの大きさ（話し手の真ん中との差）・となりの場面との段差・1つの場面の中での上げ下げ
  場面の中での声変わり: 6秒以上の場面で、前半と後半の高さの差が4半音より大きい所を🟡で出す（抑揚でも動くので、耳で確かめる項目）
    🔴 1つの場面の途中で声色だけが変わるのは、測って見つけられない（2026-12-21 に前半と後半の声の質の差で試したが、わざと作った声変わりを拾えなかった）＝耳で聞く
  だぶり: ①同じ文を2回読んでいる（--asr で文字起こしして、台本に1回しか無い言葉が2回出る・長さが台本より長い）②声が二重に聞こえる（15〜60ミリ秒おくれの重なり＝ケプストラムの山）
使い方（毎回・2回）: 速さと大きさをそろえたあと `python scripts/check/voice_check.py <script.json> --nogap --asr` ／ 組み立てのあと `python scripts/check/voice_check.py <script.json>`
これは測定だけ。最後は、まとまりのつなぎ目と外れた場面を耳で確かめる（耳で聞けないときは「聞いていない」と報告する）。
"""
import argparse, json, re, sys, wave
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


def f0_of(x, sr):
    ft = features(x, sr); return ft[0] if ft else float("nan")


def loud(x, sr):
    """声の大きさ（声の出ている所だけの平均 dB）と、場面の中の上げ下げ（0.8秒ごとの大きさの 最大−最小 dB）"""
    d = rms_db(x, sr); on = d > np.percentile(d, 95) - 30
    if on.sum() < 20: return float("nan"), 0.0
    lv = 10 * np.log10(np.mean(10 ** (d[on] / 10)))
    w = []
    for i in range(0, len(d) - 79, 40):
        seg, m = d[i:i + 80], on[i:i + 80]
        if m.sum() >= 48: w.append(10 * np.log10(np.mean(10 ** (seg[m] / 10))))
    return float(lv), (float(max(w) - min(w)) if len(w) >= 2 else 0.0)


def echo(x, sr):
    """声の二重（15〜60ミリ秒おくれて同じ声が重なる）の強さ。長い窓のケプストラムで、その範囲の山の高さを出す"""
    N, hop = int(sr * 0.2), int(sr * 0.05)
    if len(x) < N * 2: return float("nan")
    fr = np.lib.stride_tricks.sliding_window_view(x, N)[::hop] * np.hanning(N)
    e = (fr ** 2).mean(1); fr = fr[e > np.percentile(e, 95) * 0.05]
    if len(fr) < 3: return float("nan")
    c = np.fft.irfft(np.log(np.abs(np.fft.rfft(fr, 16384)) ** 2 + 1e-9)).mean(0)
    a, b = int(sr * 0.015), int(sr * 0.06); seg = np.abs(c[a:b])
    return float(seg.max() / (np.median(seg) + 1e-9))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("script"); ap.add_argument("--src", default="audio"); ap.add_argument("--nogap", action="store_true"); ap.add_argument("--asr", action="store_true", help="文字起こしで、読み直し（同じ言葉が2回）と長さの外れを見る")
    a = ap.parse_args(); sp = Path(a.script).resolve(); B = sp.parent
    S = json.load(open(sp, encoding="utf-8"))["scenes"]; tag = sp.stem.replace("script_", "", 1)
    cj = B / "_chunks" / f"{tag}_chunks.json"; ch = {i: c + 1 for c, ids in enumerate(json.load(open(cj))) for i in ids} if cj.exists() else {}
    rows = []
    for s in S:
        x, sr = load(B / a.src / f"{tag}_{s['id']:02d}.wav"); t0, t1 = bounds(x, sr); ft = features(x, sr)
        v = x[int(t0 * sr):int(t1 * sr)]; h = len(v) // 2; lv, sw = loud(x, sr)
        rows.append(dict(id=s["id"], who=s.get("speaker") or "narrator", ch=ch.get(s["id"], 0), f0=ft[0] if ft else np.nan, mf=ft[1] if ft else np.full(12, np.nan), rate=len(s["narration"]) / max(0.1, t1 - t0), sec=t1 - t0,
                         lv=lv, sw=sw, half=(12 * np.log2(f0_of(v[h:], sr) / f0_of(v[:h], sr)) if t1 - t0 > 6 else 0.0), echo=echo(v, sr), nar=s["narration"],
                         disp=re.sub(r"<[^>]+>", "", "".join(s["subtitle"]) if isinstance(s.get("subtitle"), list) else (s.get("subtitle") or "")), wav=B / a.src / f"{tag}_{s['id']:02d}.wav"))
    bad = []
    for w in dict.fromkeys(r["who"] for r in rows):
        g = [r for r in rows if r["who"] == w]; mf0 = np.nanmedian([r["f0"] for r in g]); mr = np.median([r["rate"] for r in g])
        M = np.array([r["mf"] for r in g]); cen = np.nanmedian(M, 0); sd = np.nanstd(M, 0) + 1e-6
        ml = np.nanmedian([r["lv"] for r in g]); ec = np.array([r["echo"] for r in g]); me = np.nanmedian(ec); se = 1.4826 * np.nanmedian(np.abs(ec - me)) + 1e-6
        for r in g: r["st"] = 12 * np.log2(r["f0"] / mf0); r["tim"] = float(np.sqrt(np.mean(((r["mf"] - cen) / sd) ** 2))); r["rr"] = r["rate"] / mr; r["dl"] = r["lv"] - ml; r["ez"] = (r["echo"] - me) / se
        print(f"■ {w}: {len(g)}場面 高さの真ん中 {mf0:.0f}Hz／速さ {mr:.1f}字/秒")
        for c in sorted({r["ch"] for r in g}):
            q = [r for r in g if r["ch"] == c]
            print(f"   まとまり{c}（{len(q)}場面 {q[0]['id']}〜{q[-1]['id']}）: 高さ {np.nanmedian([r['st'] for r in q]):+.2f}半音／速さ {np.median([r['rr'] for r in q]):.2f}倍／声の質のずれ {np.nanmedian([r['tim'] for r in q]):.2f}")
        lim = 1.5 if w != "fan" else 4.0     # 聞き役は驚く・聞き返すで高さが動くので広めに見る
        for r in g:
            why = [t for t, c in ((f"高さ{r['st']:+.1f}半音", abs(r["st"]) > lim), (f"速さ{r['rr']:.2f}倍", r["sec"] > 2 and not 0.8 <= r["rr"] <= 1.25), (f"声の質{r['tim']:.1f}", r["tim"] > 2.0),
                                  (f"大きさ{r['dl']:+.1f}dB", abs(r["dl"]) > 2.5), (f"場面の中の大きさの上げ下げ{r['sw']:.0f}dB", r["sw"] > 9.0),
                                  (f"前半と後半の高さの差{r['half']:+.1f}半音", w != "fan" and abs(r["half"]) > 4.0), (f"二重の疑い（重なりの強さ {r['echo']:.1f}・ふだん {me:.1f}）", r["sec"] > 1.5 and r["ez"] > 6 and r["echo"] > me * 1.6)) if c]
            if why: bad.append((r["id"], w, r["ch"], why))
    for p, n in zip(rows, rows[1:]):       # となりの場面との大きさの段差（話し手が替わっても、聞こえる大きさは同じであるべき）
        if abs(n["lv"] - p["lv"]) > 4.0: bad.append((n["id"], n["who"], n["ch"], [f"前の場面{p['id']}との大きさの段差{n['lv'] - p['lv']:+.1f}dB"]))
    if a.asr:
        import difflib, unicodedata
        from faster_whisper import WhisperModel
        cf = B / f"_voice_asr_{a.src.strip('_')}.json"; cache = json.load(open(cf, encoding="utf-8")) if cf.exists() else {}
        m = None
        nz = lambda t: re.sub(r"[、。！？!?\s・「」,.…ー〜~（）()]", "", unicodedata.normalize("NFKC", t).replace("%", "パーセント"))
        for r in rows:
            st = r["wav"].stat(); key = f"{r['wav'].name}:{st.st_size}:{int(st.st_mtime)}"
            if key not in cache:
                m = m or WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
                g, _ = m.transcribe(str(r["wav"]), language="ja", beam_size=5, condition_on_previous_text=False)
                cache[key] = "".join(x.text for x in g); json.dump(cache, open(cf, "w", encoding="utf-8"), ensure_ascii=False)
            # 2026-12-22 画面の文の「京都2歳S」「アイビーS」は声では「ステークス」と読む → そろえてから数える（「Sの組」が台本に2回あるのを読み直しと誤って拾った）
            t, d = nz(cache[key]), nz(re.sub(r"(?<=[ぁ-んァ-ヶー一-龠0-9])S(?![A-Za-z])", "ステークス", r["disp"] or r["nar"])); why = []      # 比べる相手は画面に出す文（漢字と数字）。読ませる文はかな書きなので、文字起こしと字面が合わない
            rep = next((t[i:i + 6] for i in range(len(t) - 5) if t.count(t[i:i + 6]) > max(1, d.count(t[i:i + 6]))), None)
            if rep: why.append(f"同じ言葉が2回「{rep}」")
            if len(t) > len(d) * 1.35 + 6: why.append(f"声が台本より長い（聞こえた {len(t)}字／台本 {len(d)}字）")
            if len(d) > 8 and difflib.SequenceMatcher(None, d, t, autojunk=False).ratio() < 0.5: why.append(f"台本と合わない「{cache[key][:40]}」")
            if why: bad.append((r["id"], r["who"], r["ch"], why))
    bad.sort(key=lambda b: b[0])
    # 🔴＝公開の前に必ず直す（大きさ・段差・二重・読み直し・台本と合わない・解説役の高さ3半音以上）／🟡＝耳で確かめる
    SEV = ("大きさ", "段差", "二重", "同じ言葉", "台本より長い", "台本と合わない")
    sev = lambda w, y: any(k in t for t in y for k in SEV) or (w != "fan" and any(t.startswith("高さ") and abs(float(t[2:-2])) >= 3.0 for t in y))
    NGN = sum(sev(w, y) for _, w, _, y in bad)
    print(f"■ 声が外れている場面 {len(bad)}件（🔴 必ず直す {NGN}件・🟡 耳で確かめる {len(bad) - NGN}件）"); [print(f"   {'🔴' if sev(w, y) else '🟡'} 場面{i}（{w}・まとまり{c}）{'・'.join(y)}") for i, w, c, y in bad]
    if a.nogap: sys.exit(1 if NGN else 0)
    tj = B / f"{tag}_timing.json"
    if not tj.exists(): print("timing.json が無いので、間は測りません（組み立てのあとに測る）"); sys.exit(1 if NGN else 0)
    T = {t["id"]: t for t in json.load(open(tj, encoding="utf-8"))["scenes"]}; G = []
    for s, n in zip(S, S[1:]):
        def bd(i):
            f = B / "_tmp" / f"{tag}_t{i:02d}.wav"; return bounds(*load(f if f.exists() else B / "audio" / f"{tag}_{i:02d}.wav"))
        gap = T[n["id"]]["start"] + bd(n["id"])[0] - (T[s["id"]]["start"] + bd(s["id"])[1])
        k = "画像が替わる" if s["image"] != n["image"] else "話し手が替わる" if s.get("speaker") != n.get("speaker") else "同じ話し手が続く"
        G.append((s["id"], n["id"], k, gap, s["image"].lower().endswith(".mp4")))
    for k in ("話し手が替わる", "同じ話し手が続く", "画像が替わる"):
        v = [g[3] for g in G if g[2] == k]
        if v: print(f"■ 間・{k}: {len(v)}か所 真ん中 {np.median(v):.2f}秒（最短 {min(v):.2f}・最長 {max(v):.2f}）")
    # 3D（動画の場面）は、カットの切り替わりに声の頭を合わせるので間が長くなる＝2.0秒まで（3Dの最後の画面→次の画像は3.5秒まで）
    ng = [g for g in G if g[3] < 0.15 or g[3] > ((3.5 if g[2] == "画像が替わる" else 2.0) if g[4] else (1.0 if g[2] == "画像が替わる" else 0.75))]
    print(f"■ 早すぎ・遅すぎの間 {len(ng)}件"); [print(f"   場面{x}→{y}（{k}{'・3D' if d3 else ''}）{v:.2f}秒") for x, y, k, v, d3 in ng]
    sys.exit(1 if NGN or ng else 0)


if __name__ == "__main__": main()

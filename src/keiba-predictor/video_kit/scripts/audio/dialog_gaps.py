# -*- coding: utf-8 -*-
"""dialog_gaps.py — 掛け合いの「間」を、せりふのつながり方に合わせてそろえる（2026-12-16 ユーザー指摘「合いの手の間が早すぎたり遅すぎたり」）
それまで: どの場面も一律の余白だったので、声の頭と尻に残る無音の差がそのまま出て、ファン→アスメシは約0.03秒（かぶる）・アスメシ→ファンは0.4〜0.7秒になっていた。
やること（level_voices.py のあと・build_video.py の前に回す）:
  ① audio/ の声を、実際に声が出ている所の前後だけ残して切る（頭 0.04秒・尻 0.10秒）
  ② 場面の中の長すぎる無音（0.60秒より長い）を 0.45秒に詰める
  ③ 次のせりふまでの間を決め、台本の "pause" に書く（build_video.py が場面の余白に使う）。下の TARGET は、声の終わり〜次の声の始まりの実際の無音
使い方: python scripts/audio/dialog_gaps.py <script.json>
確かめ: 組み立てのあと python scripts/check/voice_check.py <script.json>（早すぎ・遅すぎ 0件）
"""
import json, sys, wave
from pathlib import Path
import numpy as np
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "check"))
from voice_check import load, rms_db
HEAD, TAIL, LONG, SHORT = 0.04, 0.10, 0.60, 0.45
TARGET = {"驚き・聞き返し": 0.25, "合いの手": 0.35, "受け答え": 0.32, "解説に戻る": 0.40, "続き": 0.40, "画像が替わる": 0.65}


def kind(s, n):
    if s["image"] != n["image"]: return "画像が替わる"
    a, b = s.get("speaker"), n.get("speaker")
    if a == b: return "続き"
    if b == "fan": return "驚き・聞き返し" if n["narration"].startswith(("えっ", "え、", "うわ", "すごい", "へえ")) else "合いの手"
    return "受け答え" if n["narration"].startswith(("はい", "そう", "そのとおり", "いいえ")) else "解説に戻る"


def main():
    sp = Path(sys.argv[1]).resolve(); J = json.load(open(sp, encoding="utf-8")); S = J["scenes"]; tag = sp.stem.replace("script_", "", 1); cut = 0
    for s in S:
        f = sp.parent / "audio" / f"{tag}_{s['id']:02d}.wav"; x, sr = load(f); d = rms_db(x, sr); th = np.percentile(d, 95) - 35
        on = np.where(d > th)[0]; out, h = [], int(sr * 0.01)
        a, b = max(0, on[0] * h - int(HEAD * sr)), min(len(x), (on[-1] + 1) * h + int(TAIL * sr)); pos = a
        for i, j in zip(on, on[1:]):
            g = (j - i - 1) * 0.01
            if g > LONG:     # 無音の真ん中を抜く（前後の息づかいは残す）
                k = int((i + 1) * h + SHORT / 2 * sr); m = int(j * h - SHORT / 2 * sr); out.append(x[pos:k]); pos = m; cut += 1
        out.append(x[pos:b]); y = np.concatenate(out); n = int(sr * 0.005); y[:n] *= np.linspace(0, 1, n); y[-n:] *= np.linspace(1, 0, n)
        with wave.open(str(f), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes())
    # 2026-12-16 声の頭と尻に実際に残っている無音を測って引く（切り分けで無音が残っていない声が多く、決め打ちの 0.14秒を引くと、間が一律 約0.11秒 短くなった）
    ht = {}
    for s in S:
        f = sp.parent / "audio" / f"{tag}_{s['id']:02d}.wav"; x, sr = load(f); d = rms_db(x, sr); on = np.where(d > np.percentile(d, 95) - 35)[0]
        ht[s["id"]] = (on[0] * 0.01, max(0.0, len(x) / sr - (on[-1] + 1) * 0.01))
    cnt = {}
    for s, n in zip(S, S[1:]):
        k = kind(s, n); s["pause"] = round(max(0.0, TARGET[k] - ht[s['id']][1] - ht[n['id']][0]), 2); cnt[k] = cnt.get(k, 0) + 1
    S[-1]["pause"] = 0.8
    sp.write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf-8")
    print("間の割り当て:", "／".join(f"{k} {TARGET[k]}秒×{v}" for k, v in cnt.items()), f"｜場面の中の長い無音を詰めた {cut}か所")


if __name__ == "__main__": main()

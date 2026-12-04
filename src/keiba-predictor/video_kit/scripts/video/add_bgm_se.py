# -*- coding: utf-8 -*-
"""
add_bgm_se.py — 完成したショート動画（ナレーション＋字幕入り）に BGM と効果音を足す（2026-11-02新規）
================================================================================
入力: shorts/{tag}_short.mp4（build_short.py の出力）＋ shorts/script_{tag}.json ＋ shorts/audio/{tag}_NN.wav
出力: shorts/{tag}_short.mp4 を BGM・SE入りで置き換える。元の版は shorts/_tmp/{tag}_voice.mp4 に残す。
効果音: 2026-12-04 から効果音ラボの素材（KVC_SE_LAB_DIR・既定 デスクトップ/効果音素材（動画用）・se-asset-setup-ss で落とす）を
        台本の中身で当てる（冒頭ゲート→馬・画像替わりシュッ・データ・赤字・聞き役の質問/驚き/感心・最後キラッ）。
        旧の合成音（シュッ／チャイム／ポン）は --se-synth。素材フォルダが無いときも合成音。横の本編も同じ（本編の普段の仕上げは templates/long/mix_long.py）。
BGM: assets/bgm（KVC_BGM_DIR） の曲を指定（声の邪魔にならないよう小さく、頭と終わりにフェード）。

使い方: python add_bgm_se.py <shorts/script_xxx.json> "<BGM名>.mp3" [--vol 0.10]
        [--bgm-lufs -26]   BGMの大きさを曲ごとの音量を測ってそろえる（声は約-17LUFS。--vol より優先）
        [--sevol 1.6]      効果音の大きさの倍率
        [--se-ding "file.mp3:開始秒:長さ秒"] [--se-pop "..."] [--se-whoosh "..."]  合成音の代わりに素材の一部を使う
        BGM名は絶対パスでもよい（例: KVC_SE_DIR の曲）。2026-11-15 追加
"""
from __future__ import annotations
import json, shutil, subprocess, sys, wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
BGM_DIR = Path(__import__("os").environ.get("KVC_BGM_DIR", "assets/bgm"))


def wav_sec(p):
    with wave.open(str(p), "rb") as w:
        return w.getnframes() / w.getframerate()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        print(r.stderr.decode("utf-8", "replace")[-1200:]); sys.exit("ffmpeg失敗")


def make_se(tmp: Path):
    whoosh, ding, pop = tmp / "se_whoosh.wav", tmp / "se_ding.wav", tmp / "se_pop.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=d=0.5:c=pink:a=0.6:r=48000",
         "-af", "highpass=f=500,lowpass=f=4500,afade=t=in:d=0.22,afade=t=out:st=0.22:d=0.28,volume=0.9", str(whoosh)])
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "aevalsrc='0.55*sin(2*PI*1318.5*t)*exp(-5*t)+0.35*sin(2*PI*1975.5*t)*exp(-6*t)':d=0.9:s=48000",
         str(ding)])
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "aevalsrc='0.7*sin(2*PI*(520+300*t)*t)*exp(-9*t)':d=0.5:s=48000", str(pop)])
    return whoosh, ding, pop


LAB = {  # 効果音ラボの素材（se-asset-setup-ss で落とす）: 名前 → (ファイル, 使う長さ秒, 音量)。音量 1.0 ≒ -18LUFS
    "gate":   ("11_競馬（ゲート・馬・レース）/keiba-start1.mp3", 1.6, 0.55),   # 冒頭: ゲートが開く
    "dash":   ("11_競馬（ゲート・馬・レース）/horse-dash1.mp3", 2.2, 0.30),    # 続けて馬が走り出す
    "shakin": ("15_ショート定番の演出/shakin1.mp3", 1.0, 0.45),                 # 冒頭の結論（軸候補・本命の名前）
    "swing":  ("16_シュッ・ドン・衝撃（場面転換）/punch-swing1.mp3", 0.6, 0.50), # 画像が変わる
    "jajean": ("01_強調・ファンファーレ/jajean1.mp3", 1.6, 0.45),              # 「指数1位は」「本命は」など主役の発表
    "data":   ("14_ボタン・UI（テロップ出し）/data-display1.mp3", 1.0, 0.45),  # 黄色の数字（データ）
    "warn":   ("14_ボタン・UI（テロップ出し）/warning1.mp3", 1.0, 0.35),       # 赤字（注意・消し）
    "q":      ("03_正解・不正解・クイズ/question1.mp3", 1.2, 0.45),            # 聞き役の質問「〜？」
    "shock":  ("04_ショック・驚き/shock1.mp3", 1.2, 0.45),                     # 聞き役の驚き「えっ」「！？」
    "uwaa":   ("12_歓声・拍手・お祝い/people-performance-uwaa1.mp3", 1.6, 0.30),  # 聞き役の感心「〜だね！」
    "end":    ("07_キラキラ・アクセント/shine1.mp3", 1.2, 0.35),                # 最後の場面
}


def lab_events(script, starts, total, lab_dir, tmp):
    """2026-12-04 採用（聴き比べB）: 台本の中身から効果音ラボの素材を当てる。近すぎる音（0.25秒以内）は後のほうを落とす"""
    import re
    cache = {}
    def f(name):
        if name not in cache:
            rel, du, _ = LAB[name]; o = tmp / f"se_lab_{name}.wav"
            run(["ffmpeg", "-y", "-loglevel", "error", "-t", str(du), "-i", str(lab_dir / rel), "-af",
                 f"loudnorm=I=-18:TP=-2,afade=t=out:st={max(du - 0.2, 0):.2f}:d=0.2", "-ar", "48000", "-ac", "2", str(o)])
            cache[name] = o
        return cache[name]
    def line_time(sc, st, sec, k):            # 字幕の k 行目が読まれるおよその時刻（文字数の比で割る）
        ls = [len(re.sub(r"</?[yr]>", "", x)) for x in sc["subtitle"]]
        return st + sec * sum(ls[:k]) / max(sum(ls), 1)
    raw = [("gate", 0.0), ("dash", 0.9)]
    ends = starts[1:] + [total]
    for i, (sc, st, en) in enumerate(zip(script["scenes"], starts, ends)):
        sec = en - st; sub = sc["subtitle"]; txt = "".join(re.sub(r"</?[yr]>", "", x) for x in sub)
        if i > 0 and sc["image"] != script["scenes"][i - 1]["image"]:
            raw.append(("swing", st - 0.15))
        if sc.get("speaker") == "fan":                  # 聞き役の一言
            if re.search(r"えっ|ええ|！？|!\?|うそ|まさか", txt): raw.append(("shock", st + 0.02))
            elif re.search(r"[！!]", txt):               raw.append(("uwaa", st + 0.05))   # 「〜だね！じゃあ2位は？」も感心のほう
            elif re.search(r"[？?]", txt):               raw.append(("q", st + 0.05))
            continue
        if i == len(script["scenes"]) - 1:
            raw.append(("end", st + 0.05)); continue
        y = next((k for k, x in enumerate(sub) if "<y>" in x), None)
        yd = next((k for k, x in enumerate(sub) if re.search(r"<y>[^<]*\d", x)), None)   # 黄色の中に数字＝データ
        r = next((k for k, x in enumerate(sub) if "<r>" in x), None)
        if i == 0:
            if y is not None: raw.append(("shakin", line_time(sc, st, sec, y)))
        elif re.search(r"1位|本命|軸候補|◎", txt) and i > 0 and sc["image"] != script["scenes"][i - 1]["image"]:
            raw.append(("jajean", st + 0.3))
        else:
            if yd is not None: raw.append(("data", line_time(sc, st, sec, yd)))
            if r is not None:  raw.append(("warn", line_time(sc, st, sec, r)))
    ev, last = [], -9
    for name, at in sorted(raw, key=lambda x: x[1]):
        if name != "dash" and at - last < 0.25: continue
        ev.append((f(name), max(at, 0), LAB[name][2])); last = at if name != "dash" else last
    return ev


def main():
    sp = Path(sys.argv[1]); bgm = BGM_DIR / sys.argv[2]
    vol = float(sys.argv[sys.argv.index("--vol") + 1]) if "--vol" in sys.argv else 0.10
    script = json.loads(sp.read_text(encoding="utf-8"))
    base = sp.parent; tag = sp.name.replace("script_", "").replace(".json", "")
    tmp = base / "_tmp"; tmp.mkdir(exist_ok=True)
    mp4 = base / f"{tag}_{script.get('out_suffix', 'short')}.mp4"       # 横の長尺は script の out_suffix で出力名を変える（2026-11-06）
    voice = tmp / f"{tag}_voice.mp4"
    if not voice.exists():
        shutil.copy2(mp4, voice)               # 声だけの版は常に元の入力にする（二重掛け防止）
    # 場面の開始時刻 = これまでの(音声長+0.45)の合計（build_short.py と同じ式）
    tj = base / f"{tag}_timing.json"     # 2026-11-20 build_video.py が書き出した時刻があれば、それを使う（対話は声の無音を詰めるので式が合わない）
    if tj.exists():
        tm = json.loads(tj.read_text(encoding="utf-8"))
        starts, total = [x["start"] for x in tm["scenes"]], tm["total"]
    else:
        t, starts = 0.0, []
        for sc in script["scenes"]:
            starts.append(t)
            t += wav_sec(base / "audio" / f"{tag}_{sc['id']:02d}.wav") + 0.45
        total = t
    whoosh, ding, pop = make_se(tmp)
    opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    sevol = float(opt("--sevol") or 1.0)
    def ext_se(spec, name):                     # "path:開始:長さ" → 切り出して-16LUFS前後にそろえた wav
        f, st, du = spec.rsplit(":", 2); o = tmp / f"se_ext_{name}.wav"
        run(["ffmpeg", "-y", "-loglevel", "error", "-ss", st, "-t", du, "-i", f, "-af",
             f"loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:d=0.01,afade=t=out:st={max(float(du) - 0.15, 0):.2f}:d=0.15", "-ar", "48000", "-ac", "2", str(o)])
        return o
    if opt("--se-whoosh"): whoosh = ext_se(opt("--se-whoosh"), "whoosh")
    if opt("--se-ding"): ding = ext_se(opt("--se-ding"), "ding")
    if opt("--se-pop"): pop = ext_se(opt("--se-pop"), "pop")
    if opt("--bgm-lufs"):                        # 曲の音量を測って、ねらいの大きさになる倍率を決める
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-t", "90", "-i", str(bgm), "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True)
        import re as _re
        L = float(_re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr.decode("utf-8", "replace"))[-1])
        vol = round(10 ** ((float(opt("--bgm-lufs")) - L) / 20), 3)
        print(f"   BGM {L} LUFS → {opt('--bgm-lufs')} LUFS（倍率 {vol}）")

    ev = []
    lab_dir = Path(__import__("os").environ.get("KVC_SE_LAB_DIR", str(Path.home() / "Desktop" / "効果音素材（動画用）")))
    if "--se-synth" not in sys.argv and (lab_dir / "11_競馬（ゲート・馬・レース）" / "keiba-start1.mp3").exists():
        # 2026-12-04 ユーザー「本編もこの新しい方の効果音で」→ 横の本編（out_suffix あり）も同じ
        # 2026-12-04 ユーザーが聴き比べで「B（効果音ラボの素材）にしましょう」→ 既定にした。旧の合成音は --se-synth
        ev = [(f, at, v / sevol) for f, at, v in lab_events(script, starts, total, lab_dir, tmp)]   # 素材は LAB の音量そのまま（--sevol は掛けない）
        for f, at, v in ev: print(f"   SE {at:6.2f}s {f.stem.replace('se_lab_', '')}")
        files = list(dict.fromkeys(f for f, _, _ in ev))
    else:
        # 旧: 場面切り替え(2場面目以降)=シュッ ／ データ場面(tagに「データ」)=開始0.25秒後にチャイム ／ 最終場面=ポン
        for i, (sc, st) in enumerate(zip(script["scenes"], starts)):
            if i > 0:
                ev.append((whoosh, max(st - 0.12, 0), 0.55))
            if "データ" in " ".join(sc["subtitle"]) or sc["image"].endswith(("_2.png", "_3.png", "_4.png")):
                ev.append((ding, st + 0.28, 0.5))
        ev.append((pop, starts[-1] + 0.05, 0.6))
        files = [whoosh, ding, pop]

    ins = ["-i", str(voice), "-stream_loop", "-1", "-i", str(bgm)]     # 2026-11-07: BGMが動画より短い（60秒の曲・5分の長尺）ときは繰り返す
    for f in files:
        ins += ["-i", str(f)]
    idx = {f: n + 2 for n, f in enumerate(files)}
    fc = [f"[1:a]atrim=0:{total + 1:.2f},asetpts=PTS-STARTPTS,volume={vol},"
          f"afade=t=in:d=1.2,afade=t=out:st={max(total - 2.5, 0):.2f}:d=2.4[bgm]"]
    labels = ["[0:a]", "[bgm]"]
    for n, (f, at, v) in enumerate(ev):
        fc.append(f"[{idx[f]}:a]adelay={int(at * 1000)}|{int(at * 1000)},volume={v * sevol:.2f}[se{n}]")
        labels.append(f"[se{n}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[a]")
    out = tmp / f"{tag}_mix.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error"] + ins + ["-filter_complex", ";".join(fc),
         "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out)])
    shutil.move(str(out), str(mp4))
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4)],
                       capture_output=True, text=True).stdout.strip()
    print(f"✅ {mp4.name}  {float(d):.1f}秒  BGM={bgm.name} vol={vol}  SE {len(ev)}個")


if __name__ == "__main__":
    main()

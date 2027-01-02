# -*- coding: utf-8 -*-
"""画面・概要欄に【作る側の言葉】（つかみ・フック・聞き役 など）が出ないかを見る（2026-12-30 ユーザー「つかみって書いてあるのはどうなの」「仕組みから直して」）
使い方: python3 screen_words_check.py <plan.json | 台本.json | 概要欄.txt> …   見つかったら終了コード 1
言葉の一覧＝templates/motion/src/ng_words.json（書き出しも同じ一覧で止まる）。言葉を足すのはそこだけ
"""
import json, re, sys
from pathlib import Path
NG = json.loads((Path(__file__).resolve().parents[2] / "templates/motion/src/ng_words.json").read_text(encoding="utf-8"))
SKIP = {"speaker", "who", "screen", "src", "clip", "image"}  # 画面に字として出ない項目


def check(obj, name=""):
    bad = set()
    def hit(t, kind, where):
        for w, alt in NG[kind].items():
            if w != "_説明" and w in t:
                bad.add(f"{name} {where}「{t[:24]}」の「{w}」→ {alt}")
    def walk(v, key="", up=""):
        if isinstance(v, str):
            if key in ("chapter", "title") or up in ("done", "chapters"):
                hit(v, "見出し", "見出し")
            if key not in SKIP:
                hit(v, "どこでも", "画面")
        elif isinstance(v, list):
            for x in v: walk(x, key, key if key in ("done", "chapters") else up)
        elif isinstance(v, dict):
            for k, x in v.items(): walk(x, k, up)
    if isinstance(obj, str):
        for l in obj.splitlines():
            if re.match(r"\s*\d+:\d\d\s", l): hit(l, "見出し", "目次")
            hit(l, "どこでも", "概要欄")
    else:
        walk(obj)
    return sorted(bad)


if __name__ == "__main__":
    bad = []
    for f in sys.argv[1:]:
        t = Path(f).read_text(encoding="utf-8")
        bad += check(json.loads(t) if f.endswith(".json") else t, Path(f).name)
    for b in bad: print("NG", b)
    if not bad: print("作る側の言葉はありません")
    sys.exit(bool(bad))

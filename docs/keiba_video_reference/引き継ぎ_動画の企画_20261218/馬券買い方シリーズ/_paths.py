"""データの場所（2026-12-18・内田さんへ引き継ぐために1か所にまとめた）
KEIBA_KP＝予想AIの置き場（data/ と scripts/ がある所）。指定が無ければ 開発1 の src/keiba-predictor。
内田さんの手元では、引き継ぎで渡した keiba-lite/ を指す: export KEIBA_KP=<keiba-lite の場所>
"""
import os
_HERE = os.path.dirname(os.path.abspath(__file__))
KP = os.path.abspath(os.environ.get("KEIBA_KP") or os.path.join(_HERE, *([".."] * 5), "src", "keiba-predictor"))
D = os.path.join(KP, "data", "jvlink_v3")

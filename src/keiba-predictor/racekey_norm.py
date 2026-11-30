# -*- coding: utf-8 -*-
"""racekey_norm.py — レース名を「同じレースなら同じ鍵」にそろえる（2026-12-01 新設）

きっかけ: JRA-VAN 時代の成績は「アルテミスステークス」「東京中日スポーツ杯武蔵野ステークス」、Web 時代（netkeiba・Yahoo）は「アルテミスS」「武蔵野S」。
  ev_engine の「このレース 脚質／枠／年齢／前走クラス／人気帯／斤量帯」の6つの特徴量はレース名で過去を引くので、Web 版では特別・重賞の半分（85種類中45）が引けていなかった。
  JRA-VAN 時代の中でも、年によって冠（スポンサー名）や記念の後書きが付いて、同じレースが別の鍵に割れていた。
やること: 全角→半角／回数・かっこを落とす（春・秋・2歳などの区別は残す）／ステークス→S・カップ→C などの略し方をそろえる／先頭の冠（◯◯賞・◯◯杯）を落とす／個別の別名表。
  python racekey_norm.py     # 蓄積DBの名前で点検（まとまった名前・Web時代の名前が過去に見つかるか）
"""
import re, unicodedata

GENERIC = re.compile(r"新馬|未勝利|\d勝クラス|\d+万|歳以上|オープン$|^$")
ABBR = (("チャンピオンシップ", "チャンピオンS"), ("ジュベナイルフィリーズ", "ジュベナイルF"), ("ステークス", "S"), ("ハンデキャップ", "H"), ("ジャンプ", "J"), ("トロフィー", "T"), ("カップ", "C"), ("ダッシュ", "D"))
ALIAS = {"アメリカジョッキークラブC": "AJCC", "アメリカJCC": "AJCC", "東京スポーツ杯2歳S": "東スポ杯2歳S", "農林水産省賞典小倉記念": "小倉記念", "農林水産省賞典函館記念": "函館記念", "農林水産省賞典新潟記念": "新潟記念",
         "農林水産省賞典中山大障害": "中山大障害", "農林水産省賞典阪神スプリングJ": "阪神スプリングJ", "ジャパンC": "ジャパンC", "ジャパン・オータムインターナショナルロンジン賞ジャパンC": "ジャパンC",
         "東京優駿": "日本ダービー", "優駿牝馬": "オークス", "KBSファンタジーS": "ファンタジーS", "報知杯弥生賞ディープインパクト記念": "弥生賞", "弥生賞ディープインパクト記念": "弥生賞", "皐月賞トライアル弥生賞": "弥生賞",
         "報知弥生ディープ記念": "弥生賞", "サウジアラビアロイヤルC": "サウジアラビアRC", "サウジアラビアRC": "サウジアラビアRC", "ニュージーランドT": "NZT", "ニュージーランドトロフィー": "NZT",
         "ラジオNIKKEI杯京都2歳S": "京都2歳S", "TV西日本北九州記念": "北九州記念", "テレビ西日本賞北九州記念": "北九州記念", "LジョッキーC": "ライトニングジョッキーC"}
KEEP = re.compile(r"^(天皇賞|朝日杯|毎日杯|共同通信杯|東京新聞杯|中日新聞杯|神戸新聞杯|京都新聞杯|アルゼンチン共和国杯|デイリー杯|京王杯|東スポ杯|ラジオNIKKEI賞|CBC賞|きさらぎ賞|シンザン記念|フェアリーS|日経賞|日経新春杯|青葉賞|皐月賞|菊花賞|桜花賞|秋華賞|弥生賞|目黒記念|鳴尾記念|関屋記念|クイーン賞)")


def racekey(name):
    n = unicodedata.normalize("NFKC", str(name or ""))
    n = re.sub(r"第\d+回", "", n)
    n = re.sub(r"[\(（]\s*(春|秋)\s*[\)）]", r"\1", n)                 # 天皇賞（春）／（秋）は別のレース
    n = re.sub(r"[\(（].*?[\)）]|\s|・", "", n)
    # 「ジャパンカップ2025年ロンジンワールドベストレース受賞記念」は3勝クラスの記念レース（ジャパンカップとは別）＝後ろを落とさない
    for a, b in ABBR:
        n = n.replace(a, b)
    n = ALIAS.get(n, n)
    if not KEEP.match(n):                                             # 先頭の冠を落とす（残りが4文字以上・数字で始まらない・レース名らしい終わり方のときだけ）
        m = re.match(r"^.{2,}?(?:賞|杯)(?!典)(.{4,})$", n)
        if m and not m.group(1)[0].isdigit() and re.search(r"(S|C|H|T|D|J|記念|賞|杯|レビュー|オールカマー|マイル|特別)$", m.group(1)):
            n = m.group(1)
    n = ALIAS.get(n, n)
    return None if (not n or GENERIC.search(n)) else n


if __name__ == "__main__":
    import collections, glob, json, os, sys
    sys.stdout.reconfigure(encoding="utf-8")
    D = os.path.expanduser("~/Desktop/競馬予想レポート/daily_pdca/db")
    old, new = collections.defaultdict(collections.Counter), collections.Counter()
    sig = collections.defaultdict(collections.Counter)
    for y in range(2016, 2027):
        for r in json.load(open(D + f"/history_target/results_{y}.json", encoding="utf-8")):
            if r.get("馬番") == 1 and not str(r.get("距離") or "").startswith("障"):
                k = racekey(r.get("レース名"))
                if k:
                    old[k][re.sub(r"第\d+回|\s", "", unicodedata.normalize("NFKC", r["レース名"]))] += 1
                    sig[k][(r["競馬場"], r["距離"])] += 1
    for f in sorted(glob.glob(D + "/history_web/results_web_*.json")):
        for r in json.load(open(f, encoding="utf-8")):
            if r.get("馬番") == 1:
                k = racekey(r.get("レース名"))
                if k:
                    new[k] += 1
    mg = {k: v for k, v in old.items() if len(v) > 1}
    print("過去の鍵", len(old), "／名前が2つ以上まとまった鍵", len(mg))
    for k, v in sorted(mg.items(), key=lambda x: -sum(x[1].values()))[:400]:
        if len({a for a in v}) > 1 and "-v" in sys.argv:
            print("  ", k, "←", dict(v), "｜", dict(sig[k].most_common(3)))
    sus = [(k, dict(v), dict(sig[k].most_common(4))) for k, v in mg.items() if len(sig[k]) >= 3 and sig[k].most_common(1)[0][1] < 0.6 * sum(sig[k].values())]
    print("まとまった鍵のうち、競馬場・距離がばらつくもの（要確認）", len(sus))
    for s in sus[:40]:
        print("  ", s)
    miss = [k for k in new if k not in old]
    print("Web時代の鍵", len(new), "／過去に見つかる", len(new) - len(miss), "／見つからない", len(miss), miss)

# 【馬券 買い方】シリーズの道具（アスメシ競馬・2026-12-08〜）

## 🔴 いずれ内田さんに渡す前提で作る（清水さん 2026-12-11）

> 「ある程度チャンネルが続いてきたら内田さんに全部投げようと思うので、そしたらその①（馬券の買い方）の方も全部内田さんに渡そうかなと思ってます。だから一応引き継げる前提で動いてほしい」

- 道具はこのフォルダの中で読み込みが完結する形にする。Mac だけ・清水さんの手元だけで動く書き方（絶対パス・output の中の別の道具を読む）を足さない
- 手でやった工程・判断（読み替え・切った場面・言わないと決めたこと）は、その回のうちに README の手順か keiba-video-creator-ss（SKILL.md・CHANGES.md）に書く。内田さんの手元のスキルにも CHANGES.md で届く形にする
- 各回の成果物には `データ/`（集計の道具と結果の json）・`台本と画像/`（make_script.py・指示文・画像）を必ず置く。次の回は前の回の成果物を写して作る
- ✅（2026-12-18 下の「内田さん・大林さんの手元で動かす」で解決）渡すときの一番の壁＝集計の元データ。道具は `src/keiba-predictor/data/jvlink_v3` を読むが、horses.jsonl は約2.8GB（races 約206MB・payoffs 約37MB）で、内田さんの手元には JV-Link の生データが無い（2026-11-18 清水さん「昔の何ギガみたいなめちゃくちゃでかいやつはいらない」）。渡すときは、道具が使う列だけを抜いた軽い版を作る。AI の回（analyze_*_ai.py・analyze_aibet.py）は能力モデル exp_abl_20250701 も要る

## 🟢 内田さん・大林さんの手元で動かす（2026-12-18 に引き継ぎ）

- 道具はデータの場所を `_paths.py` の1か所で決める。手元では、引き継ぎで渡した `keiba-lite/` を環境変数で指す：
  `export KEIBA_KP=<keiba-lite の場所>` → `OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_umaren.py`
- keiba-lite の中身＝JV-Link の過去データ（1996-01〜2026-04-08・中央も地方も海外も入っている）のうち道具が使う列＋騎手・調教師・馬名など。
  `data/jvlink_v3/` races.jsonl（レース）・horses.jsonl（1頭ずつの成績）・payoffs.jsonl（全券種の払い戻し）・odds.jsonl（ワイドのオッズだけ）。AI の回の分＝`data/features_v2.csv`（2025-07〜2026-03 の評価用）・`data/models/exp_abl_20250701_*`（AI の能力モデル）・`scripts/`
- 渡す前に、開発1の元データと軽い版で 馬連・危ない1番人気のサイン・AI・ワイド の4本を流し、結果の json が1文字も違わないのを確かめた（2026-12-18）
- 数え方の注意：中央は venue_code 01〜10（それ以外は地方・海外）。track_cd 51 以上は障害。人気・オッズは確定（締切）の値。2026-04-09 以降のデータは入っていない
- 新しい題材を数えるときは、近い道具を写して書き換える（例「〇〇騎手だけ買い続けたら」＝horses.jsonl の kisyu で絞り、payoffs.jsonl の tansho・fukusho で払い戻しを足す）
- 大林さんのシリーズ「〇〇だけ買い続けたら」の道具＝`analyze_dake.py`（騎手ごと・G1だけ。1996年〜の JRA 全レース。一番大きい当たり1回を外した回収率も出す）。元データと軽い版で結果が一致するのを確かめた（2026-12-18）。並びと数字は引き継ぎ書「3-B」と案件ファイル
- 3つ目のシリーズ「重賞を数える」（ヨルの競馬が見本・手の空いた方が担当）の道具＝`analyze_juushou.py`。`RACE=有馬記念` のように重賞の名前を渡すと、本番の30年分（人気・枠・年齢・前走・前走の位置）と、同じコースの全部のレース（内外×前走で前に行ったか）を数える（2026-12-20）。並びと数字は引き継ぎ書「3-C」

経緯・決めたこと・各回の数字は `docs/active-tasks/マーケティング/チーム/アスメシ競馬.md`（「2026-12-08 「的中率90%」の動画が伸びている」以降）。ここは道具だけ。

## 1本の作り方（2026-12-08 に4本作った流れ）

1. 作業フォルダ `output/asumeshi_<tag>/` を作り、そこで集計する（結果の json は OUT_DIR か今いるフォルダに書く。hokan には書かない）
   - `python3 <この場所>/analyze_umaren.py` など。AI を使うものも同じ形で `OUT_DIR=<作業フォルダ> python3 <この場所>/analyze_ai.py`（データの場所は `_paths.py`／`KEIBA_KP`）
2. 台本 `output/asumeshi_<tag>/long/make_script.py`（前の回の成果物 `台本と画像/make_script.py` を写して書き換える）→ `dialog_check.py` が OK まで
3. 画像の指示文 `make_prompts.py`（前の回のものを写す）。見た目の参照＝`成果物/マーケティング/チーム/アスメシ競馬/馬券買い方シリーズ_共通/style_ref.png`（90%の回のコマ）・サムネは同じ場所の `hit.jpg`
4. 画像は chatgpt-image-devtools-ss の regen_missing.py（専用タブ・1枚ずつ）。声は keiba-video-creator-ss の tts_chunks.js → split_chunks.py → atempo 1.25
5. 🔴 声の検品は省かない：kana_scenes.py を全場面。Gemini がかたまりの最後に台本に無い文を足す・次の場面の頭が前に入る、が1本に1〜3回あった（SKILL.md ④の ★）
6. build_video.py → make_bgm_sections.py → mix_long.py（画像を作り直して組み直したら、mix_long.py は声入りの控えを自動で作り直す＝2026-12-10 に直した。古い写しの mix_long.py なら _tmp/<tag>_voice.mp4 を消してから）（前の回のものを写して SONG と KIND を書き換える。BGM と効果音の場所は KVC_BGM_DIR・KVC_SE_DIR＝OneDrive の `Claude作業データ/_共通素材/BGM`・`効果音`）
7. `make_meta.py <tag> <投稿用/YouTubeメタデータ.txt>`（tag ごとの題名・目次の見出しをこのファイルに足す）
8. 成果物 `20YYMMDD_<題材>_AI検証/` に 投稿用/・データ/・台本と画像/ を置く → 投稿が済んだら `output/asumeshi_<tag>/` を消す（成果物は Windows の毎晩の退避で SSD へ移る）

## 道具

| ファイル | 何を数える |
|---|---|
| analyze_dake.py | 「〇〇だけ買い続けたら」：騎手ごと（1000回以上）・注目の騎手の年ごと・G1の人気ごと／年ごと／1-2-3番人気の3連単。1996年〜の JRA（障害も含む）→ results_dake.json |
| analyze_juushou.py | 「重賞を数える」：RACE=<重賞の名前>（races の race_name と完全一致）・FROM=<始まりの年>。本番の人気／枠／内外／年齢／性別／前走のレース／前走の着順／前走の4角／距離の変わり／勝ち馬の一覧＋同じコースの内外×前走の4角 → results_juushou_<名前>.json |
| analyze_aibet.py | AI の順位どおりと人気どおりを券種ごとに比べる（学習外 2025-07〜2026-03）。`load_pay` はほかの道具も使う |
| analyze_umaren.py | 馬連（人気の組・流し・ボックス・1番人気のオッズ別） |
| analyze_ai.py | AI の穴を馬連の相手に・AI が1番人気を低く見たとき |
| analyze_fav.py / analyze_signs.py | 危ない1番人気（条件ごとの3着内率・サインの数） |
| analyze_over100.py | 7券種×人気の組 448通り（＋1番人気のオッズ5段階）で100%超えが続くか |
| analyze_worst.py | よくある買い方のワースト（総流し・大穴を全部・穴どうし） |
| analyze_wide.py | ワイドの必勝法4つ（12/3 のワイドの回） |
| analyze_ana.py / analyze_ana_ai.py | 穴（6番人気以下）の人気別・来やすいレース・前走の負け方（10年）／AIの穴と人気順の穴（学習外）。穴の5つの理由の回（12/10） |
| check_fav_fuku_streak.py | 90%の回の「最大2連敗」を時系列で数え直す（コメントの質問・2026-12-11） |
| make_meta.py | YouTube のタイトル・概要欄・目次・タグ |

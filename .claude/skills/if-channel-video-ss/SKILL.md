---
name: if-channel-video-ss
description: 「もしも」チャンネル（記憶を持ったまま過去の日本に戻れたら・成り上がり）の本編動画を作る・直す。SVG の部品を Remotion で動かす形（生成した絵は使わない）。台本→声（まとめ読み＋主要キャラは別の声）→章ごとの画面→分けて書き出し→BGM・効果音入りの1本、までと、できた動画の一部分だけを直してつなぎ直す手順。「もしもの動画」「過去に戻れたらの動画」「IFチャンネル」「1985年の動画を直して」「この場面を直して」と言われたときに使う。
---

# if-channel-video-ss — 「もしも」チャンネルの本編を作る・直す

道具は `src/if-channel/`。作り方の記録は `docs/if_channel/作り方_動く部品の版_20270102.md`、
チャンネルの設計は `docs/if_channel/チャンネル設計_過去に戻れたら_v1.md`、
人物の型の根拠は `docs/if_channel/リサーチ_日本で回っている人物のタッチ_20270102.md`。作る前に読む。

## 決まり（ユーザーの指示）

- 主人公は「平均か、そのちょっと下」。相棒（からかい役）・繰り返しのネタ・一度すべて失う・ひねった結論
- 人物は白く丸い顔・点の目・鼻なし・ほおの赤み。背景は小物で濃く埋める。字幕は必ず出す
- 縦書きの値段は漢数字（六五〇円）。横書きの札だけ算用数字
- 実在の製品・看板・他チャンネルの目印に似せない
- 声は1行ずつ作らない。まとまりを大きく作って切り出す（1日の回数の上限がある・日本時間17:00に戻る）
- 主要キャラだけ別の声。小さな役は語りがかぎかっこを読み分ける
- 成果物（字幕・概要欄）に作る側の言葉を書かない
- 史実の数字は `docs/if_channel/ep<番号>_<年>/史実と計算_*.md` に出典つきで残す。作り話の数字（所持金・商売のもうけ）は「独自の見積もり」と概要欄に書く

## ファイルの場所（1本目 ep01 の例）

| 場所 | 中身 |
|---|---|
| `docs/if_channel/ep01_1985/台本_ep01_v2.md` | 台本（正本） |
| `src/if-channel/ep01/script_<章>.json` | 章ごとの語り（`scenes[].id`＝行番号・`chapters`・`gaps`＝行のあとの間・`speakers.narrator`） |
| `src/if-channel/ep01/make_cv.py` | キャラの声にする行の表 `WHO` |
| `src/if-channel/ep01/se_plan.json` | 効果音の配置 `[章, 行, 基準, ずらすコマ, ファイル, 音量]` |
| `src/if-channel/ep01/finish.py` | 連結・BGM（`BGM` の表）・効果音・音量そろえ |
| `src/if-channel/src/ep01<章>.tsx` | 章ごとの画面（場面の部品と、最後の `cuts`＝カット割り・`nw`＝純資産の札） |
| `src/if-channel/src/parts.tsx`・`shokudo.tsx`・`kit.tsx`・`people.tsx`・`land.tsx`・`charts.tsx` | 共通の部品（人物・食堂・字幕と札・通行人・土地と銀行員・グラフ） |
| `src/if-channel/out/` | 章ごとの動画 `ep01_<章>.mp4` と完成版 `ep01_full.mp4`（git には入れない） |

声の音声ファイル（`ep01/audio`・`_raw`・`_chunks`・`public/voice_*.wav`）と `out/` は git に入れていない。
別の端末で直すときは、下の「声を作る」からやり直す。

## できた動画の一部分だけを直す（いちばんよく使う）

全部を作り直さない。直す章だけ作り直して、最後につなぎ直す。作業は `src/if-channel` で行う。

### 1. 見た目だけ直す（文字・位置・絵・動き）

1. 直す章の `src/ep01<章>.tsx` を開く。場面は `// 3. 〜` のような見出しつきの部品。
   時刻は `S(行番号)`（その行の声の頭のコマ）・`E(行番号)`（終わり）・`Q(行番号)`（キャラの声の頭）で書いてある
2. 直したら確かめる: `bash ep01/preview.sh <章>` → `out/ks_<章>.jpg`（各行の終わりのコマの一覧）を見る
3. 書き出す: `python ep01/render.py <章> --redo`、続けて `python ep01/render.py <章>` を「完成」と出るまで繰り返す（1回＝1500コマ・約4分）
4. つなぎ直す: `python ep01/finish.py`（約8分）

### 2. せりふ・語りの文を直す

1. `docs/.../台本_*.md` と `ep01/script_<章>.json` の両方を直す
2. その章の声を作り直す（下の「声を作る」の 1〜3。キャラのせりふなら `make_cv.py` から）
3. `python ep01/build_tl.py <章>` → 行の長さが変わるので、上の「見た目だけ直す」の 2〜4 を必ずやる

### 3. 声だけ直す（読み間違い・声の高さ・キャラの声を替える）

- 読み間違い: 台本の字をひらがなにする等で直し、その章をまとめ読みし直す
- キャラの声を替える: `make_cv.py` の `speakers` の `voice`・`style` を直す → `node tts_chunks.js script_cv.json --byimage=0 --only=<チャンク番号>`（話し手ごとに1チャンク）→ 切り分け → 関係する章を `build_tl.py` → 書き出し直し
- 切れ目がずれた（前の行の言葉が入っている）: `python split_chunks.py script_<章>.json <チャンク>:<境目>:-1`（+1 で後ろへ）

### 4. 効果音・BGM だけ直す（書き出し直しは不要）

- 効果音: `ep01/se_plan.json` の行を足す・消す・音量を変える。素材は `assets/se`
- BGM: `ep01/finish.py` の `BGM`（章のまとまり→曲）。曲は `output/shared-bgm`。歌入りは使わない。全体の大きさは `volume=-15dB` の所
- 先に音だけ聞く: `python ep01/finish.py --audio` → `out/_mix.wav`
- 決まったら `python ep01/finish.py`

### 5. 間（行と行のあいだ）を直す

`script_<章>.json` の `"gaps": {"行番号": 秒}` → `build_tl.py <章>` → 書き出し直し → `finish.py`

## 新しい回を作る

1. 台本（`docs/if_channel/ep<番号>_<年>/`）と史実の表を作る。約14分・章10個前後
2. `src/if-channel/ep<番号>/` を作り、章ごとの `script_<章>.json` を置く（ep01 を写す）
3. 声を作る
   1. 語り: `node src/keiba-predictor/video_kit/scripts/tts/tts_chunks.js script_<章>.json --byimage=0`（章ごとに1回）
   2. キャラ: `python make_cv.py` → `node .../tts_chunks.js script_cv.json --byimage=0`（話し手ごとに1回）
   3. 切り分け: `PYTHONIOENCODING=utf-8 python src/keiba-predictor/video_kit/scripts/audio/split_chunks.py script_<章>.json`（cv も）
   4. `python build_tl.py <章>` → `public/voice_<章>.wav`・`timeline_<章>.json`。「★速い」は目安（まとめ読みは1行ずつより速く読む）
   5. キャラの声は文字起こし（faster-whisper）で台本と見比べる。切れ目のずれはここで見つかる
4. 章ごとの画面 `src/ep<番号><章>.tsx` を組む。共通の部品を使い、場面だけ書く
5. `bash preview.sh <章>` で一覧を見て直す。よく出る粗:
   - 札・吹き出しが純資産の札（左上）や顔に重なる
   - 画面の下からのぞく人物の顔が字幕に隠れる（人物は `y=1080〜1120`・`s=1.2〜1.35` くらいまで）
   - 濃い色の `Big` は字がつぶれる → `Tag` にする
   - グラフの端の目盛りの字が切れる → 位置を 0.07〜0.93 の内側に
   - 左右を裏返した人物が持つ物の字が裏返る
6. `python render.py <章>` を章ごとに繰り返す → `python finish.py` → 長さ・音量（-15 LUFS 前後）・数か所の画面と声の合い方を確かめる
7. サムネは `src/thumb.tsx` を写して作る。題名・概要欄は `公開素材_*.md`（目次の時刻は `finish.py` が出す）

## 落とし穴

- 長い書き出しを裏に回して待つと、メモリ不足で自動で止められる → `render.py` で分けて前面で回す。待つときも進み具合を見に行く
- 声が想定より短い行で時間の計算が止まることがあった → `kit.tsx` の `ip` は区間が0でも止まらないようにしてある。自前で `interpolate` を書かない
- 書き出しのあと `%TEMP%` に `remotion-*` が数GB溜まる → 書き出しが終わってから消す
- `render.py` は完成した章があると何もしない。作り直すときは `--redo`
- ChatGPT・Gemini の画像生成はこの形では使わない（ログインが切れていても作れる）

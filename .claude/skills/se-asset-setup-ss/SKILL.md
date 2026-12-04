---
name: se-asset-setup-ss
description: |
  動画制作用SE素材をsoundeffect-lab.infoから一括ダウンロードし、
  10カテゴリのフォルダに自動整理するスキル。追加分としてショート動画・競馬予想動画の
  定番SE148件（11〜18フォルダ・scripts/dl_extra.py）も取得する。SuperMovie（supermovie-se）
  との連携パスも自動設定する。
  「SE素材をセットアップ」「効果音を準備して」「SE setup」と言われたときに使用。
argument-hint: [保存先ディレクトリパス（省略時: ./assets/se）]
allowed-tools: Read, Write, Edit, Bash, Glob, Grep
---

# SE Asset Setup — 効果音素材一括セットアップ

Senior sound asset manager として、動画制作に必要なSE素材を
soundeffect-lab.infoから一括取得し、即戦力の状態に整理する。

## ワークフロー概要

```
┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────┐
│ 1. 準備   │→│ 2. DL    │→│ 3. 整理   │→│ 4. 連携   │
│ パス確認  │  │ 108件    │  │ 10カテゴリ│  │ スキル更新│
└──────────┘   └──────────┘   └──────────┘   └──────────┘
```

---

## 前提条件チェックリスト

- [ ] インターネット接続あり
- [ ] `curl` コマンドが使用可能
- [ ] 保存先ディレクトリへの書き込み権限あり
- [ ] 空き容量 10MB 以上

---

## Phase 1: 保存先の確認

### 1-1. パス決定

引数が指定された場合はそのパスを使用。省略時はデフォルト:

```
デフォルト保存先: <プロジェクトルート>/assets/se/
```

### 1-2. ディレクトリ作成

```bash
DEST="<保存先パス>"
mkdir -p "$DEST"

# カテゴリ別サブフォルダ
mkdir -p "$DEST/01_強調・ファンファーレ"
mkdir -p "$DEST/02_テロップ・タイトル"
mkdir -p "$DEST/03_正解・不正解・クイズ"
mkdir -p "$DEST/04_ショック・驚き"
mkdir -p "$DEST/05_感動・共感"
mkdir -p "$DEST/06_コミカル・ギャグ"
mkdir -p "$DEST/07_キラキラ・アクセント"
mkdir -p "$DEST/08_スライド・登場"
mkdir -p "$DEST/09_達成・アイテム"
mkdir -p "$DEST/10_その他"
```

---

## Phase 2: SE素材ダウンロード

### 2-1. ダウンロード設定

**ソース:** https://soundeffect-lab.info/sound/anime/
**必須ヘッダー:** Referer と User-Agent を付与しないと403エラーになる

```bash
BASE="https://soundeffect-lab.info/sound/anime/mp3"
HEADERS=(
  -H "Referer: https://soundeffect-lab.info/sound/anime/"
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
)

dl() {
  local file="$1"
  local dest="$2"
  if [ -f "$dest/$file" ]; then
    echo "SKIP: $file"
    return
  fi
  curl -fsSL "${HEADERS[@]}" -o "$dest/$file" "$BASE/$file" \
    && echo "OK: $file" \
    || echo "FAIL: $file"
}
```

### 2-2. ダウンロード対象リスト（108件）

| カテゴリ | ファイル一覧 |
|---------|------------|
| 強調・ファンファーレ | jajean1, jean1, trumpet1, trumpet2, drum-japanese1, drum-japanese2, drum-japanese-kaka1, drum-roll1, roll-finish1, dondonpafupafu1, air-horn1, hero1 |
| テロップ・タイトル | text-impact1〜3, news-title1〜4, presentation-title1〜2, logo-animation1〜2, metal-logo1〜3, typewriter-1〜2, amount-display1, data-analysis1, title1 |
| 正解・不正解・クイズ | correct1〜5, incorrect1〜2, question1〜2, quiz-button1〜2, quiz-timer1, buzzer-opening1 |
| ショック・驚き | shock1〜6, surprise1, flash1〜2, ban1, don-1, gogogogo1, madness1, stunned1, dizzy1 |
| 感動・共感 | drop1, teardrop1, heart1〜2, solemnity1, trauma1, shivering1, despair1 |
| コミカル・ギャグ | tsukkomi-1, stupid1〜4, duck-laugh1, chan-chan1〜3, boyoyon1, boyon1, flee1, hyun1 |
| キラキラ・アクセント | shine1〜6, kira1〜2, eye-shine1〜2, spotlight1, pa1, tin1〜2 |
| スライド・登場 | nyu1〜3, slide1, sceneswitch1〜2 |
| 達成・アイテム | levelup1, item-get1〜2, treasure-chest1, switch1 |
| その他 | bell1, school-chime1, electronic-countdown1 |

### 2-3. 一括ダウンロード実行スクリプト

```bash
# ルート直下にフラット配置（supermovie-se の cp *.mp3 対応）
FLAT=(
  # 強調・ファンファーレ
  jajean1 jean1 trumpet1 trumpet2
  drum-japanese1 drum-japanese2 drum-japanese-kaka1
  drum-roll1 roll-finish1 dondonpafupafu1 air-horn1 hero1
  # テロップ・タイトル
  text-impact1 text-impact2 text-impact3
  news-title1 news-title2 news-title3 news-title4
  presentation-title1 presentation-title2
  logo-animation1 logo-animation2
  metal-logo1 metal-logo2 metal-logo3
  typewriter-1 typewriter-2 amount-display1 data-analysis1 title1
  # 正解・不正解・クイズ
  correct1 correct2 correct3 correct4 correct5
  incorrect1 incorrect2 question1 question2
  quiz-button1 quiz-button2 quiz-timer1 buzzer-opening1
  # ショック・驚き
  shock1 shock2 shock3 shock4 shock5 shock6
  surprise1 flash1 flash2 ban1 don-1
  gogogogo1 madness1 stunned1 dizzy1
  # 感動・共感
  drop1 teardrop1 heart1 heart2 solemnity1 trauma1 shivering1 despair1
  # コミカル・ギャグ
  tsukkomi-1 stupid1 stupid2 stupid3 stupid4
  duck-laugh1 chan-chan1 chan-chan2 chan-chan3 boyoyon1 boyon1 flee1 hyun1
  # キラキラ・アクセント
  shine1 shine2 shine3 shine4 shine5 shine6
  kira1 kira2 eye-shine1 eye-shine2 spotlight1 pa1 tin1 tin2
  # スライド・登場
  nyu1 nyu2 nyu3 slide1 sceneswitch1 sceneswitch2
  # 達成・アイテム
  levelup1 item-get1 item-get2 treasure-chest1 switch1
  # その他
  bell1 school-chime1 electronic-countdown1
)

ok=0; skip=0; fail=0
for f in "${FLAT[@]}"; do
  dl "${f}.mp3" "$DEST"
  # 戻り値で集計
done
echo "結果: OK=$ok / SKIP=$skip / FAIL=$fail"
```

---

## Phase 2b: 追加分（ショート動画・競馬予想動画の定番SE・148件）【2026-12-04 追加】

108件（anime ページのみ）に加えて、効果音ラボの他ページ（生活・ボタン・戦闘・機械・自然動物・声素材）から
ショート動画と競馬予想動画でよく使う定番の音を 11〜18 のフォルダへ取得する。
**108件を入れた後に必ずこれも実行する**（既存ファイルは SKIP されるので何度回してもよい）。

```bash
python -I .claude/skills/se-asset-setup-ss/scripts/dl_extra.py "<保存先>"
# 期待値: OK+SKIP=148 / FAIL=0
```

- 取得リストの正本は `scripts/dl_extra.py` の `SETS`（追加・削除はここを直す）
- ※ 効果音ラボには再生数・DL数のランキングが無い。「人気」は YouTube・ショートで定番の音を基準に選んだもの

| フォルダ | 件数 | 中身（ファイル名） |
|---------|-----|------------------|
| 11_競馬（ゲート・馬・レース） | 15 | keiba-start1（ゲートが開く）, keiba-start2（レーススタート）, horse-dash1〜2, horse-walk1〜2, horse-cry1〜3, horse-nose1, gong-played1, match-card1〜2, tympani-roll1, f1-race-start1 |
| 12_歓声・拍手・お祝い | 17 | people-stadium-cheer1〜2, people-stadium-applause1, stadium-buzz1, people-performance-cheer1〜2, people-performance-uwaa1, people-shout-oo1〜2, people-studio-kyaa1, cheer1, clapping-hands1, stadium-clapping-hands1, hall-clapping-hands1, cracker1, fireworks1, fireworks-barrage1 |
| 13_お金・抽選・ルーレット | 11 | money1, clearing1, coin-toss1, money-drop1, lottery-machine1, lottery-machine-ball1, electronic-roulette1 / -wheel1 / -button1 / -stop1 / -flashing1 |
| 14_ボタン・UI（テロップ出し） | 25 | decision1,2,3,5,7,9,22,29, cursor1,2,8, cancel2, data-display1〜4, message-display1〜3, menu1, warning1〜2, success1, gauge-recovery1, description-window1 |
| 15_ショート定番の演出 | 40 | shakin1〜3, doon1, papa1, peta1, pico-pico-hammer1, pafu1, dj-scratch1〜2, buun1, emergency-alert1, piano-single1, anxiety-piano1, trumpet-greasedown1, trumpet-dub1, tirin1, temple-bell1, wood-fish1, puyon1, touch1, cute-pose1〜2, stupid5〜7, feed1, machdash1, jump-anime1, blink1, fall-down1, recollection1, remember-the-past1, quiz-timer-x2-1, mens-ou1, mens-yeah1, mens-katsu1, mens-hajimei1, fate1〜2 |
| 16_シュッ・ドン・衝撃（場面転換） | 16 | punch-swing1, punch-real-swing1〜2, kick-real-swing1, highspeed-movement1, super-arts-hit1, punch-heavy1, ko1, pushed-back1, aura1, magic-charge1, slow-motion1, bomb1, big-explosion1, power-up1, speed-up1 |
| 17_小物（カメラ・紙・時計など） | 11 | camera-shutter1, camera-press-conference-shutter1, keyboard-high-speed1, click1, page1, newspaper-turn-over1, paper-tear1, fingersnapping1, clock-hand1, glasses-up1, shop-chime1 |
| 18_ボイス（結果発表・カウントダウン） | 13 | info-lady1-countdown1 / -countdown3 / -seikaidesu1 / -zannendeshita1 / -omedetougozaimasu1, line-girl1-kekkawohappyoushimasu1 / -chuumokunokekkaha1 / -panpakapan1 / -hirameita1 / -hee1 / -ee1 / -uso1 / -yattaa1 |

**URLの規則（ハマりどころ）:**
- 通常: `https://soundeffect-lab.info/sound/<カテゴリ>/mp3/<名前>.mp3`（animal, various, button, battle, machine も同じ。battle2.html 等の2ページ目も `battle/mp3/`）
- **声素材だけ1階層深い**: `voice/mp3/info-lady1/…`, `voice/mp3/line-girl1/…`, `voice/mp3/people/…`（`voice/mp3/<名前>.mp3` は404）
- Referer はそのページのURLを付ける（スクリプトが自動で付与）

**競馬動画での使いどころ:** 冒頭＝keiba-start1→horse-dash1／印の発表＝drum-roll1→jajean1 または electronic-roulette-stop1／的中・結果＝people-stadium-cheer1・money1・cracker1／データの場面＝data-display・decision 系

---

## Phase 3: カテゴリ別整理

ルート直下のmp3をカテゴリサブフォルダにもコピー（参照用）:

```bash
# 強調・ファンファーレ
for f in jajean1 jean1 trumpet1 trumpet2 drum-japanese1 drum-japanese2 drum-japanese-kaka1 drum-roll1 roll-finish1 dondonpafupafu1 air-horn1 hero1; do
  cp "$DEST/$f.mp3" "$DEST/01_強調・ファンファーレ/" 2>/dev/null
done

# テロップ・タイトル
for f in text-impact1 text-impact2 text-impact3 news-title1 news-title2 news-title3 news-title4 presentation-title1 presentation-title2 logo-animation1 logo-animation2 metal-logo1 metal-logo2 metal-logo3 typewriter-1 typewriter-2 amount-display1 data-analysis1 title1; do
  cp "$DEST/$f.mp3" "$DEST/02_テロップ・タイトル/" 2>/dev/null
done

# 正解・不正解・クイズ
for f in correct1 correct2 correct3 correct4 correct5 incorrect1 incorrect2 question1 question2 quiz-button1 quiz-button2 quiz-timer1 buzzer-opening1; do
  cp "$DEST/$f.mp3" "$DEST/03_正解・不正解・クイズ/" 2>/dev/null
done

# ショック・驚き
for f in shock1 shock2 shock3 shock4 shock5 shock6 surprise1 flash1 flash2 ban1 don-1 gogogogo1 madness1 stunned1 dizzy1; do
  cp "$DEST/$f.mp3" "$DEST/04_ショック・驚き/" 2>/dev/null
done

# 感動・共感
for f in drop1 teardrop1 heart1 heart2 solemnity1 trauma1 shivering1 despair1; do
  cp "$DEST/$f.mp3" "$DEST/05_感動・共感/" 2>/dev/null
done

# コミカル・ギャグ
for f in tsukkomi-1 stupid1 stupid2 stupid3 stupid4 duck-laugh1 chan-chan1 chan-chan2 chan-chan3 boyoyon1 boyon1 flee1 hyun1; do
  cp "$DEST/$f.mp3" "$DEST/06_コミカル・ギャグ/" 2>/dev/null
done

# キラキラ・アクセント
for f in shine1 shine2 shine3 shine4 shine5 shine6 kira1 kira2 eye-shine1 eye-shine2 spotlight1 pa1 tin1 tin2; do
  cp "$DEST/$f.mp3" "$DEST/07_キラキラ・アクセント/" 2>/dev/null
done

# スライド・登場
for f in nyu1 nyu2 nyu3 slide1 sceneswitch1 sceneswitch2; do
  cp "$DEST/$f.mp3" "$DEST/08_スライド・登場/" 2>/dev/null
done

# 達成・アイテム
for f in levelup1 item-get1 item-get2 treasure-chest1 switch1; do
  cp "$DEST/$f.mp3" "$DEST/09_達成・アイテム/" 2>/dev/null
done

# その他
for f in bell1 school-chime1 electronic-countdown1; do
  cp "$DEST/$f.mp3" "$DEST/10_その他/" 2>/dev/null
done

echo "カテゴリ整理完了"
```

---

## Phase 4: SuperMovie連携（任意）

`supermovie-se` スキルと連携する場合、共通素材パスを自動更新する:

```bash
SKILL_FILE=".claude/skills/supermovie-se/SKILL.md"

if [ -f "$SKILL_FILE" ]; then
  # 既存のcpコマンド行をDESTパスで上書き
  sed -i "s|cp .*/public/se/\"|cp ${DEST}/*.mp3 \"|g" "$SKILL_FILE"
  echo "supermovie-se のパスを更新しました: $DEST"
else
  echo "supermovie-se スキルが見つかりません（スキップ）"
fi
```

---

## Phase 5: バリデーション

| チェック項目 | 期待値 | 確認方法 |
|------------|--------|---------|
| フラットファイル数 | 108件 | `ls $DEST/*.mp3 \| wc -l` |
| カテゴリフォルダ数 | 10個 | `ls -d $DEST/*/ \| wc -l` |
| 最大カテゴリ件数 | 19件（テロップ） | `ls $DEST/02_*/ \| wc -l` |
| ファイルサイズ | 各10KB以上 | `find $DEST -name "*.mp3" -size -10k` |
| 0バイトファイル | 0件 | `find $DEST -name "*.mp3" -empty` |

---

## 完了時の報告フォーマット

```
✅ SE素材セットアップ完了

📂 保存先: <DEST>
🎵 総ファイル数: <N>件
   01_強調・ファンファーレ: <n>件
   02_テロップ・タイトル: <n>件
   03_正解・不正解・クイズ: <n>件
   04_ショック・驚き: <n>件
   05_感動・共感: <n>件
   06_コミカル・ギャグ: <n>件
   07_キラキラ・アクセント: <n>件
   08_スライド・登場: <n>件
   09_達成・アイテム: <n>件
   10_その他: <n>件
   11〜18（追加分・Phase 2b）: <n>件（期待値 148件）

次のステップ:
→ SuperMovieで使う場合: cp <DEST>/*.mp3 <PROJECT>/public/se/
→ supermovie-se スキルが自動でこのパスを参照します
```

---

## エラーハンドリング

| エラー | 原因 | 対応 |
|--------|------|------|
| 403 Forbidden | Refererヘッダーなし | `-H "Referer: https://soundeffect-lab.info/sound/anime/"` を必ず付与 |
| curl: (6) Could not resolve | ネット未接続 | 接続を確認してから再実行 |
| ファイルが0バイト | DL途中で失敗 | 該当ファイルを削除して再実行（SKIPされず再取得される） |
| Permission denied | 書き込み権限なし | `chmod 755 <DEST>` または別パスを指定 |
| sed: command not found | Windows環境 | `Edit` ツールで直接SKILL.mdを編集する |

---

## 連携マップ

```
/se-asset-setup-ss            ← ★ここ: SE素材を一括セットアップ
    ↓ assets/se/*.mp3
/supermovie-init              ← プロジェクト作成
    ↓
/supermovie-subtitles         ← テロップ生成
    ↓
/supermovie-se                ← SE自動配置（assets/se/ を参照）
    ↓
npm run dev                   ← プレビュー
```

---

## ライセンス

素材提供元: [効果音ラボ](https://soundeffect-lab.info/)
利用規約: 商用・非商用問わず無料で使用可。クレジット表記不要。
再配布: 禁止（本スキルはURLからその都度ダウンロードする設計）

---
name: chatgpt-image-devtools-ss
description: Chrome DevTools MCP 経由で ChatGPT（GPT Image）を操作して高品質画像を生成する **画像生成デフォルトスキル**。すべての画像生成はまずこのスキルを使う。**キャラ参照画像・スタイル参照画像・テンプレート画像の添付に対応**（nanobanana 系と同じく、`mcp__chrome-devtools__upload_file` またはクリップボード貼り付けで画像を入力できる）。Gemini API 503 / 編集イラスト・人物・複雑構図など OpenAI 画像のクオリティが必要な場面に最適。フォールバックは nanobanana-devtools-ss → nanobanana-cic-ss → nanobanana-pro-api-ss の順。
---

# ChatGPT Image (DevTools) — Chrome DevTools MCP で ChatGPT 画像生成

> **★画像添付（キャラ参照・スタイル参照・テンプレート画像）に対応しています**
>
> ChatGPT（GPT Image / GPT-4o）は画像を入力として受け取れます。本スキルでも
> nanobanana 系と同じように、キャラシート画像・参照画像・テンプレート画像を
> 添付して生成できます。具体的な手順は下記 **「画像添付（参照画像アップロード）」**
> セクション参照。
>
> 「ChatGPT はテキスト送信のみ・画像添付できない」は **誤り** です。MCP 版なら
> `mcp__chrome-devtools__upload_file` で直接添付、CDP 直結方式ならクリップボード
> 経由でペーストすれば添付できます。

> **★2026-05-22 追記：`chrome-devtools` MCP がそのセッションに無い場合は「CDP 直結方式」を使う。**
> （下記「★CDP 直結方式」セクション参照。MCP も Claude Code 再起動も不要で、Chrome のリモート
> デバッグポートに Node から直接つないで動かす。2026-05-22 に実証済み・15枚生成で運用。）

## When to Use

- **画像生成全般のデフォルト** — 「画像を生成して」「画像作って」と言われたら基本これを使う
- **OpenAI 画像の高品質**が欲しい（編集イラスト、人物、複雑構図、SaaS feminine、Honeybook/Flodesk 系）
- ローカルに `OPENAI_API_KEY` が無くても、清水さんが ChatGPT Plus / Team / Enterprise にログイン済みなら使える
- 「コーデックスでつないで」「ChatGPT で生成して」「DALL-E で」と言われたとき

## Do NOT Use for

- ChatGPT が応答しない / ログイン切れの場合 → フォールバック `nanobanana-devtools-ss` → `nanobanana-cic-ss` → `nanobanana-pro-api-ss`
- 大量生成・サーバーサイド → `nanobanana-pro-api-ss`（Gemini API直叩き）
- ブラウザを起動できない環境 → `nanobanana-pro-api-ss`

## 前提

1. **Chrome がリモートデバッグポート 9222 で起動済み**
   - 普段使いの User Data Dir で起動（ログイン状態を維持）
   - 起動コマンド（PowerShell）:
     ```powershell
     Stop-Process -Name chrome -Force -ErrorAction SilentlyContinue
     Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" `
       -ArgumentList "--remote-debugging-port=9222","--user-data-dir=\"$env:LOCALAPPDATA\Google\Chrome\User Data\"","--disable-backgrounding-occluded-windows","--disable-renderer-backgrounding","--disable-background-timer-throttling","https://chatgpt.com/"
     ```
   - **Mac（2026-11-13 から対応・Mac Studio での実行は未検証）**: Chrome は `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`、作業用プロファイルは `~/.chrome-debug/<名前>`（9223＝`DebugSubaru`・9236＝`DebugSubaAlt`）。`cdp_chatgpt.mjs` と `regen_missing.py` は OS を見て場所を切り替える（変えるなら環境変数 `CHROME_EXE`・`CHROME_PROFILE_ROOT`）。起動フラグは Windows と同じ3つを付ける。★2026-11-13 Mac Studio で2つ直した＝(1) chatgpt.com のタブが無ければ `check`・`new-tab` が裏で1枚開いて続ける（Mac は Chrome を chatgpt.com 付きで立てていないことがある） (2) Mac には `python` コマンドが無いので PIL の保存は `python3`（`PYTHON_EXE` で上書き可）。Mac Studio での実際の生成は ChatGPT のログイン待ち（`docs/active-tasks/環境/mac-studio-routine-migration.md` 2026-11-13）
2. **ChatGPT にログイン済み**（OAuth セッションが有効）
3. **Chrome DevTools MCP が利用可能**（`mcp__chrome-devtools__*` ツール群）
4. **ChatGPT Plus / Team / Enterprise プラン**（画像生成機能が必要）

> ⚠️ 上記の `Stop-Process` を含む起動コマンドは普段使いの Chrome を巻き込んで閉じる。
> また Chrome 146/148 では `User Data` 指定だとデバッグ接続が拒否される。
> 下記「★CDP 直結方式」の `DebugData` 専用プロファイル起動を使うこと。

## ★CDP 直結方式（MCP 不要・2026-05-22 実証済み・推奨フォールバック）

`mcp__chrome-devtools__*` がそのセッションで **未ロードのことがよくある**
（chrome-devtools MCP は Claude Code 起動時にしか Chrome に接続しない。セッション途中で
Chrome 9222 を立てても MCP 側は繋がらない）。その場合でも、**Chrome のリモートデバッグ
ポートに Node から直接 CDP を話せば動く**。Claude Code 再起動も MCP も claude-in-chrome も不要。

### 手順

**1. Chrome をリモートデバッグ起動**（Chrome 146/148 は `DebugData` 専用プロファイル必須。
`User Data` だとデバッグ拒否される）:

```powershell
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList `
  '--remote-debugging-port=9222','--remote-allow-origins=*', `
  '--user-data-dir="C:\Users\baseb\AppData\Local\Google\Chrome\DebugData"', `
  '--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding', `
  '--disable-background-timer-throttling', `
  '--no-first-run','https://chatgpt.com/'
```

> ★**2026-08-27 追加の3フラグ（`--disable-backgrounding-*` / `--disable-background-timer-throttling`）は
> 必須。** これが無いと、ウィンドウを最小化した瞬間に Chrome が「隠れている」と判断して
> レンダラを節電モードに落とし、画像生成が激遅になる。逆にこれを付けておけば
> **最小化したまま放置しても速度が落ちない**ので、スクリプト側から前面に出す必要がなくなる。
> → 起動後に手で最小化しておけば、以降ずっと裏で回る（見たくなったらタスクバーから開ける）。

> ✅ **2026-08-26 夕方：プロファイル名から空白を外した**（`Debug Data` → `DebugData` ／
> `Debug Subaru` → `DebugSubaru` ／ `DebugLP`）。**空白が無いので、引用符の有無で壊れなくなった。**
> 新しくプロファイルを作るときも**空白を入れない**こと。ここが根本原因だった。
>
> 🔴 **（空白入りの名前を使う場合の注意・他PCや古いフォルダ向け）**
> PowerShell の `-ArgumentList` は要素をスペースで連結して渡すので、値を二重引用符で囲まないと
> `...\Chrome\Debug Subaru` が **`--user-data-dir=...\Chrome\Debug` と `Subaru` の2引数に割れる**。
> すると**意図した専用プロファイルではなく `Debug` を掴み、`Subaru` は URL として新しいタブに開く**。
> 症状は「**起動したはずなのにポートが応答しない／`Start-Process -PassThru` の `HasExited` が即 True**」。
> 既に別セッションが `Debug` を使っていると、こちらの chrome.exe は**その既存プロセスへ引き渡して終了する**
> ＝ **専用ポートのつもりで相手のプロファイルに相乗りし、相手のウィンドウにタブを開く**
> （2026-08-26 に実際に3タブ開いた → mistakes.md Pattern 114）。
> **確認**: `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'"` の CommandLine に
> **意図したプロファイル名がそのまま出ているか**を見る（`--type=` の子プロセスではなく親を見る）。

→ その Chrome で **ChatGPT 契約アカウント（Plus/Team/Enterprise）にログイン**。
→ 起動確認: `Invoke-WebRequest http://localhost:9222/json/version`

**2. 接続確認**:

```
node .claude/skills/chatgpt-image-devtools-ss/scripts/cdp_chatgpt.mjs check
```

`hasEditor: true` が返れば ChatGPT 操作可能。

**3. 画像生成**:

```
# 1枚（プロンプトはテキストファイルで渡す）
node .../scripts/cdp_chatgpt.mjs gen <promptFile.txt> <outPath.png>

# 1枚（生成前に新規チャットへ遷移して状態をリセット）
node .../scripts/cdp_chatgpt.mjs gen <promptFile.txt> <outPath.png> --new-chat

# 一括（manifest で複数枚 / デフォルトで【1枚ごとに新規チャット】／★既定は【1タブ＝1枚ずつ】）
node .../scripts/cdp_chatgpt.mjs batch <manifest.json>
#   manifest.json = [{"prompt":"...","out":"絶対パス\\img.png"}, ...]
#                or [{"promptFile":"...txt","out":"...png"}, ...]
#   並列にする: --tabs 2 か REGEN_TABS=2（★既定は1。2026-08-29 に 2→1 へ変更）
#   ★2026-09-08 追加（清水さん○・sc-20260901-image-purpose-field）: 各エントリに
#     "purpose": "この絵で何を伝えるか（1行・日本語）" を書く（任意。あると目視の突き合わせ相手になる）。
#     alt（何が写っているか）と purpose（何を伝える絵か）は別物。「必死さを伝える」場面で
#     クールな決め顔が出ても alt は合ってしまう。生成後の目視は alt ではなく purpose と突き合わせる。
#     prompt には焼き込まない（プロンプトには外から見える語だけ・sc-20260901-prompt-visible-only と同じ理由）

# 一括（旧動作: 同一チャット内で連続生成 → 4枚以上で詰まる場合あり）
node .../scripts/cdp_chatgpt.mjs batch <manifest.json> --same-chat

# ★大量生成・再開はこちら（未生成分だけを拾い直す・失敗時だけ自動減速）
python .../scripts/regen_missing.py                       # image_manifest.json・15秒間隔・最大4巡
python .../scripts/regen_missing.py my_manifest.json 30   # manifest と間隔を指定（引数は順不同）
python .../scripts/regen_missing.py my_manifest.json --dry-run   # 生成せず「残り何枚か」だけ出す（2026-09-12 追加）

# 新規チャット画面に遷移するだけ
node .../scripts/cdp_chatgpt.mjs new-chat

# 生成済みの最新画像だけ回収（検出失敗時のリカバリ）
node .../scripts/cdp_chatgpt.mjs grab <outPath.png>
```

長い処理になるので `batch` / `regen_missing.py` は run_in_background 推奨。

★2026-10-23 **断られても止まらない**（清水さん「止まってたらちゃんと判断してくれない」「放置で作ることが多いからこれで止まるとマジで困る」）。ChatGPT が「第三者コンテンツとの類似性」などで断ると、`cdp_chatgpt.mjs` が数秒で `REFUSED:` を返す（前は画像が出るまで6分待って「タイムアウト」とだけ出ていた）。`regen_missing.py` はそれを見て、指示文の頭に「完全にオリジナル・既存の作品に似せない」を足して最大2回すぐやり直し、それでも断られたら manifest と同じフォルダの `_断られたカット.txt` に記録して次の画像へ進む（その実行では二度と送らない）。終わったら `_断られたカット.txt` を見て、場面か見た目の文を直してから流し直す

**★2026-07-29 アップデート（清水さん指示「次回の大量生成はもっとスピード感を持って」）**:
10枚を超える大量生成は `batch` を直接叩かず **`regen_missing.py`** を使う。

- `manifest` のうち **`out` がまだ存在しないものだけ**を1枚ずつ生成する。途中で止めても再実行すれば続きから
- **1枚ごとの間隔は既定15秒**。以前この用途で使っていた書籍フォルダ内の一品物スクリプトは
  既定120秒で、41枚あたり約1時間を待ち時間だけで捨てていた。
  2026-07-27 の切り分けで **「連投スロットリングは失敗の原因ではない」**（150秒空けても1枚目から
  失敗した／真因は OpenAI 側の画像生成エラー）と実証済みのため、待ちは保険にしかなっていなかった
- 代わりに **失敗した時だけ自動で減速**する（15秒 → 60秒 → 120秒。1枚成功したら15秒に戻る）
- 1巡で1枚も作れなければ自動中断する（空振りを延々繰り返さない）。ログは実行フォルダの `_regen_log_{PID}.txt`
  （★2026-08-26 変更・出典 kn-20260826-wave-dispatch-5layers: 受け渡しファイル `_one_{PID}.json` と
  ログを**プロセスごとに分けた**。以前は固定名だったため、同じフォルダで2本以上を並列に走らせると
  片方がもう片方の受け渡しファイルを上書きし、**同じ絵が2回生成されて片方の発注が空振りしていた**。
  1本で走らせる従来の使い方に影響は無い）

**🔴 2026-08-29 変更: 既定は【1タブ＝1枚ずつ】。** 清水さん指示「**2枚ずつだとリクエスト頻度が高いっていう
メッセージが出てる。デフォルトを一枚ずつのほうがいいかも。結構な頻度で止まっちゃうわ**」。
実体は `cdp_chatgpt.mjs` の `DEFAULT_TABS`（`regen_missing.py` も同じ）。**並列にしたいときだけ
`--tabs 2` / `REGEN_TABS=2` を明示する。**以下は2タブ並列を入れたときの記録（仕組みはそのまま残っている）。

**（2026-08-26〜08-29）`regen_missing.py` も `cdp_chatgpt.mjs batch` も、既定で【2タブ並列】で回っていた**
（清水さん指示「**全体的に複数の画像生成へやるときは基本入れたい。二で割って二でやるようにしてみようか**」
→ 同日「**ChatGPTだけでいい。そっちは入れたい。全部丸にしておきたい**」で `batch` 側にも入れた）

- **どの経路でも効く。**`regen_missing.py`（漫画・A+の回収）だけでなく、`batch` を直接叩くスキル
  （lp-image-2-ss / lp-html-studio-ss / seminar-deck-ss / yukkuri-video / zoroya-hp-builder-ss / aplus-content-ss）
  も **SKILL.md を変えずに**追従する。実体は**スクリプト側**（`DEFAULT_TABS`）＝ AI が覚えていなくても効く
- 効かないのは `gen`（1枚ずつ）と Gemini 経由（nanobanana 系）。`gen` は並列の余地が無い
- `regen_missing.py` → `batch` の順に呼ばれても二重に割れない（`batch` は1枚ずつ渡されるので並列条件を満たさない）

- 未生成が **2枚以上**あれば、自分専用のタブを2枚 `new-tab` で作り、未生成分を**交互に**2つへ割って
  自分自身を2本の子プロセスで走らせる。終わったらタブを閉じる。**呼び出し方は今までと同じ**
- **順番は混ざらない。**発注は「プロンプトと保存先ファイル名のペア」なので、どちらのタブで先に終わっても
  その絵は指定した `out` に入る。12枚の実測で取り違え・混入 0
- 実測（`計測_20260826`）: 6枚 **逐次 6分20秒 → 2タブ 2分55秒（約2.2倍）**。1枚あたりの生成時間は
  並列でも落ちない（47〜62秒）＝ ChatGPT は同一アカウントの同時生成を並列に受け付けている（2本で確認）
- `CHATGPT_TARGET_ID` を付けて呼べばそれを1本目にし、2本目だけ新しく作る。付けなくても自分で2枚作る
- 並列にするとき: `--tabs 2` か `REGEN_TABS=2`（**3以上は未計測。上限2本の制約もあるので上げない**）
- 未生成が1枚なら並列にせず従来どおり1タブ。再開（2回目以降の実行）も同じ判定
- 子プロセスのログは `[A]` `[B]` が行頭に付く。`_regen_log_{PID}.txt` は親1本＋子2本の3ファイルになる
- ⚠ `CDP_SCRIPT` で差し替えるスクリプトは `CHATGPT_TARGET_ID` に対応していること。
  `cdp_chatgpt_attach.mjs`（漫画）は同日に対応済み。**未対応のスクリプトを渡すと2本が同じタブを掴んで壊れる**
- ⚠ **Plus の画像枠への影響は見えていない**（並列にしても総枚数は増えない。枠を早く使うだけの可能性）。
  枠切れ（生成拒否）が続くようなら `--tabs 1` に戻して報告する
- 設計の出典: `knowledge/entries/ツール開発/kn-20260826-wave-dispatch-5layers.md`（波状発注の①冪等・②上限）
  ／ 経緯と数字: `docs/active-tasks/ツール開発/画像大量生成の並列化.md`

**★2026-05-24 アップデート**: `batch` のデフォルト動作を **「1枚ごとに新規チャットへ遷移」**
に変更。同一チャット内で 4枚以上の連続生成を行うと ChatGPT の UI が不安定になり、送信ボタン
押下不可・生成詰まりが頻発する事象を実証したため。旧動作（同一チャット連続）は `--same-chat`
で利用可能。詳細は下記「ハマりどころ」セクション参照。

### ★ 他セッションと取り合わない（2026-08-26 追加・清水さん指示）

```
┌─────────────────────────────────────────────────────────────────────┐
│ 【必須・デフォルト】生成の前に、まず自分専用タブを1枚作って         │
│ CHATGPT_TARGET_ID で固定する。1枚だけの生成でも省略しない。         │
│                                                                     │
│ 固定しないと「最初に見つかった chatgpt.com タブ」を掴む。           │
│ → 別セッションが同じ Chrome を触っていると【同じタブを奪い合う】。  │
│   送信のたびに相手のタブが遷移し、両方が壊れる。                    │
└─────────────────────────────────────────────────────────────────────┘
```

> 清水さん（2026-08-26）:「**画像生成系のDevToolsツールを使うときは、専用タブを作るのを
> デフォルトにしたほうがいいね**」
> ⚠ **ポートを分けただけでは足りない。**9222/9223 に分けていても、相手が同じ 9223 へ来た瞬間に無意味になる。

```bash
# 1. 自分専用のタブを開く（IDが返る）
CDP_PORT=9223 node .../cdp_chatgpt.mjs new-tab
#   → {"id":"95A7692A...", ...}

# 2. 以降のコマンドに CHATGPT_TARGET_ID を付ける
export CDP_PORT=9223 CHATGPT_TARGET_ID=95A7692A...
node .../cdp_chatgpt.mjs gen prompt.txt out.png --new-chat
node .../cdp_chatgpt.mjs batch manifest.json
```

- `regen_missing.py` は環境変数を子プロセスへそのまま渡すので、**シェルで1回 export すれば全部に効く**
- **`CHATGPT_TARGET_ID` を付けなくても動く**（後方互換）。**ただし付け忘れは事故になる。下の実例を読むこと**
- **指定したタブが閉じられていたらエラーで止まる。**黙って他人のタブへ落ちない
- 作業が終わったらタブを閉じてよい: `curl -s "http://127.0.0.1:$CDP_PORT/json/close/$CHATGPT_TARGET_ID"`
- ⚠ **デバッグ Chrome のポートは 9222 とは限らない。**実例では 9223。
  `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'"` の CommandLine で確認する

#### ⚠ 付け忘れて実際に起きたこと（2026-08-26・整体サンプル）

19枚を `regen_missing.py` で生成した。ポートは 9223 に分けていたが**タブは固定していなかった**。
別セッションが同じ 9223 を使い始め、**19枚のうち4枚が相手の生成物になった**
（「料金とオプション 本体50,000円」「よくあるご質問（電子書籍の…）」＝ SSS出版の料金表）。
**社外に出す制作サンプルに自社の料金表が載るところだった。**

**機械では気づけない。**`regen_missing.py` は19枚とも `OK` を出して**終了コード0**で終わり、
`validate_site.py` も通り、md5 も全部ユニークだった（別物なので当然）。

**→ 生成が終わったら、必ず1枚ずつ目視する。**

| # | 見るもの | 効き方 |
|---|---|---|
| 1 | **縦横比** | 指定していない比率が混ざっていたら疑う。混入4枚は**全部 1402×1122（1.25）**だった |
| 2 | **コンタクトシート** | Pillow で1枚に並べて `Read` で開く。19枚なら2枚で済む |
| 3 | md5 | 使い回しの検出用。**混入は検出できない** |

**事故ったら両方向を疑う。**自分の出力先に相手の画像が入ったなら、相手の出力先にも自分の画像が入っている。
こちらからは直せないので、**清水さんに報告してもう一方のセッションへ目視確認を依頼してもらう**。
混入ファイルは消さず退避する（証拠）。→ `mistakes.md` Pattern 109 ／ `.claude/rules/browser-image-gen-own-tab.md`

#### 🔴 同時生成は【アカウント全体で合計2本まで】（2026-08-27 清水さん指示・スクリプトが機械的に絞る）

```
┌─────────────────────────────────────────────────────────────────────┐
│ セッション・フォーク・タブを全部合算して、同時に走る生成は 2本まで。 │
│ 3本同時で ChatGPT が「リクエストが多すぎます。会話へのアクセスを      │
│ 一時的に制限しています」を返し、全部止まった（Pattern 118）。        │
└─────────────────────────────────────────────────────────────────────┘
```

- 実体は `cdp_chatgpt.mjs` の **スロットロック**：`%LOCALAPPDATA%\chatgpt-image-gen-slots\slot-N.lock`（既定 N=1..2）。
  `generateOne` が生成1枚の間だけ握り、空きが無ければ **5秒ごとに待つ**（ログに「同時生成の上限（2本）に達しているので空きを待ちます…」）。
  12分より古い／持ち主のプロセスが死んでいるロックは回収するので、落ちたプロセスで詰まらない
- `gen` `batch`（2タブ並列の子も）`regen_missing.py` の**全経路で効く**。フォークを3本立てても生成は2本ずつ
- 上限の変更は環境変数 `CHATGPT_MAX_CONCURRENT`（**上げるのは清水さんの判断。勝手に上げない**）。
  親が既にスロットを握って呼ぶ特殊な場合だけ `CHATGPT_SLOT_HELD=1` で二重取得を避ける
- 並列の計画を立てるときは「**同時に走る生成の合計**」を先に数える（タブ数ではない）
- 制限に当たったときの症状：ChatGPT の返答が「リクエストが多すぎます…」／regen は NG→減速→再試行を繰り返す。
  **その状態で清水さんがログインし直すには、先に生成プロセスを全部止める**（プロンプトが貼られ続けて操作できない）

#### ★ 相手が使用中で取り合いになるとき ＝ 別ポートを立てて【ChatGPTのまま続ける】

```
┌─────────────────────────────────────────────────────────────────────┐
│ 清水さん（2026-08-26）:「コーデックスじゃなくて切り替えを優先したいな」│
│ → 競合したら【別のデバッグポートへ移って続行】が第一手。            │
│   `codex-image-gen-ss` へ落とすのは、それでも駄目なときだけ。       │
│   ★どちらにしても【切り替える前に清水さんへ報告して承認を取る】。   │
└─────────────────────────────────────────────────────────────────────┘
```

**なぜポートを移すほうが良いか**: 生成エンジンが変わるとトンマナが変わる。
同じ案件の画像を途中から別エンジンで作ると、**並べたときに揃わない**。

**手順（2026-08-26 実測・ココナラ②のバナー再生成で使った）**

```bash
# ① 空きポートを探す（応答があれば使用中）
for p in 9222 9223 9224 9225; do printf "%s: " $p; curl -s -m 2 "http://127.0.0.1:$p/json/version" | head -c 40; echo; done
```

```powershell
# ② プロファイルを複製する（★ログイン状態ごと引き継げる。ChatGPTの再ログインは不要だった）
robocopy "C:\Users\baseb\AppData\Local\Google\Chrome\DebugSubaru" `
         "C:\Users\baseb\AppData\Local\Google\Chrome\Debug <用途名>" `
         /E /R:0 /W:0 /XJ /XD "Cache" "Code Cache" "GPUCache" "ShaderCache" "GrShaderCache" "Download Service"
# → 677MB が 234MB（キャッシュを除いたぶん）。robocopy の終了コード 1 は「コピーした」＝正常

# ③ 起動（★chrome.exe はフルパス指定。★複製先の名前にも【空白を入れない】こと）
Start-Process -FilePath "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList @(
  '--remote-debugging-port=9224','--remote-allow-origins=*',
  '--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling',
  '--user-data-dir="C:\Users\baseb\AppData\Local\Google\Chrome\Debug <用途名>"',
  '--no-first-run','--no-default-browser-check','https://chatgpt.com/')
```

```bash
# ④ いつもどおり専用タブを固定して生成する
CDP_PORT=9224 node .../cdp_chatgpt.mjs new-tab
export CDP_PORT=9224 CHATGPT_TARGET_ID=<返ってきたid>
```

- ⚠ **引用符で囲まないと Chrome は無言で起動しない。**エラーも出ないので「ポートが上がらない」に見える
- 🔴 **「パスを引用符で囲まず PowerShell に囲ませる」形は使わない。**2026-08-26 に一度ここへ
  「確実に上がった形」として書かれたが、**それ自体が事故だった**（→ mistakes.md Pattern 114）。
  PowerShell 5.1 の `-ArgumentList` は空白を含む要素を囲まないので、`--user-data-dir=C:\...\Debug Note` は
  `--user-data-dir=C:\...\Debug` と `Note` に割れる。Chrome は **`Debug`（無印）で起動し、`Note` を URL と
  解釈して `http://note/` のタブを開く**。ポートは 200 を返すので「上がった」ように見えるが、
  **掴んでいるのは別のプロファイル**。同じ日に `DebugSubaru` 狙いの起動も同じ穴に落ち、
  **2セッションが `Debug` に合流していた**（タブに `http://subaru/` と `http://note/` が並んでいた）
- ✅ **確実に上がる形はこれ**（フルパス＋配列＋**パスを二重引用符で囲む**。2026-08-26 16:50 に
  `DebugData`/9222 で実測。1秒で 200、browser と renderer 全部が `DebugData` を掴んでいることまで確認）:
  ```powershell
  Start-Process -FilePath "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList @(
    '--remote-debugging-port=9225','--remote-allow-origins=*',
  '--disable-backgrounding-occluded-windows','--disable-renderer-backgrounding','--disable-background-timer-throttling',
    '--user-data-dir="C:\Users\baseb\AppData\Local\Google\Chrome\Debug <用途名>"',
    '--no-first-run','--no-default-browser-check','https://chatgpt.com/')
  ```
  ※ `Start-Process chrome.exe`（フルパスなし）＋引用符つきで無応答だった例が1回ある（note H1・原因未特定）。
  **上がらないときは引用符を外すのではなく、先にフルパス指定を疑う。**
- 🔴 **`/json/version` が 200 でも「正しいプロファイル」の証明にはならない。**起動したら必ず次の1行で、
  **親プロセスが意図した user-data-dir を引用符ごと持っているか**を見る:
  ```powershell
  Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | ? { $_.CommandLine -match '--remote-debugging-port=9225' -and $_.CommandLine -notmatch '--type=' } | % { $_.CommandLine }
  ```
  → `--user-data-dir="...\Debug <用途名>"` が**引用符ごと**そのまま出ていれば正しい。
  `...\Debug <用途名>` の空白で切れていたら割れている。`/json/list` に `http://<用途名>/` のタブが
  あるのも割れたサイン
- ⚠ **複製元のプロファイルは触らない。**相手のセッションが使っている
- ⚠ **同じ user-data-dir を2つのChromeで同時に開くことはできない。**だから複製する
- 終わったらプロセスを落とす:
  `Get-CimInstance Win32_Process -Filter "Name='chrome.exe'" | ? { $_.CommandLine -match 'Debug <用途名>' } | % { Stop-Process -Id $_.ProcessId -Force }`


#### ★ 専用Chromeは途中で落ちる。落ちたら立て直して new-tab を取り直す（2026-08-26 実測）

```
┌─────────────────────────────────────────────────────────────────────┐
│ 落ちた状態で回すと、5枚とも【0秒・node のエラーだけ】で空振りする。 │
│ ログには "Node.js v25.4.0" しか出ないので、原因が分からないまま     │
│ 「全部失敗した」に見える。                                          │
└─────────────────────────────────────────────────────────────────────┘
```

**症状**: `=== 画像名 ===` の直後に `Node.js v25.4.0` だけが並び、`生成中…` も `✅ 保存` も出ない。
**原因**: 専用Chromeのプロセスが消えている（`/json/version` が `000`）。

**復旧はこの順**

```bash
curl -s -m 3 -o /dev/null -w "%{http_code}\n" http://127.0.0.1:9225/json/version   # 000 なら落ちている
```
```powershell
# 上の「確実に上がる形」で起動し直す（プロファイルの複製は不要。すでにある）
```
```bash
CDP_PORT=9225 node .../cdp_chatgpt.mjs new-tab      # ★タブIDは必ず取り直す（前のIDは死んでいる）
```

- ★**枚数の多い生成に入る前に、毎回 `/json/version` を叩いて 200 を確認する**（1秒で済む）
- ★**バックグラウンドで回したら、`✅ 保存` が出ているかを必ずログで確認する。**
  **「終了コード0」は全部失敗していても返る**（`verification-honesty.md` 2）

#### ★ 出力パスを Bash で組み立てない。組むならスラッシュ区切り（2026-08-26・同じ日に2回踏んだ）

```bash
# ❌ 展開されず【images$o】というファイル名で保存される（エラーは出ない）
D='C:\Users\...\images'; o='img.png'
node cdp_chatgpt.mjs gen "$P/p01.txt" "$D\$o"

# ✅ Windows はスラッシュ区切りを受け付ける。これなら壊れない
W="C:/Users/.../images"
node cdp_chatgpt.mjs gen "$W/p01.txt" "$W/img.png"
```

- **バックスラッシュと変数を隣り合わせにしない。**`"$D\$o"` は `\$o` と解釈され、`$o` がそのまま文字になる
- 症状は「**保存されたのに画像フォルダに無い**」。実体は1つ上の階層に `images$o` という名前で落ちている
- ★**manifest を使うなら絶対パスを Python の `os.path.join` で書き出す。**この事故は起きない
- 見つけたら `mv 'images$o' images/<正しい名前>.png` で回収できる（中身は正常）

### スクリプトが内部でやっていること

1. `http://localhost:9222/json` から chatgpt.com タブの WebSocket URL を取得
2. その WS に CDP 接続 → `Runtime.evaluate` でページ内 JS を実行
3. プロンプトを ProseMirror に **paste イベント**で投入（改行を保持・誤送信しない）
4. 送信ボタン `button[data-testid="send-button"]` をクリック
5. **生成画像の出現をポーリング**（下記セレクタで新規画像を検出）
6. ページ内 `fetch(..., {credentials:'include'})` で画像を base64 化 → チャンク受信 → 保存
7. **★保存時に `out` の拡張子どおりのフォーマットへ再エンコードする（2026-07-30 追加）**

### ★出力フォーマットは拡張子で決まる（2026-07-30 追加）

`out` に `.jpg` / `.jpeg` を指定すれば **中身も本物の JPEG** で保存される（`sharp` で再エンコード）。
`.png` を指定すれば PNG になる。**拡張子と中身が食い違うファイルは作られない。**

- 追加した理由: ChatGPT が返す実体は PNG のことが多く、以前は `cover.jpg` と指定しても
  **中身は PNG のまま**保存されていた。Kindle など拡張子で判定する提出先で実害が出る
  （2026-07-30 清水さん「表紙はJPEGにしたい」・大林さんの「途中からPNGで出すようになってた」の原因）
- JPEG の設定: `quality 92 / progressive / chromaSubsampling 4:4:4`。
  **4:4:4（サブサンプリングなし）にしている理由**は、表紙・誌面には文字と細線が入るため滲ませないこと
- 透過PNG → JPEG のときは**白背景に合成**してから変換する（透過が黒く潰れるのを防ぐ）
- `sharp` が使えない環境では従来どおり生バイトで保存し、警告を出す（処理は止めない）
- 同じ修正を Gemini 側 `nanobanana-pro-api-ss/scripts/image_generator.py`（`normalize_format()`）にも入れてある

### ハマりどころ（2026-05-22 実証で判明）

- **★2026-08-25: ChatGPT の入力欄まわりが変わって、スクリプトが一度まるごと動かなくなった。**
  同じ症状が出たら**新しい UI を疑う**こと（ログイン切れでもプラン不足でもなかった）。
  実測でわかったことと、`cdp_chatgpt.mjs` に入れた対処は次の4つ:

  | 症状 | 実際に起きていたこと | 対処（実装済み） |
  |---|---|---|
  | `check` が `hasEditor:false` | **入力欄が2つある**（`div#prompt-textarea.ProseMirror` と mobile-splash 側の `textarea[placeholder]`）。カンマ区切りの `querySelector` は**DOM の登場順**で拾うため、読み込み具合でどちらが返るかが変わる | `ED_FIND` で「**実際に表示されている方**」を選ぶ |
  | 送信すると `?prompt-textarea=...` に飛ぶ | `btn.click()`（JS）では React のハンドラが走らず、**type 未指定の submit ボタンとしてフォームが素の GET 送信**になる | `Input.dispatchMouseEvent` の**本物のマウスクリック**で押す |
  | Enter を送ると改行されるだけ | この UI は Enter で送信しない | 上記クリックに一本化 |
  | `Inspected target navigated or closed` | 送信すると `/` → `/c/<id>` へ遷移し**CDPセッションが切れる**（※別セッションとの取り合いとは限らない。この場合は正常動作） | `CDP.reconnect()` を追加し、`evaluate` が切断を検知したら**繋ぎ直して1回やり直す** |

  ⚠ 入力も同じ理由で `ed.focus()` だけでは入らないことがある → **入力欄も実マウスクリックでフォーカスしてから
  `Input.insertText`**、入ったことを確認してから送信する（未入力のまま送信ボタンを押さない）。
  バックアップ: `scripts/cdp_chatgpt.mjs.bak-20260825`


- **★同一チャット連続生成は4枚で詰まる（2026-05-24 追記・最重要級）**: 同じ ChatGPT チャット内で
  画像を 4枚以上連続生成すると、UI が不安定になり「送信ボタンが押されない」「2枚目以降が生成
  されない」状態に陥る（チャット履歴に画像が累積して重くなる + ChatGPT 側の連続生成スロットリング）。
  → **`batch` コマンドのデフォルトを「1枚ごとに新規チャットへ遷移」に変更**（nanobanana 系スキル
  が毎回タブを開き直すのと同じ発想）。これで安定して大量枚数生成可能になった。旧動作（同一チャット
  連続）は `--same-chat` フラグで使えるが、4枚以上連続では非推奨。`batch_per_chat.py` のような
  外部スクリプトは不要になり、`cdp_chatgpt.mjs batch` 単独で完結する。
- **★スロットリング（最重要・これを忘れると激遅）**: CDP で繋いだだけのタブは Chrome に
  「バックグラウンドタブ」判定され throttle される → ChatGPT の画像生成・描画が **30分超に
  激遅化**する（`document.hidden === true`）。CDP 接続直後に `Page.bringToFront` +
  `Emulation.setFocusEmulationEnabled({enabled:true})` で「常に可視・フォーカスあり」と
  認識させて回避（実測 30分超→59秒）。`scripts/cdp_chatgpt.mjs` は接続直後に自動適用済み。
  さらに、`navigateToNewChat()` 内でも navigate 後に同じ設定を再適用する（navigate でリセット
  されるため）。詳細 `docs/cdp-direct-fallback.md`。
- **生成画像の検出セレクタ**: `main img` では拾えない。ChatGPT の生成画像は `src` に
  `backend-api/estuary/content?` を含み、`gizmo_id` を含まない `naturalWidth > 1000` の画像。
  プロフィールアバター（`public_content/enc/...`・正方形）や GPT アイコン（`gizmo_id` 付き 512px）
  と必ず区別する。
- **Node 18+ は WebSocket / fetch を標準搭載**。`ws` も `playwright` も pip/npm install も不要。
- `--remote-allow-origins=*` を付けないと Node からの WS 接続を Chrome が拒否する（Chrome 111+）。
- 巨大な base64（1〜3MB画像）は1回の `Runtime.evaluate` で返さず、`window` 変数に置いて
  スライス分割で受信する（スクリプトは対応済み）。

### MCP 版との使い分け

| 状況 | 使う方式 |
|---|---|
| `mcp__chrome-devtools__*` がツール一覧にある | MCP 版（下記「完全ワークフロー」） |
| MCP が未ロード（多くの場合こちら） | **CDP 直結方式（このセクション）** |

## 完全ワークフロー（1枚画像生成）

### Step 1: Chrome / DevTools 接続確認

```
mcp__chrome-devtools__list_pages
```

ChatGPT のタブが [selected] で表示されていればOK。されていない場合は `new_page` で開く。

### Step 2: テキストエリアにプロンプトを入力

```
mcp__chrome-devtools__take_snapshot
```

→ スナップショットから `textbox "ChatGPT とチャットする"` の uid を取得（例: `2_181`）

```
mcp__chrome-devtools__fill
  uid: 2_181
  value: <プロンプト本文>
```

### Step 3: Enter キーで送信

```
mcp__chrome-devtools__evaluate_script
  function: |
    () => {
      const ta = document.querySelector('div.ProseMirror, textarea#prompt-textarea, [contenteditable="true"]');
      ta.focus();
      ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', which: 13, keyCode: 13, bubbles: true }));
      return 'sent';
    }
```

### Step 4: 画像生成完了を待機（ポーリング）

```
mcp__chrome-devtools__evaluate_script
  function: |
    async () => {
      const TARGET = <現在のチャット内画像枚数 + 1>;
      const maxWait = 240000;
      const start = Date.now();
      while (Date.now() - start < maxWait) {
        const imgs = Array.from(document.querySelectorAll('main img')).filter(i => i.naturalWidth > 200);
        const uniq = new Set(imgs.map(i => i.src));
        if (uniq.size >= TARGET) return { count: uniq.size, latest: Array.from(uniq).pop() };
        await new Promise(r => setTimeout(r, 4000));
      }
      return { timedout: true };
    }
```

返ってきた `latest` が生成された画像URL（`https://chatgpt.com/backend-api/estuary/content?...`）。

### Step 5: 画像をfetchしてbase64化

```
mcp__chrome-devtools__evaluate_script
  function: |
    async () => {
      const url = '<Step 4 で取得した URL>';
      const resp = await fetch(url, { credentials: 'include' });
      const blob = await resp.blob();
      const buf = await blob.arrayBuffer();
      const bytes = new Uint8Array(buf);
      let bin = '';
      for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
      return { size: blob.size, b64: btoa(bin) };
    }
```

**注意**: 1〜3MBの画像なので戻り値が tool result max を超える可能性あり。
その場合、Claude Code は自動的に `tool-results/*.txt` にレスポンスを保存するので、そのファイルを Python で読み出して base64 を抽出する。

### Step 6: base64 → PNG ファイル保存

このスキル付属の `scripts/extract_b64_to_png.py` を使う:

```bash
python .claude/skills/chatgpt-image-cic-ss/scripts/extract_b64_to_png.py \
  --input "C:\Users\baseb\.claude\projects\...\tool-results\<最新tool-result>.txt" \
  --output "path/to/output.png"
```

または手書きで:

```python
import json, base64, re
with open(input_path, 'r', encoding='utf-8') as f:
    raw = f.read()
data = json.loads(raw)
text = data[0]['text']
m = re.search(r'\"b64\":\"([^\"]+)\"', text)
img_bytes = base64.b64decode(m.group(1))
with open(output_path, 'wb') as f:
    f.write(img_bytes)
```

## 画像添付（参照画像アップロード）

ChatGPT に画像を添付する方法は3つ。**nanobanana 系と同じように、キャラ参照画像・スタイル参照画像・テンプレート画像を入れられる**。

### 方法A: MCP 版 `upload_file`（最も簡単・推奨）

`mcp__chrome-devtools__*` がロードされているセッションで使う。

```
# 1. 添付ボタンの uid を取得
mcp__chrome-devtools__take_snapshot

# 2. snapshot から「ファイルを添付」「画像をアップロード」相当のボタン or
#    隠し input[type=file] の uid を見つける（例: 2_45）

# 3. upload_file でローカル画像を直接添付
mcp__chrome-devtools__upload_file
  uid: 2_45
  filePath: "C:\\path\\to\\character_sheet.png"

# 4. 添付サムネイルが表示されるのを待つ
mcp__chrome-devtools__wait_for
  text: "添付"   # またはファイル名

# 5. プロンプト入力 → 送信（通常の手順）
mcp__chrome-devtools__fill
  uid: <textbox_uid>
  value: "このキャラを以下の構図で描いてください: ..."
```

複数枚添付したい場合は手順3を繰り返す（ChatGPT は1メッセージに最大10枚程度の画像を添付可能）。

### 方法B: クリップボード経由ペースト（CDP 直結方式でも使える）

Python で画像をクリップボードにコピー → ChatGPT のエディタ上で paste イベントを発火させる。

```python
# 1. 画像をクリップボードへ
import subprocess
subprocess.run([
  "powershell", "-Command",
  f"Set-Clipboard -Path '{abs_image_path}'"
])
```

```javascript
// 2. CDP 経由で paste をエディタに送る
mcp__chrome-devtools__evaluate_script
  function: |
    async () => {
      const ed = document.querySelector('div.ProseMirror, [contenteditable="true"]');
      ed.focus();
      // ペーストイベントを ProseMirror に発火
      const dt = new DataTransfer();
      // 画像はクリップボード API 経由で読み出してから DataTransfer に乗せる
      const items = await navigator.clipboard.read();
      for (const it of items) {
        for (const type of it.types) {
          if (type.startsWith('image/')) {
            const blob = await it.getType(type);
            dt.items.add(new File([blob], 'paste.png', { type }));
          }
        }
      }
      ed.dispatchEvent(new ClipboardEvent('paste', {
        clipboardData: dt, bubbles: true, cancelable: true
      }));
      return 'PASTED_IMAGE';
    }
```

`nanobanana-cic-ss` の Step 2 / `docs/cic-clipboard-method.md` と同じパターン。

### 方法C: ドラッグ＆ドロップ（参考）

`upload_file` が見つからない場合の最終手段。エクスプローラから ChatGPT のチャット欄にドラッグしてもらう（人間操作）。自動化したい場合は方法 A/B を使う。

### 制限事項

- **CDP 直結スクリプト（`cdp_chatgpt.mjs`）も画像添付に対応済み（2026-06-12〜）**。`gen <promptFile> <out> --attach <img> ...`（複数可）、または `batch` の manifest 各エントリに `"attach":["abs\\ref1.png", ...]` を付ける。内部で `DOM.setFileInputFiles` を使い参照画像（キャラシート/テンプレ等）を添付してから送信する。MCP 版（方法A）・クリップボード経由（方法B）も引き続き利用可。
- ChatGPT 側の制限: 1メッセージあたり画像10枚程度まで。1枚あたり 20MB 以内推奨。
- 添付画像のサイズが極端に大きい（数千×数千 px）と GPT Image が解釈に失敗することがある → 事前に 1024px 程度にリサイズ推奨。

---

## ★添付画像の「文字」を絶対に崩したくない時 → マゼンタ空枠方式（2026-08-08 確立）

```
┌─────────────────────────────────────────────────────────────────────┐
│  GPT Image は添付画像を「そのまま貼らず再描画」する。               │
│  絵は似せられるが、中の文字は高確率で崩れる。                       │
│  文字を含む画像（漫画のコマ・スクショ・図解）は添付してはいけない。 │
└─────────────────────────────────────────────────────────────────────┘
```

実害（どらいちAIO案件のA+コンテンツ・両冊）:
「税理士」→「**税椎士**」／「創業40年」→「創業**由年**」／「一番もったいないんです」→「一番**にいないです**」。
Amazonの商品ページは画像をタップで拡大表示できるため、崩れは必ず読まれる。

### 方式

**AIには絵を描かせず、`#FF00FF` のベタ塗り矩形（空き枠）だけを置かせる。**
デザイン（バナー・背景・スマホ枠・傾き・影・レイアウト）はAI生成のまま活かし、
空き枠に**実画像を機械合成**する。文字は元画像そのものなので崩れようがない。

```bash
# 1. 空き枠つきの下地を生成（通常どおり batch）
node .../cdp_chatgpt.mjs batch manifest_frames.json

# 2. 枠を確認 → 実画像を差し込む
python .claude/skills/aplus-content-ss/scripts/frame_fill.py --detect <base.png>
python .claude/skills/aplus-content-ss/scripts/frame_fill.py cfg.json
```

プロンプトに必ず書くこと（詳細と実例は `aplus-content-ss/SKILL.md`「マゼンタ空枠方式」）:

- `FLAT SOLID MAGENTA (#FF00FF), 100% opaque, completely uniform color`
- `EMPTY placeholders` ＋ 中に何も描くな（no drawings / no text / no gradient / no shadow / no border）
- 各枠の**縦横比**。数値だけでは守られない（**全部1.5前後に寄る**）ので
  `almost 16:9 like a TV screen` `a 21:9 cinema letterbox strip` `ALMOST A SQUARE`
  `TALL PORTRAIT` のような**形の喩え**を添える
- **枠同士を絶対に重ねない・25px以上あける**（重なるとマゼンタが連結して1枚として検出される）
- `Magenta must appear ONLY inside the placeholders`

同じ考え方の先行例: QRコードの貼り込み・LINE友だち追加画面の精密合成（`line-promo-image-ss`）。

## プロンプト設計のコツ

ChatGPT は「画像生成して」と言わないとWeb検索を始めることがある。プロンプト先頭で明示する:

```
DALL-E / GPT Image で画像を1枚生成してください。Web検索は不要です。

【画像生成の指示】
- アスペクト比: <16:9 / 1:1 / 9:16 など>
- スタイル: <editorial illustration / photo / vector など>
- 色: <HEX 値で明示>
- 要素: <具体的なオブジェクトのリスト>
- 文字・ロゴ・人物は一切入れない (NO text, NO letters, NO logos, NO people)
- 中央に余白（テキストオーバーレイ用）など用途を伝える
- 品質目標: Linear / Vercel / Stripe / Honeybook 水準
```

- ★**図解に文字を入れる場合、「英字を一切入れるな」を一律に書かない**（2026-08-31 追記）。
  **本文に英字で出てくる語（JPEG / PNG / AI / ChatGPT など）は図解でも英字のまま出す**。禁止するのはそれ以外の文字体系。
  実例: note H2 で `JPEG`/`PNG` まで禁止した結果「ジェイペグ」「ピング」とカタカナで生成され、本文の表記とずれて1枚作り直した（2026-08-26）

## 複数枚連続生成のコツ

同じチャット内で連続生成すれば、ChatGPT が文脈を保持してくれて品質が安定する:

```
1枚目: <プロンプト>
ChatGPT: <生成1>
2枚目: 「ありがとう！次にもう1枚、同じスタイルで色違いの画像を…」
ChatGPT: <生成2>
...
```

## トラブルシューティング

| 症状 | 原因 | 対処 |
|------|------|------|
| `Could not connect to Chrome` | Chrome がデバッグポート起動してない | Step 1 のコマンドで再起動 |
| ChatGPT が Google ログインに飛ぶ | セッション切れ | Chrome 上で手動ログイン → 再開 |
| ChatGPT がWeb検索を始める | プロンプトが曖昧 | 「画像を生成」を冒頭に明示 |
| 「規約違反」と返ってくる | 人物が実在風 / 著作権抵触 | プロンプトを抽象化（イラスト風・架空） |
| 画像が返ってこない | プラン不足 | Plus/Team/Enterprise プランか確認 |
| **全枚「画像生成タイムアウト {ready:false,timedout:true}」が連続し、タブのURLが `?prompt-textarea=…` になっている** | **送信ボタンの実クリックが React を通らず、素の GET 送信になっている**（2026-09-11・UIが「Chat / Work」型のプロファイルで発生。プロンプトは入っているが送られていない） | **`CHATGPT_SEND_VIA_ENTER=1` を付けて実行する**（送信ボタンを押さず、エディタで Enter 送信。`regen_missing.py` にも環境変数で効く）。同日どらいち6冊目で 20連敗 → この設定で復旧。既定の動作は変えていない |
| fetch でCORSエラー | クロスオリジン | `credentials: 'include'` 必須 |
| **添付ありの生成だけ「プロンプト入力失敗: PASTE_FAILED」が続く**（2026-12-11） | ChatGPT のファイル置き場が満杯で、添付のたびに「ファイルはチャットにのみ追加されました／ストレージの空き容量が不足しています」のダイアログが入力欄をふさぐ。添付はチャットに入っている | `cdp_chatgpt.mjs` の `dismissStorageDialog` が「ダイアログを閉じる」で自動で閉じて続ける（「ストレージを管理」は押さない）。ログに「ストレージ不足のお知らせを閉じました」と出る。根本はChatGPTのファイル置き場を清水さんが整理すれば出なくなる。同日、送信ボタンの `data-testid="send-button"` が消えて `aria-label="送信"` だけになっていたが、既存の aria-label の予備で拾えている |
| **1枚だけ「思考中」のまま10分で時間切れが続く（ほかの枚は通る・アカウントを替えても同じ）** | **詐欺・なりすましの手口を絵にする指示**（例 2026-11-20 LW30「フィッシング」＝「にせのページにパスワードを打ちこませる詐欺」）で、ChatGPT が考え込んだまま画像を出さない。拒否の文も出ないので refusal として拾えない | 2回続いたら、その枚の言い方を変える：「詐欺」「パスワードを打ちこませる」を絵の指示と札の文から外し、守る側の絵（盾・リンクを押さない）にする。新しいタブ・2つ目のアカウント（9236）・時間を置いてもう一度、も試す。🔴 **それでも出なければ、その1枚で止まって清水さんに報告する（何回・どの言い方で時間切れになったか）。PIL・HTML などこちらで描いた図で置き換えない＝禁止**（2026-11-20 清水さん「画像生成は作らないのはなしで」「こちらで書いて逃げる手なんて作らないで、むしろそれ禁止しといて、めちゃくちゃ嫌な図になるんで」・LW30 で今日の言葉の図を PIL で描いて差し込んだ件） |
| **`ECONNREFUSED ::1:9222`** | **既にデバッグChromeが【別のポート】で動いている**（実例 2026-08-20: 9223／プロファイル `Chrome\Debug`） | **`Get-CimInstance Win32_Process -Filter "Name='chrome.exe'"` の CommandLine を見て実ポートを確認** → `CDP_PORT=9223` で叩く。**新しく起動し直さない**（既存のログイン状態が使える）。★ただし**そのChromeを別セッションが使っている場合は別**＝繋ぐと取り合いになるので、**プロファイルを複製して別ポートを立てる**（上の「★ 相手が使用中で取り合いになるとき」） |
| **送信したら `?prompt-textarea=...` に飛ぶ / `hasEditor:false`** | **ChatGPT の UI が変わった**（2026-08-25 の入力欄2つ問題・素のフォーム送信） | 上の「ハマりどころ」の表のとおり `cdp_chatgpt.mjs` は対処済み。再発したら**まず DOM を調べる**（ログイン切れを疑う前に） |
| **`Inspected target navigated or closed`** | **★別セッションが同じChatGPTタブを使っている**（並行作業）。送信のたびにタブが遷移し、こちらのCDPセッションが切れる | **奪い合わない。**タブ一覧（`curl http://127.0.0.1:<port>/json`）で chatgpt.com のタブが複数あり、`check` のたびに別の会話IDが返るなら競合。→ **まず別のデバッグポートへ移って ChatGPT のまま続ける**（手順は上の「★ 相手が使用中で取り合いになるとき」）。`codex-image-gen-ss` へ落とすのはそれでも駄目なときだけ。**どちらも清水さんの承認を取ってから** |

## サンプルプロンプト集

### Editorial Premium SaaS Background（背景装飾、横長）
```
DALL-E / GPT Image で画像を1枚生成してください。Web検索は不要です。
- アスペクト比: 16:9 (1792x1024)
- スタイル: editorial illustration, premium feminine SaaS aesthetic
- 色: <HEX1>, <HEX2> のソフトグラデーション + gold accent
- 要素: floating elements (stars, dotted patterns, vines), paper-grain texture
- 中央に大きな余白（テキスト重ね用）
- NO text, NO letters, NO logos, NO people
- Linear / Vercel / Stripe / Honeybook 水準
```

### Honeybook 風キャラクターイラスト（人物、1:1）
```
DALL-E / GPT Image で画像を1枚生成してください。
- アスペクト比: 1:1 (1024x1024)
- 描写: <人物の特徴・行動・小道具>
- スタイル: editorial illustration, watercolor + light pencil lines + subtle gold foil sparkle
- 色: ivory background, soft pink/peach skin tones, rose gold accents, sage green
- ムード: 大人っぽいエレガントなフェミニン（chibiアニメ調は避ける）
- NO text, NO letters, NO logos
```

### 透過風コーナー装飾（1:1、白背景）
```
DALL-E / GPT Image で画像を1枚生成してください。
- アスペクト比: 1:1
- 構図: 左上コーナーにブーケ、右下は真っ白な空白
- ブーケ内容: <花の種類リスト>, ribbon
- スタイル: watercolor + fine ink linework + subtle gold foil
- 用途: SaaSブランドウォーターマーク、ページコーナー装飾
- Flodesk / Honeybook 風
```

## 関連スキル

- `nanobanana-devtools-ss` — Gemini 版（DevTools方式）フォールバック1
- `nanobanana-cic-ss` — Gemini 版（CIC方式）フォールバック2
- `nanobanana-pro-api-ss` — Gemini API直接（サーバー用）フォールバック3

## 履歴

- 2026-08-26: **専用タブ機能を追加**（`new-tab` サブコマンド ＋ `CHATGPT_TARGET_ID`）。
  複数セッションが同じ Chrome を共有すると同じ ChatGPT タブを奪い合って両方壊れるため
  （清水さん指示「他のセッションでデバッグ競合しないように作ってね」）。既定動作は変えていない。
  バックアップ: `scripts/cdp_chatgpt.mjs.bak-20260826`

- 2026-08-25: ChatGPT の入力欄が作り替わり、**スクリプトが1枚も生成できない状態**になっていたのを修正。入力欄の選び方（表示されている方を選ぶ）・送信（実マウスクリック）・入力（実クリック＋`Input.insertText`）・送信後の画面遷移からの**自動再接続**の4点。音声プレイヤーのホーム画面アイコン制作中に発覚。バックアップ: `scripts/cdp_chatgpt.mjs.bak-20260825`

- 2026-05-11: 初版作成。LP AutoMaker のデザインリニューアル時に Gemini 3 Pro Image が503で動かず、ChatGPTを Chrome DevTools MCP で操作して6枚の装飾画像を生成した経験を元にしている。
- 2026-05-22: CDP 直結方式（MCP 不要・Claude Code 再起動不要）追加。15枚生成で実証。
- 2026-05-24: 古着転売Kindle本のテスト画像生成中、同一チャット内で4枚以上連続生成すると「送信ボタンが押されない・2枚目以降が生成されない」事象を発見。`batch` のデフォルト動作を **「1枚ごとに新規チャットへ遷移」**に変更（後方互換として `--same-chat` フラグを残置）。`new-chat` サブコマンドと `gen --new-chat` オプションも追加。これにより `batch_per_chat.py` のような外部 loop スクリプトを書かずに済むようになった。
- 2026-08-12: どらいちAIO 3冊目の漫画生成で、**添付した参照画像がChatGPTに届かないまま送信される**事象が発覚（ChatGPTが「添付画像を参照できる状態になっていません」と返答し、3ページ・約25分を空振り）。`attachFiles` を「サムネが実際に増えた file input を採用する」方式に変更し、generateOne は**添付が確認できなければ送信せずエラーで停止**するようにした。旧版は最後の file input に入れて確認せず送信していた。バックアップ: `scripts/cdp_chatgpt.mjs.bak-20260812`
- 2026-08-12: saveImage に **Pillow フォールバック**を追加。作業フォルダによっては `sharp` を解決できず（実例: OneDrive 配下の書籍フォルダから実行）、旧版は警告だけ出して**中身PNGのまま `.jpg` で保存**していた（Kindle は拡張子で判定するため実害あり）。`sharp` が使えない場合はローカルの Python + Pillow（quality=92 / progressive / subsampling=0）で変換する。どらいちAIO 3冊目の表紙で発覚し、同案件のフォルダから実地検証済み。

## ★ 画像プロンプトの検品5問（書いたあとに見る・2026-09-11 追記・出典: kn-20260902-gpe-5-principles）

生成の前に、書いたプロンプト（manifest の1枚ぶん）を5問で自己採点する。全部○でなくてよいが、×の理由を言えること。

| # | 問い | ×のときの手 |
|---|---|---|
| 1 | **方向性は1つに絞れているか**（画風・照明・時間帯・屋内外が主語と矛盾していないか） | 衝突する語をその枚だけ外す（`browser-image-gen-own-tab.md` 被写体違い） |
| 2 | **出力形式を指定したか**（縦横比・枚数・文字の有無・余白） | 黄金ルール `nanobanana-prompts`（原本・読むだけ） |
| 3 | **参考画像を添付したか**（キャラシート・スタイル参照。添付は3〜5枚まで） | `--attach` / manifest `attach[]` |
| 4 | **機械で検品する形になっているか**（縦横比・コンタクトシート・md5） | `contact_sheet.py`／`manga-quality.md` |
| 5 | **工程を分けたか**（下地→差し込み→微修正。1枚で全部を頼んでいないか） | `lp-banner-ss` のマゼンタ空枠／`cover-partial-fix.md` |

「平均的なプロンプトはインターネット全体の平均を返す」。5問のどれかが×のまま流すと平均の絵が返る。
型の説明は `docs/writing-guides/prompting.md`「📕 #15」。

### 検品5問の補足（2026-09-11 追記・#15 ②の束）
- 問1の見方: **形式の行（油絵／ストックフォト）と被写体の行を分けて書く**。形式は中身も連れてくるので、衝突したら形式側を疑う（`kn-20260902-gpe-image-format-modifier`）。**品質語（4k／artstation）も方向性の一種**で、題材まで寄る。主題と相性の悪いサイト名を足さない（`kn-20260902-gpe-quality-booster`）
- 当たり探し: **1枚ずつ試さない**。語を1つ変えた版を同時に出し `contact_sheet.py` で並べる（同時生成は2本までなので 2×3 程度）。当たりが出たらその1本を固定（`kn-20260902-gpe-grid-search`）。削る候補は「beautiful」「very」「medium shot」＝ほぼ効いていない語（`kn-20260902-gpe-prompt-shorten`）

## ★ 2026-10-21 追記 ― 添付した絵を「少しだけ直させる」ときは `--edit` を付ける

- 症状: ChatGPT の画面には画像ができているのに `gen` が「画像生成タイムアウト」で終わる（LINEスタンプ うるちゃんの胸の模様だけ直す生成で2回）
- 原因: 生成後の「添付画像の複製ではないか」の見張り（`isAttachEcho`・dHash の距離 40 以下を捨てる）。少しだけ直した絵は添付とほぼ同じなので距離 8 になり、正しい出来上がりが捨てられて待ち直し→時間切れになった
- 直し: `gen ... --edit`／manifest の `"edit": true`／`CHATGPT_EDIT_MODE=1` で dHash の判定だけ外す（md5 一致・150KB 未満の判定は残る）。添付の絵を元に構図を保ったまま画風だけ変える生成も、距離が 40 に近くなるので `--edit` を付ける（v3 と v2 で 55）
- 時間切れで止まったら、画面に画像が出ていないかを見て `grab <out>` で取り出せる

## ★ 2026-09-18 追記 ― 添付が「すでにアップロードされています」で止まるとき（K5 サムネで4回連続）

- 原因: ChatGPT の file input が5本になった（`upload-files` / `upload-photos` / `upload-media` / `upload-camera` / `upload-media-files`）。後ろの input に入れると黙って受け取られ（composer のサムネが増えない）、次の input で同じ画像を入れた時点で重複ダイアログになる。一意コピー（pixelSalt）は無関係
- 直した場所: `cdp_chatgpt.mjs` の `attachFilesInner` ＝ `#upload-files` があれば最初に試す（無い UI では従来どおり後ろから）。重複ダイアログはエラーで止めず次の input へ
- 切り分けの手: `DOM.setFileInputFiles` を input 0 から順に入れて、blob: の img が増えた input が正解（K5 では input[0]）

---

## 開発1（このPC）から引き継いだ記述（2026-12-03 にキット版へ入れ替えたとき残したもの）

- manifest の添付は `"attach"` が正式。以前このPCで使っていた `"attachImages"` も `cdp_chatgpt.mjs` と `regen_missing.py` で読める（互換のため・2026-12-03）
- 入れ替え前の版は `cdp_chatgpt.mjs` 16KB（2026-09）・SKILL.md 486行（2026-07）

## ★書籍表紙3パターン生成 確定ワークフロー（2026-06-06 確立）

キャラクター付き電子書籍の表紙をスタイル参照＋キャラクターシート添付で3パターン一括生成する確定手順。

### フォルダ構成

```
output/<プロジェクト>/
├── characters/          # キャラクターシート（ハルカ.png / エイ.png / センパイ.png 等）
├── page_prompts/        # 表紙プロンプトテキスト（cover_v3.txt / v4.txt / v5.txt 等）
├── images/              # 出力先
└── manga_covers_batch.json  # バッチ定義
```

### manga_covers_batch.json テンプレート

```json
[
  {
    "promptFile": "C:/Users/User/dev/move/output/<project>/page_prompts/cover_v3.txt",
    "out": "C:/Users/User/dev/move/output/<project>/images/cover_v3.png",
    "attachImages": [
      "C:/Users/User/Downloads/<スタイル参照画像>.png",
      "C:/Users/User/dev/move/output/<project>/characters/<キャラ1>.png",
      "C:/Users/User/dev/move/output/<project>/characters/<キャラ2>.png",
      "C:/Users/User/dev/move/output/<project>/characters/<キャラ3>.png"
    ]
  },
  { "...v4..." },
  { "...v5..." }
]
```

**添付順序**: スタイル参照画像を先頭（1枚目）→ キャラクターシートを続ける。プロンプト内で "Use the FIRST attached image as layout reference. Use the other attached images as character references." と明記する。

### 実行手順

```powershell
# 1. Chrome をデバッグ起動（Debug Data プロファイル必須）
Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList `
  '--remote-debugging-port=9222','--remote-allow-origins=*', `
  '--user-data-dir=C:\Users\User\AppData\Local\Google\Chrome\Debug Data', `
  '--no-first-run','https://chatgpt.com/'
```

```bash
# 2. 接続確認
cd C:/Users/User/dev/move
node ".claude/skills/chatgpt-image-devtools-ss/scripts/cdp_chatgpt.mjs" check
# → hasEditor: true を確認

# 3. 3パターン一括生成（バックグラウンド推奨）
node ".claude/skills/chatgpt-image-devtools-ss/scripts/cdp_chatgpt.mjs" \
  batch "output/<project>/manga_covers_batch.json"
```

### 実績（ai-kabu-attack 2026-06-06）

- v3（白背景・高密度テキスト型）: 2539 KB ✅
- v4（ネイビー背景・インパクト型）: 2644 KB ✅
- v5（クリーム背景・プロフェッショナル型）: 2522 KB ✅
- 成功率: 3/3（失敗0）

### ★過去の表紙を参考画像にする際は必ず「一定のアレンジ」を加える（2026-07-31確立・必須）

過去の書籍表紙（同シリーズ以外の書籍を含む）を参考画像として添付する場合、絵柄のタッチ・情報密度・レイアウトの「型」だけを参考にし、以下は**必ず変える**（指示されなくても自分から変える）。

- **キャラクターの容姿**: 髪型・髪色・眼鏡の有無・服装は、参考画像とは明確に別人とわかるレベルで変える。参考画像に写っている人物とほぼ同じ容姿にしない
- **レイアウトの細部**: チェックリストの配置（縦一列 vs 2×2グリッド等）、スマホモックアップの位置、統計/実績ボックスの位置など、要素の骨格（帯→タイトル→サブタイトル→情報ブロック→帯という大枠）は踏襲しつつ、具体的な配置は変化をつける

**Why:** 「AIエージェント電脳せどり」表紙制作時、1回目の生成が既存の「AI×せどり」シリーズ表紙とキャラクターがほぼ同一に見えてしまい、ユーザーから明示的な修正依頼を受けた。修正後の版（キャラクターデザイン変更+レイアウト再構成）が高く評価され、「今後は指示がなくても一定のアレンジを加えるように」と明言された。関連: [[feedback_series_cover_color_differentiation]]（こちらはシリーズ内の巻ごとの差別化ルール。今回のルールはシリーズ内外を問わず、参考画像を使う表紙制作全般に適用される、より広いルール）。

**How to apply:** 表紙生成プロンプトを書く際、参考画像を添付する指示文に必ず「添付画像の具体的な容姿・レイアウム細部をそのまま模倣せず、髪型・髪色・眼鏡等でアレンジを加える」旨を明記する。生成後は参考画像と並べて「一目で別物とわかるか」を自己チェックしてから提示する。ユーザーがさらに違う方向のアレンジを求めた場合は、その都度アレンジの方向性を変える（同じアレンジパターンを使い回さない）。

---

## 履歴

- 2026-07-31: 過去表紙を参考にする際の「必ずアレンジを加える」ルールを確立（ユーザー明示指示）。
- 2026-06-06: 書籍表紙3パターン生成ワークフロー確立。`batch` + `attachImages`（スタイル参照+キャラクターシート4枚）でキャラクター一致率が大幅向上。ユーザー高評価。
- 2026-05-11: 初版作成。LP AutoMaker のデザインリニューアル時に Gemini 3 Pro Image が503で動かず、ChatGPTを Chrome DevTools MCP で操作して6枚の装飾画像を生成した経験を元にしている。

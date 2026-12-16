# 作業データを Cドライブ → Googleドライブ へ定期的に移す（2026-12-16 開始）

ユーザー指示（2026-12-16）「動画などの重いデータの保存先を、定期的に Cドライブから Googleドライブに移したい」「わかりやすいようにファイルを整理して」。

## 仕組み
- スクリプト: `scripts/archive_to_gdrive.ps1`／設定: `scripts/archive_to_gdrive.json`
- 自動実行: タスクスケジューラ `ArchiveToGoogleDrive`（毎週日曜 22:00・PCが切れていたら次に起動したとき）
- 動き: 14日以上ファイルを触っていないフォルダを、Googleドライブにコピーし、全ファイルの名前と大きさを照合してから Cドライブ側を消す。合わなければ消さない
- 1回に移すのは 5GB まで（移した分は Googleドライブのアップロードが終わるまで Cドライブの一時置き場 `AppData\Local\Google\DriveFS` に残るため）。Cの空きが 5GB を切りそうなら飛ばす
- node_modules・__pycache__・.git は移さない（npm install で作り直せる）
- 記録: Googleドライブの `00_移動の記録.csv`（いつ・元の場所・移した先）／PC側 `%LOCALAPPDATA%\archive_to_gdrive\run.log`

## Googleドライブの置き場（G:\マイドライブ\claude）
| フォルダ | 中身 |
|---|---|
| 01_電子書籍\<本> | 本ごとの原稿・画像・Word。Kindle紹介文（ebook-listings-<本>）は本のフォルダの中の `Kindle紹介文` |
| 02_競馬\予想レポート\<年-月>\<日付> | デスクトップ `競馬予想レポート` の日付フォルダ |
| 02_競馬\予想レポート\レース別の動画 | `○○2026-video` |
| 02_競馬\動画・SNS素材 | output の競馬関係 |
| 03_動画・ショート | 動画素材・書き出した動画 |
| 04_その他 | どれにも当たらないもの |

2026-12-12 に手で移した `dev_move_output` の27冊は `01_電子書籍` にまとめ直した。

## 移さないもの（設定の keep）
- スキル・手順書が雛形として場所を書いているもの: output の `営業` `shared-bgm` `share` `keiba_sns` `keiba_youtube` `pharmacist_100days` `ai-mercari-sedori` `yt-thumbnail-noa-script` `research`／競馬予想レポートの 20260412・20260524・20260830・20260912・20261108・20261115・20261122・20261123・20261128・20261129・20261206・20261213
- 競馬予想レポートの日付フォルダと `-video` 以外（`daily_pdca` `profiles` `scripts` など、プログラムが読む置き場）
- **スキルや手順書に新しく「雛形は ○○ フォルダ」と書いたら、そのフォルダを keep に足す**

## 使い方
```
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\archive_to_gdrive.ps1 -DryRun   # 何が移るか見るだけ
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\archive_to_gdrive.ps1 -MaxGB 4  # 手で回す
```
戻すときは、記録の「移した先」のフォルダを「元の場所」へコピーする。

## 初回の結果（2026-12-16）
- 205フォルダ・約9.5GBを3回（4GB・5GB・0.5GB）に分けて移した。エラー0。Cの空き 10.6GB → 18.5GB
- 保存先アカウント: Googleドライブ（パソコン版）にログインしている1アカウント（ユーザー了承済み）
- アップロードが終わったかは `%LOCALAPPDATA%\Google\DriveFS\Logs\drive_fs.txt` の最後の `active_uploads: 0` で確かめる。一時置き場（DriveFS フォルダ）の容量は終わったあとも残るので目安にならない

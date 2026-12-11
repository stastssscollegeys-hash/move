// cdp_chatgpt.mjs — Chrome リモートデバッグ経由で ChatGPT 画像生成（MCP 不要・汎用版）
// =============================================================================
// chrome-devtools MCP / claude-in-chrome が使えない時でも、Chrome のリモート
// デバッグポート(9222)に Node から直接 CDP を話して ChatGPT を操作する方式。
// Node 18+ 標準の WebSocket / fetch のみ使用。追加インストール一切不要。
//
// 【前提】Chrome をリモートデバッグ起動しておくこと（Chrome 146/148 は DebugData 必須）:
//   "C:\Program Files\Google\Chrome\Application\chrome.exe" ^
//     --remote-debugging-port=9222 --remote-allow-origins=* ^
//     --user-data-dir="C:\Users\baseb\AppData\Local\Google\Chrome\DebugData" ^
//     --no-first-run https://chatgpt.com/
//   → その Chrome で ChatGPT 契約アカウント(Plus/Team/Enterprise)にログイン
//
// 【使い方】
//   node cdp_chatgpt.mjs check                                  接続確認・ChatGPT の状態表示
//   node cdp_chatgpt.mjs new-chat                               ChatGPT を新規チャット画面に遷移
//   node cdp_chatgpt.mjs gen <promptFile> <outPath> [--new-chat] [--attach <img> ...] [--edit]
//       `--edit` = 添付した絵を少しだけ直させるとき（添付とそっくりな出来上がりを「添付の複製」と誤判定して捨てない）
//       promptFile の内容で1枚生成→保存。`--new-chat` で生成前に新規チャットへ遷移
//       `--attach <絶対パス>` を複数指定すると参照画像（キャラシート/テンプレ等）を添付して生成
//   node cdp_chatgpt.mjs grab <outPath>                         生成済みの最新画像をDLして保存
//   node cdp_chatgpt.mjs batch <manifest.json> [--same-chat]
//        manifest.json = [{"prompt":"...","out":"abs\\path.png","attach":["abs\\ref1.png", ...]}, ...]
//                     or [{"promptFile":"abs\\p.txt","out":"abs\\path.png"}, ...]
//        attach: 各生成前に添付する参照画像（キャラシート/テンプレ等）の絶対パス配列（省略可）
//        デフォルトで【1枚ごとに新規チャットへ遷移】する（ChatGPT の連続生成詰まり対策）
//        `--same-chat` を付けると旧動作（同一チャット内で連続生成）に戻る
//        ★2026-08-26: 2枚以上なら既定で【2タブ並列】（清水さん「ChatGPT だけでいい。全部丸にしておきたい」）
//          自分専用タブを2枚作り、交互に割って自分自身を2本の子プロセスで走らせ、終了後にタブを閉じる。
//          止める: `--tabs 1` ／ 変える: `--tabs N` か 環境変数 REGEN_TABS=N（3以上は未計測）
//          実測 6枚: 逐次 6分20秒 → 2タブ 2分55秒（約2.2倍）。1枚の生成時間は並列でも落ちない
//   環境変数 CDP_PORT でポート変更可（既定 9222）
//
// 【2026-06-12 追記】参照画像の添付に対応（manifest の attach[] / gen の --attach）。
// これまで添付は manga-produce-kobetsu-ss 同梱の cdp_chatgpt_attach.mjs にしか無く、
// 共有版は attach を無言で無視していた（漫画キャラシートが添付されない事故の原因）。
// 本版で attach を取り込み「どちらのスクリプトを呼んでも添付される」状態にした。
//
// 【2026-05-24 追記】
// 同一チャット内で 4枚以上の連続画像生成を行うと、ChatGPT が UI 不安定（送信ボタン押下不可・生成詰まり）
// になる事象を実証。`batch` のデフォルトを「1枚ごとに新規チャット遷移」に変更（Pattern: nanobanana
// 系スキルが毎回タブを開き直すのと同じ発想）。旧動作は `--same-chat` で利用可能。
// =============================================================================
// ── コンポーザ（入力欄）のセレクタ ────────────────────────────────
// ★2026-08-25: ChatGPT の入力欄が ProseMirror(contenteditable) から
//   素の <textarea placeholder="ChatGPT に質問"> に変わった。両方に対応する。
//   旧セレクタのままだと hasEditor:false になり1枚も生成できない。
const ED_SEL = '#prompt-textarea, div.ProseMirror, [contenteditable="true"], form textarea, textarea[placeholder]';
// ★入力欄は2つある（ProseMirror と mobile-splash の textarea）。
//   「実際に表示されている方」を選ぶ。見えていない方を掴むと入力が入らない。
const ED_FIND = `(() => {
  const cands = [...document.querySelectorAll(${JSON.stringify(ED_SEL)})];
  const vis = cands.filter(e => {
    const r = e.getBoundingClientRect();
    return r.width > 40 && r.height > 10 && getComputedStyle(e).visibility !== 'hidden';
  });
  const pick = vis.find(e => e.id === 'prompt-textarea')
    || vis.find(e => e.isContentEditable)
    || vis[0] || cands.find(e => e.id === 'prompt-textarea') || cands[0] || null;
  return pick;
})()`;

import { writeFileSync, readFileSync, unlinkSync, statSync, existsSync } from 'fs';
import { execFile, spawn } from 'child_process';
import { createHash } from 'crypto';
import { dirname, join, basename } from 'path';
import { fileURLToPath } from 'url';

// 上限でアカウントを移ると、ポートが変わる（2026-11-01）＝ let
let PORT = process.env.CDP_PORT || '9222';
let DEBUG_HOST = `http://localhost:${PORT}`;
const SELF = fileURLToPath(import.meta.url);
const DEFAULT_TABS = 1;   // 並列タブ数の既定（★値の正本はここ。regen_missing.py にも同じ既定がある）
                          // 2026-08-29 清水さん指示で 2 → 1。2本並列だと ChatGPT が
                          // 「リクエストが多すぎます」を返して結構な頻度で止まるため。
                          // 並列に戻すときは --tabs 2 か REGEN_TABS=2 を明示する

// ── ★2026-08-27 最小化した専用Chromeを勝手に前面へ引きずり出さない（清水さん指示） ──
//   `Page.bringToFront` は CDP の Target.activateTarget で、Windows では【最小化したウィンドウを
//   復元して最前面に出し、キーボードフォーカスまで奪う】。画像1枚ごとに新規チャットへ飛ぶので
//   生成のたびに発火し、作業中の入力が専用Chromeに吸われていた。
//   スロットリング回避に実際に効いているのは `Emulation.setFocusEmulationEnabled`（ページに
//   「フォーカスがある」と思わせるAPI。OSウィンドウには触らない）と、起動フラグ
//   --disable-backgrounding-occluded-windows / --disable-renderer-backgrounding /
//   --disable-background-timer-throttling の方なので、前面化そのものは不要。
//   ★従来どおり前面に出したいときは CHATGPT_BRING_TO_FRONT=1 を付ける。
const BRING_TO_FRONT = process.env.CHATGPT_BRING_TO_FRONT === '1';
async function stayAwake(c) {
  if (BRING_TO_FRONT) { try { await c.send('Page.bringToFront'); } catch {} }
  // ページ側に「可視・フォーカスあり」と思わせる（ここがスロットリング回避の本体）
  try { await c.send('Emulation.setFocusEmulationEnabled', { enabled: true }); } catch {}
  // 最小化で frozen 判定になっていたら起こす（対応していない環境では無視される）
  try { await c.send('Page.setWebLifecycleState', { state: 'active' }); } catch {}
}

// ChatGPT 生成画像だけを拾うセレクタ（プロフィールアバター・GPTアイコンを除外）。
// 生成画像は src に backend-api/estuary/content? を含み gizmo_id を含まない大サイズ画像。
// ★添付した参照画像も estuary/content? URL になり naturalWidth>1000 で衝突するため、
//   user メッセージコンテナ内（添付画像が入る場所）を除外して生成物だけを拾う。
//   生成画像は role 属性ancestorを持たない（role=null）。これを誤ると「添付したキャラ
//   シートそのもの」をDLしてしまう事故が起きる（実機確認済み 2026-06-11）。
// ★2026-08-07 修正: サイズ判定を naturalWidth > 1000 から「長辺 > 1000」に変更。
//   縦長（ポートレート）で生成すると 887x1774 のように幅が1000px未満になり、
//   生成できているのに検出されず「画像生成タイムアウト」になっていた（自社HPの縦長LPバナーで発覚）。
//   アバター(512px)・GPTアイコンは長辺でも1000px未満なので除外条件は維持される。
// ★2026-09-24: 生成画像の src が `blob:https://chatgpt.com/…`（alt「生成画像1」）で返るようになり、
//   estuary だけを見ていた検出が全部タイムアウトした（古賀さん1冊目のキャラシート3枚）。blob も拾う。
//   添付画像も blob なので、ユーザー側の発言内と alt「ユーザーの添付画像」は除外する。
const GEN_IMGS = `[...document.querySelectorAll('img')].filter(i => (i.src.includes('backend-api/estuary/content?') || i.src.startsWith('blob:https://chatgpt.com/')) && !i.src.includes('gizmo_id') && Math.max(i.naturalWidth, i.naturalHeight) > 1000 && !i.closest('[data-message-author-role="user"]') && !/添付|attached|uploaded/i.test(i.alt || ''))`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ── ★2026-08-27 同時生成の上限＝アカウント全体で【2本】（清水さん指示「同時生成2本までは反映させて」） ──
//   3本同時（フォーク3本×1タブ）で ChatGPT が「リクエストが多すぎます。会話へのアクセスを一時的に制限」を返し、
//   全部が止まった。セッション・フォーク・タブをまたいで数えるため、ロックファイルで機械的に絞る。
//   ・スロット = %LOCALAPPDATA%\chatgpt-image-gen-slots\slot-N.lock（N = 1..MAX）。生成1枚の間だけ握る
//   ・空きが無ければ 5秒ごとに待つ（待ち時間は生成タイムアウトに含めない）
//   ・持ち主が死んでいる／12分より古いロックは古いものとみなして奪う（落ちたプロセスで詰まらない）
//   ・上限は環境変数 CHATGPT_MAX_CONCURRENT で変えられる（既定 2。上げるのは清水さんの判断）
//   ・親プロセスが既にスロットを握って呼ぶ場合は CHATGPT_SLOT_HELD=1 を渡すと二重取得しない
import { openSync, closeSync, mkdirSync, readdirSync } from 'fs';
import { tmpdir, homedir } from 'os';
// ★2026-11-13 Mac でも動くように（清水さん「普段使いをマックスタジオに逃がしたい」「一番はデブツールをちゃんと動かすこと」）。
//   Windows は今までどおり（LOCALAPPDATA・TEMP）。Mac はどちらも無いので OS の一時フォルダ（regen_missing.py と同じ場所）を使う。
//   前は '.'（その時の作業フォルダ）に落ちていた＝Mac では順番待ちと上限の印がフォルダごとにばらける形だった
const IS_WIN = process.platform === 'win32';
// ★2026-11-13 Mac には `python` コマンドが無い（/usr/bin/python3 だけ）。PIL を使う3か所（保存の変換・添付の写し返し検知・最後の変換）が
//   ENOENT で黙って失敗し、画像が保存されない形になっていた。Windows は今までどおり `python`
const PY = process.env.PYTHON_EXE || (IS_WIN ? 'python' : 'python3');
const TMP_DIR = process.env.TEMP || tmpdir();
const SLOT_MAX = Math.max(1, parseInt(process.env.CHATGPT_MAX_CONCURRENT || '2', 10) || 2);
const SLOT_DIR = join(process.env.LOCALAPPDATA || TMP_DIR, 'chatgpt-image-gen-slots');
const SLOT_STALE_MS = 12 * 60 * 1000;
function pidAlive(pid) {
  try { process.kill(pid, 0); return true; } catch (e) { return e && e.code === 'EPERM'; }
}
function tryTakeSlot(path) {
  try {
    const fd = openSync(path, 'wx');
    writeFileSync(fd, JSON.stringify({ pid: process.pid, t: Date.now() }));
    closeSync(fd);
    return true;
  } catch (e) {
    if (e.code !== 'EEXIST') throw e;
    // 古いロックの回収
    try {
      const info = JSON.parse(readFileSync(path, 'utf-8'));
      const age = Date.now() - (info.t || 0);
      if (age > SLOT_STALE_MS || !pidAlive(info.pid)) { unlinkSync(path); return tryTakeSlot(path); }
    } catch (_) { /* 読めない・消せない → 使用中とみなす */ }
    return false;
  }
}
async function acquireSlot() {
  if (process.env.CHATGPT_SLOT_HELD) return null;
  mkdirSync(SLOT_DIR, { recursive: true });
  let waited = 0;
  for (;;) {
    for (let n = 1; n <= SLOT_MAX; n++) {
      const p = join(SLOT_DIR, `slot-${n}.lock`);
      if (tryTakeSlot(p)) { if (waited) console.log(`  （空き待ち ${Math.round(waited / 1000)} 秒 → slot-${n}）`); return p; }
    }
    if (!waited) console.log(`  順番待ち: 同時生成の上限（${SLOT_MAX}本）に達しているので、空くのを待ちます…`);   // 2026-10-27「順番待ち」の語＝見張り役 watch_pipeline.py が「動いている」とみなす
    await sleep(5000); waited += 5000;
  }
}
function releaseSlot(p) { if (p) { try { unlinkSync(p); } catch (_) { /* 既に無い */ } } }

// ★2026-08-26 追加（清水さん指示「他のセッションでデバッグ競合しないように作ってね」）
//   既定は従来どおり「最初に見つかった chatgpt.com タブ」。
//   環境変数 CHATGPT_TARGET_ID にタブID（/json の id）を渡すと【そのタブだけ】を使う。
//   複数セッションが同じ Chrome を共有していても、各セッションが自分専用タブを
//   `new-tab` で作って ID を固定すれば奪い合いが起きない。
//   ⚠ 指定したタブが消えていたら、黙って他人のタブへフォールバックしない（エラーで止める）。
async function getChatGPTTarget() {
  const res = await fetch(`${DEBUG_HOST}/json`);
  const tabs = await res.json();
  const want = process.env.CHATGPT_TARGET_ID;
  if (want) {
    const pinned = tabs.find((x) => x.id === want);
    if (!pinned) throw new Error(`CHATGPT_TARGET_ID=${want} のタブが見つかりません（閉じられた可能性）。他セッションのタブは使いません`);
    return pinned.webSocketDebuggerUrl;
  }
  const t = tabs.find((x) => x.type === 'page' && x.url.includes('chatgpt.com'));
  if (t) return t.webSocketDebuggerUrl;
  // ★2026-11-13 Mac Studio で見つかった: 9223 の Chrome に chatgpt.com のタブが1枚も無いと `check`・`new-tab` まで
  //   ここで止まっていた（Windows は専用 Chrome を chatgpt.com 付きで立ち上げるので起きない）。
  //   タブが無ければ裏で1枚開いて続ける。タブがあるときの動きは今までどおり
  console.log(`  Chrome ${PORT} に chatgpt.com のタブが無いので、裏で1枚開きます`);
  const made = await openOwnTab();
  if (!made || !made.webSocketDebuggerUrl) throw new Error(`ChatGPT タブが見つかりません（Chrome ${PORT} に chatgpt.com を開いてください）`);
  // 開いた直後は document.body がまだ無い（check が innerText で落ちた）。chatgpt.com に着いてから少し待つ
  for (let i = 0; i < 40; i++) {
    const now = (await (await fetch(`${DEBUG_HOST}/json`)).json()).find((x) => x.id === made.id);
    if (now && now.url.includes('chatgpt.com')) break;
    await sleep(500);
  }
  await sleep(3000);
  return made.webSocketDebuggerUrl;
}

// 自分専用の ChatGPT タブを新しく開いて、その ID を返す（競合回避用）
// ★2026-08-27: `/json/new` は【前面タブ】として開くので、最小化した専用Chromeが復帰してしまう。
//   ブラウザ側 WS の Target.createTarget( background: true ) で【裏のまま】作る。
//   古い Chrome 等で background が効かない場合は従来の /json/new に落ちる。
async function openOwnTab() {
  try {
    const ver = await (await fetch(`${DEBUG_HOST}/json/version`)).json();
    if (ver.webSocketDebuggerUrl) {
      const b = new CDP(ver.webSocketDebuggerUrl);
      await b.connect();
      try {
        const { targetId } = await b.send('Target.createTarget', {
          url: 'https://chatgpt.com/', background: true,
        });
        for (let i = 0; i < 20; i++) {
          const tabs = await (await fetch(`${DEBUG_HOST}/json`)).json();
          const t = tabs.find((x) => x.id === targetId);
          if (t && t.webSocketDebuggerUrl) return t;
          await sleep(300);
        }
      } finally { b.close(); }
    }
  } catch { /* 下の従来経路へ */ }
  const res = await fetch(`${DEBUG_HOST}/json/new?https://chatgpt.com/`, { method: 'PUT' });
  const t = await res.json();
  return t;
}

// ── ★2026-11-01 上限に当たったら次のアカウントへ（ChatGPT を操作するこの部品の中で）──────────
//   清水さん「チャットジーピーティーで画像生成を操作するところに入れておけば全部通るよね」。
//   前は regen_missing.py だけが切り替えていたので、gen / batch を直接呼ぶ約15のスキル（サムネ・バナー等）は止まるだけだった。
//   並び＝config/chatgpt-accounts.json。上限の印は regen_missing.py と同じファイル（%TEMP%/chatgpt-image-exhausted.json）。
//   全部上限なら、いちばん早く戻るアカウントまで待つ。止める＝CHATGPT_ACCOUNT_SWITCH=0。
//   regen_missing.py から呼ばれたとき（CHATGPT_SWITCH_BY_PARENT=1）は、二重に移らないよう親に任せる。
const ACCOUNTS_FILE = join(dirname(SELF), '..', '..', '..', '..', 'config', 'chatgpt-accounts.json');
const EXHAUSTED_FILE = join(TMP_DIR, 'chatgpt-image-exhausted.json');
// Chrome の場所とプロファイルの置き場（2026-11-13 Mac 対応）。Mac の作業用プロファイルは ~/.chrome-debug/<名前>（9/29 から 9223＝DebugSubaru がある）。
// 変えたいときは環境変数 CHROME_EXE・CHROME_PROFILE_ROOT
const CHROME_EXE = process.env.CHROME_EXE || (IS_WIN
  ? 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe'
  : '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome');
const PROFILE_ROOT = process.env.CHROME_PROFILE_ROOT || (IS_WIN
  ? join(process.env.LOCALAPPDATA || '', 'Google', 'Chrome')
  : join(homedir(), '.chrome-debug'));
const SWITCH_ON = process.env.CHATGPT_ACCOUNT_SWITCH !== '0' && process.env.CHATGPT_SWITCH_BY_PARENT !== '1';

function readJson(p, dflt) { try { return JSON.parse(readFileSync(p, 'utf-8')); } catch { return dflt; } }
function accountsCfg() { const d = readJson(ACCOUNTS_FILE, {}); return { accs: d.accounts || [], hours: Number(d.reset_hours || 3) }; }
function exhausted() { return readJson(EXHAUSTED_FILE, {}); }
// ★2026-11-01 清水さん「僕の画面には15時13分にもう一度お試しくださいって書いてあるんだけど、その深夜っていうのはどういう判断なんだ」
//   印の時刻＋reset_hours で戻る時刻を決め打ちしていた。上限の文に出る時刻を読み、その時刻に戻るように印をずらす（印の形は同じ）
let LAST_LIMIT_TEXT = '';
function limitUntil(text) {
  // 「上限は4時間後にリセット」「in 4 hours」の形（2026-11-01 y151 の画面＝別のセッションが見つけた）
  const r = String(text || '').match(/(\d+)\s*時間(?:\s*(\d+)\s*分)?\s*後|in\s+(\d+)\s*hours?(?:\s*(?:and\s*)?(\d+)\s*min)?/i);
  if (r) return Date.now() / 1000 + (+(r[1] || r[3]) * 3600) + (+(r[2] || r[4] || 0) * 60);
  const m = String(text || '').match(/(午前|午後|AM|PM|am|pm)?\s*(\d{1,2})\s*[:：時]\s*(\d{2})\s*分?\s*(AM|PM|am|pm)?/);
  if (!m) return null;
  let h = +m[2]; const mi = +m[3]; const ap = (m[1] || m[4] || '').toLowerCase();
  if ((ap === '午後' || ap === 'pm') && h < 12) h += 12;
  if ((ap === '午前' || ap === 'am') && h === 12) h = 0;
  if (h > 23 || mi > 59) return null;
  const d = new Date(); d.setHours(h, mi, 0, 0);
  let t = d.getTime() / 1000; if (t < Date.now() / 1000 - 60) t += 86400;
  return t;
}
function markExhausted(name) {
  const d = exhausted(); const until = limitUntil(LAST_LIMIT_TEXT);
  d[name] = until ? until - accountsCfg().hours * 3600 : Date.now() / 1000;
  if (until) console.log(`  ${name} は ChatGPT の画面の時刻で ${new Date(until * 1000).toLocaleString('ja-JP')} に戻る`);
  writeFileSync(EXHAUSTED_FILE, JSON.stringify(d), 'utf-8');
}
async function portUp(port) { try { const r = await fetch(`http://127.0.0.1:${port}/json/version`); return r.ok; } catch { return false; } }

async function startBrowser(acc) {
  if (await portUp(acc.port)) return true;
  const prof = join(PROFILE_ROOT, acc.profile);
  const ch = spawn(CHROME_EXE, [`--remote-debugging-port=${acc.port}`, '--remote-allow-origins=*',
    '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding', '--disable-background-timer-throttling',
    `--user-data-dir=${prof}`, '--no-first-run', '--no-default-browser-check', '--start-minimized', 'https://chatgpt.com/'],
  { detached: true, stdio: 'ignore' });
  ch.unref();
  for (let i = 0; i < 30; i++) { await sleep(1000); if (await portUp(acc.port)) return true; }
  return false;
}

// 上限の様子を1行で（止まるとき・待つときに必ず出す）
function limitNote() {
  const { accs, hours } = accountsCfg();
  if (!accs.length) return '※ 上限で移るアカウントの一覧＝config/chatgpt-accounts.json（いまは無い）';
  const ex = exhausted(), now = Date.now() / 1000;
  const rows = accs.map((a) => {
    const t = ex[a.name] || 0;
    if (now - t < hours * 3600) { const d = new Date((t + hours * 3600) * 1000); return `${a.name}（${a.port}）は ${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')} まで上限`; }
    return `${a.name}（${a.port}）は使える`;
  });
  return `※ アカウント：${rows.join('／')}。増やすなら config/chatgpt-accounts.json に1行（決まり＝browser-image-gen-own-tab.md 7-b）`;
}

// 今のアカウントに上限の印を付け、使える次のアカウントへ移る。移った先の { port, tabId } を返す
async function switchAccount() {
  const { accs, hours } = accountsCfg();
  if (!accs.length) return null;
  let cur = String(PORT);
  const now0 = accs.find((a) => String(a.port) === cur);
  if (now0) markExhausted(now0.name);
  for (;;) {
    const ex = exhausted(), now = Date.now() / 1000;
    const free = accs.filter((a) => now - (ex[a.name] || 0) > hours * 3600 && String(a.port) !== cur);
    for (const acc of free) {
      if (!(await startBrowser(acc))) { console.log(`  アカウント ${acc.name}（ポート ${acc.port}）のブラウザが立ち上がらない＝飛ばす`); continue; }
      PORT = String(acc.port); DEBUG_HOST = `http://localhost:${PORT}`;
      try {
        const t = await openOwnTab();
        process.env.CDP_PORT = PORT; process.env.CHATGPT_TARGET_ID = t.id;
        console.log(`  ⇄ 上限のため、アカウント ${acc.name}（ポート ${acc.port}・タブ ${t.id.slice(0, 8)}）に切り替えて続けます`);
        return { port: PORT, tabId: t.id };
      } catch (e) {
        console.log(`  アカウント ${acc.name} で専用タブを作れない（${String(e.message).slice(-120)}）＝飛ばす`);
      }
    }
    if (free.length) { console.log('  使えるはずのアカウントに移れなかった。10分待って試し直します（ブラウザとログインを確かめる）'); await sleep(600000); continue; }
    const soon = accs.reduce((m, a) => ((ex[a.name] || 0) < (ex[m.name] || 0) ? a : m), accs[0]);
    const wait = Math.max(60, Math.round((ex[soon.name] || 0) + hours * 3600 - now));
    console.log(`  どのアカウントも上限中。${soon.name} が戻るまで ${Math.round(wait / 60)} 分待ちます\n  ${limitNote()}`);
    await sleep(Math.min(wait, 1800) * 1000);
    cur = '';   // 待ったあとは今のアカウントにも戻ってよい
  }
}

class CDP {
  constructor(wsUrl) { this.wsUrl = wsUrl; this.seq = 0; this.pending = new Map(); }
  connect() {
    return new Promise((resolve, reject) => {
      this.ws = new WebSocket(this.wsUrl);
      this.ws.addEventListener('open', () => resolve());
      this.ws.addEventListener('error', (e) => reject(new Error('WS error: ' + (e.message || e))));
      this.ws.addEventListener('message', (ev) => {
        let msg; try { msg = JSON.parse(ev.data); } catch { return; }
        if (msg.id && this.pending.has(msg.id)) {
          const p = this.pending.get(msg.id);
          this.pending.delete(msg.id);
          if (msg.error) p.reject(new Error(JSON.stringify(msg.error)));
          else p.resolve(msg.result);
        }
      });
    });
  }
  send(method, params = {}) {
    const id = ++this.seq;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async evaluate(expression, awaitPromise = false) {
    let r;
    try {
      r = await this.send('Runtime.evaluate', {
        expression, returnByValue: true, awaitPromise, userGesture: true,
      });
    } catch (e) {
      // ★2026-08-25: 送信直後は ChatGPT が /c/<id> へ遷移してセッションが切れる。
      //   繋ぎ直して1回だけやり直す（生成の待ち受けが道半ばで死ぬのを防ぐ）。
      if (!/navigated or closed|Session with given id not found|WebSocket|readyState/i.test(String(e && e.message))) throw e;
      await this.reconnect();
      r = await this.send('Runtime.evaluate', {
        expression, returnByValue: true, awaitPromise, userGesture: true,
      });
    }
    if (r.exceptionDetails) {
      throw new Error('JS例外: ' + (r.exceptionDetails.exception?.description || JSON.stringify(r.exceptionDetails)));
    }
    return r.result.value;
  }
  // ★2026-08-25: 送信すると ChatGPT が /c/<id> へ遷移し、この WS が無効になる
  //   （"Inspected target navigated or closed"）。同じタブへ繋ぎ直して継続する。
  async reconnect() {
    try { this.ws.close(); } catch {}
    this.pending.clear();
    for (let i = 0; i < 20; i++) {
      await sleep(1000);
      try {
        this.wsUrl = await getChatGPTTarget();
        this.seq = 0;
        await this.connect();
        await stayAwake(this);
        return true;
      } catch {}
    }
    throw new Error('CDP の再接続に失敗しました');
  }
  close() { try { this.ws.close(); } catch {} }
}

// 遷移で切れていたら繋ぎ直してから評価する
async function evalSafe(cdp, expression, awaitPromise = false) {
  try {
    return await cdp.evaluate(expression, awaitPromise);
  } catch (e) {
    if (!/navigated or closed|Session with given id not found|WebSocket/i.test(String(e.message))) throw e;
    await cdp.reconnect();
    return cdp.evaluate(expression, awaitPromise);
  }
}

async function checkState(cdp) {
  return cdp.evaluate(`(() => {
    const ed = (${ED_FIND});
    const imgs = ${GEN_IMGS};
    return {
      url: location.href, title: document.title,
      hasEditor: !!ed, imageCount: imgs.length,
      bodyHead: document.body.innerText.slice(0, 160).replace(/\\s+/g, ' '),
    };
  })()`);
}

async function listImageSrcs(cdp) {
  return cdp.evaluate(`${GEN_IMGS}.map(i=>i.src).filter((v,i,a)=>a.indexOf(v)===i)`);
}

// ── 参照画像の添付（キャラシート・テンプレ等） ─────────────────────
// composer 内のプレビューサムネ枚数を数える（blob:/data: の img）
async function countComposerThumbs(cdp) {
  return cdp.evaluate(`(() => {
    const imgs = [...document.querySelectorAll('img')].filter(i => /^blob:|^data:/.test(i.src));
    return imgs.length;
  })()`);
}

// ★2026-08-29: 添付のたびに【別名かつ中身も別】のコピーを作って渡す。
// 同じ画像を繰り返し添付すると ChatGPT が
// 「このファイルはすでにアップロードされています」を出す（清水さん指摘）。
//   ・第1版はファイル名だけ変えた → 添付の【失敗】は消えたが、
//     ChatGPT は【中身のハッシュ】で重複を見ているのでメッセージは残った
//   ・第2版は PNG/JPEG の終端より後ろに乱数を数バイト足した（ファイルのハッシュは毎回変わる）
//   ・★2026-08-31 第3版: それでもダイアログが再発（清水さん「これ突破できてない」）。
//     ChatGPT 側が【デコード後のピクセル内容】で重複を見るようになったとみられ、
//     末尾の乱数では突破できない。→ Pillow で【右下隅1ピクセルの最下位ビット】を毎回変える
//     （±1の色差＝知覚不可・生成結果に影響しない・ピクセルのハッシュが毎回変わる）。
//     Pillow が使えない環境では従来の末尾乱数だけ（saveImage の sharp→Pillow フォールバックと同じ発想）
function pixelSalt(src, dst) {
  return new Promise((resolve) => {
    const code = [
      'import sys, random',
      'from PIL import Image',
      'src, dst = sys.argv[1], sys.argv[2]',
      'im = Image.open(src)',
      'im.load()',
      'if im.mode == "P":',                       // パレット画像は index±1 が別色になりうるので実色に展開
      '    im = im.convert("RGBA")',
      'w, h = im.size',
      // 位置も値も乱数にする（最下段のランダムな1ピクセル・下位2ビットをランダム値に）。
      // 固定位置の最下位ビットXORだと変化が数通りしかなく、2回目で同じピクセルに戻って衝突した（実測）
      'x, y = random.randrange(w), h - 1',
      'p = im.getpixel((x, y))',
      'if isinstance(p, int):',
      '    im.putpixel((x, y), max(0, min(255, (p & ~3) | random.randrange(4))))',
      'else:',
      '    p = list(p)',
      '    for c in range(min(3, len(p))):',
      '        p[c] = (p[c] & ~3) | random.randrange(4)',
      '    im.putpixel((x, y), tuple(p))',
      'ext = dst.rsplit(".", 1)[-1].lower()',
      'if ext in ("jpg", "jpeg"):',
      '    im = im.convert("RGB")',
      '    im.save(dst, quality=95, subsampling=0)',
      'else:',
      '    im.save(dst)',
    ].join('\n');
    execFile(PY, ['-c', code, src, dst], { windowsHide: true }, (err) => resolve(!err && existsSync(dst)));
  });
}

async function uniqueCopies(files) {
  const dir = join(process.env.TEMP || process.env.TMP || '/tmp', 'chatgpt-attach-uniq');
  try { mkdirSync(dir, { recursive: true }); } catch {}
  const out = [];
  for (let i = 0; i < files.length; i++) {
    const f = files[i];
    const m = /(\.[A-Za-z0-9]+)$/.exec(f);
    const dst = join(dir, 'a' + process.pid + '_' + Date.now() + '_' + i + (m ? m[1] : '.png'));
    const ok = await pixelSalt(f, dst);           // ① ピクセルを1点だけ変えたコピー
    if (!ok) {
      writeFileSync(dst, readFileSync(f));        //   Pillow が使えなければ素のコピー
      console.log('  ⚠ pixelSalt が使えないため末尾乱数のみで一意化します（重複ダイアログが再発しうる）');
    }
    const salt = Buffer.from(String(Math.random()) + '|' + Date.now() + '|' + process.pid);
    writeFileSync(dst, Buffer.concat([readFileSync(dst), salt]));   // ② 末尾乱数（ファイルハッシュも変える保険）
    out.push(dst);
  }
  return out;
}

function cleanupCopies(files) {
  for (const f of files) { try { unlinkSync(f); } catch {} }
}

// CDP の DOM.setFileInputFiles で file input に参照画像を流し込む
async function attachFiles(cdp, origFiles) {
  const files = await uniqueCopies(origFiles);
  try {
    // ★2026-10-04: 新規チャットへ切り替えた直後は composer が描き直し中で、取った file input の nodeId が古くなり
    //   setFileInputFiles が黙って失敗することがある（K7 のサムネで3回連続。8秒待ってから入れると通った）。
    //   失敗したら待って input を取り直し、最大3回まで試す
    let lastErr;
    for (let attempt = 1; attempt <= 3; attempt++) {
      try { return await attachFilesInner(cdp, files); }
      catch (e) { lastErr = e; console.log(`  添付やり直し ${attempt}/3（${e.message}）`); await sleep(4000); }
    }
    throw lastErr;
  } finally {
    setTimeout(() => cleanupCopies(files), 120000);   // 送信が済むまで実体を残す
  }
}

// 「このファイルはすでにアップロードされています」ダイアログが出ていたら OK を押して閉じる。
// 閉じたら true（＝この添付は失敗している。呼び出し側は新しい一意コピーで取り直すこと）
async function dismissDuplicateDialog(cdp) {
  return evalSafe(cdp, `(() => {
    const dlg = [...document.querySelectorAll('[role="dialog"],[role="alertdialog"]')]
      .find(d => /すでにアップロード|already been uploaded|already uploaded/i.test(d.innerText || ''));
    if (!dlg) return false;
    const ok = [...dlg.querySelectorAll('button')].find(b => /^(OK|ＯＫ|閉じる|Close)$/i.test((b.textContent || '').trim()))
      || dlg.querySelector('button');
    if (ok) ok.click();
    return true;
  })()`);
}

// ★2026-12-11: ChatGPT のファイル置き場が満杯だと、添付のたびに「ファイルはチャットにのみ追加されました／
//   ストレージの空き容量が不足しているため…」のダイアログが出て入力欄をふさぎ、プロンプトが入らない（PASTE_FAILED）。
//   添付そのものはチャットに入っているので、「ダイアログを閉じる」で閉じて続ける（「ストレージを管理」は押さない）。
//   閉じたら true
async function dismissStorageDialog(cdp) {
  return evalSafe(cdp, `(() => {
    const dlg = [...document.querySelectorAll('[role="dialog"],[role="alertdialog"]')]
      .find(d => /ストレージ|空き容量|storage is full|out of storage|storage limit/i.test(d.innerText || ''));
    if (!dlg) return false;
    const btns = [...dlg.querySelectorAll('button')];
    const close = btns.find(b => /閉じる|Close|Dismiss/i.test((b.getAttribute('aria-label') || '') + (b.textContent || '')))
      || btns.find(b => !/管理|Manage/i.test(b.textContent || ''));
    if (close) close.click();
    return !!close;
  })()`);
}

async function attachFilesInner(cdp, files) {
  const doc = await cdp.send('DOM.getDocument', { depth: -1 });
  const q = await cdp.send('DOM.querySelectorAll', { nodeId: doc.root.nodeId, selector: 'input[type=file]' });
  let nodeIds = q.nodeIds || [];
  if (!nodeIds.length) {
    // 添付ボタンを押して input を出現させる
    await cdp.evaluate(`(() => {
      const b = [...document.querySelectorAll('button')].find(x => /添付|ファイル|attach|upload/i.test((x.getAttribute('aria-label')||'')+ (x.textContent||'')));
      if (b) b.click(); return !!b;
    })()`);
    await sleep(1200);
    const doc2 = await cdp.send('DOM.getDocument', { depth: -1 });
    const q2 = await cdp.send('DOM.querySelectorAll', { nodeId: doc2.root.nodeId, selector: 'input[type=file]' });
    nodeIds = q2.nodeIds || [];
  }
  if (!nodeIds.length) throw new Error('file input が見つかりません（添付UIを開けませんでした）');
  // 最後の file input（画像添付用が後方にあることが多い）に設定
  // 【2026-08-12 追記】どの file input が composer に効いているかは ChatGPT の UI 改修で変わる。
  // 後ろから順に試し、プレビューのサムネが実際に増えたものだけを採用する。
  // 従来は最後の1つに入れて終わりで、反映されなくても気づかず「未添付のまま送信」していた
  // （どらいちAIO 3冊目の漫画で発覚。ChatGPT が「添付画像を参照できません」と返し3ページ空振り）。
  const base = await countComposerThumbs(cdp);
  let duplicateDialogSeen = false;
  // ★2026-09-18: いまの ChatGPT は file input が5本（upload-files / upload-photos / upload-media / upload-camera /
  //   upload-media-files）。後ろの input に入れると黙って受け取られ、そのあと別 input で同じ画像を入れると
  //   「すでにアップロードされています」になる（K5 のサムネで4回連続）。実測で通るのは先頭の `#upload-files`。
  //   → `#upload-files` があればそれを最初に試し、無い UI では従来どおり後ろから試す
  // ★2026-10-04: ChatGPT の UI がまた変わり、file input は3本（id は _r_c_ / _r_b_ / _r_a_ のような自動名・#upload-files は無い）。
  //   後ろから試すと添付が入らず「composer のサムネが増えない」で止まった（K7 のサムネ）。実測で通るのは
  //   先頭の accept="image/*,video/*"。→ #upload-files が無ければ「accept に image を含む最初の input」を先に試す
  // ★2026-10-21: 先頭の画像 input（accept="image/*"）が multiple なしになり、2枚入れても1枚しか入らず
  //   waitForUploads が「2枚そろう」を待ち続けて「添付が完了しませんでした」で止まった（AI社員ファネルのキャラ・2台とも）。
  //   → 2枚以上のときは「image を受ける multiple の input」を先に選ぶ（実測: 入力欄に2枚そろった）
  const preferIdx = await cdp.evaluate(`(() => { const a = [...document.querySelectorAll('input[type=file]')];
    const u = a.findIndex(i => i.id === 'upload-files'); if (u >= 0) return u;
    if (${files.length} > 1) { const m = a.findIndex(i => /image/.test(i.accept || '') && i.multiple); if (m >= 0) return m; }
    return a.findIndex(i => /image/.test(i.accept || '')); })()`);
  const order = [];
  if (Number.isInteger(preferIdx) && preferIdx >= 0 && preferIdx < nodeIds.length) order.push(preferIdx);
  for (let k = nodeIds.length - 1; k >= 0; k--) if (!order.includes(k)) order.push(k);
  for (const i of order) {
    try { await cdp.send('DOM.setFileInputFiles', { files, nodeId: nodeIds[i] }); } catch { continue; }
    for (let w = 0; w < 8; w++) {
      await sleep(1500);
      if (await dismissDuplicateDialog(cdp)) {
        // 重複ダイアログはこの添付が拒否された印。閉じて【次の file input】を試す。
        // ★2026-09-18 実測: ChatGPT の file input が5本になり、最後の `upload-media-files` に入れると
        // 一意なファイルでも「すでにアップロードされています」が出る。先頭の `upload-files` なら通る。
        // 全 input で駄目だったときだけ下のエラーで止める（一意コピーで取り直す運用は従来どおり）
        console.log('  input[' + i + '] は重複ダイアログ → 次の input を試す');
        duplicateDialogSeen = true;
        break;
      }
      if ((await countComposerThumbs(cdp)) > base) { console.log('  添付OK: input[' + i + '] / ' + files.length + '枚'); return; }
    }
  }
  throw new Error('添付が反映されませんでした（composer のサムネが増えない）');
}

// 添付プレビューが expected 枚そろい、【アップロードが終わる】まで待つ
// ★2026-10-15: サムネが出た直後（src が blob: でスピナーが回っている間）はまだアップロード中。
//   従来は枚数だけ見て送っていたため、ChatGPT が「添付画像を参照できない」と返すことがあった
//   （漫画LP で実測・完了まで約6秒）。manga-produce-kobetsu-ss/cdp_chatgpt_attach.mjs と同じ判定にした＝
//   入力欄（form）の中のサムネが expected 枚・blob: が残っていない・スピナーが無い、が2回続いたら完了。
//   form が見つからない UI では従来どおり枚数だけで判定する
async function waitForUploads(cdp, expected, maxMs = 60000) {
  const start = Date.now();
  let okStreak = 0;
  while (Date.now() - start < maxMs) {
    const s = await evalSafe(cdp, `(() => { const f = document.querySelector('form'); if (!f) return null;
      const im = [...f.querySelectorAll('img')].filter(i => /^blob:|^data:|estuary/.test(i.src));
      return { n: im.length, blob: im.filter(i => i.src.startsWith('blob:')).length,
               busy: f.querySelectorAll('[role="progressbar"], .animate-spin').length }; })()`);
    let ok;
    if (s && typeof s === 'object') ok = s.n >= expected && s.blob === 0 && s.busy === 0;
    else ok = (await countComposerThumbs(cdp)) >= expected;
    okStreak = ok ? okStreak + 1 : 0;
    if (okStreak >= 2) { console.log(`  アップロード完了 ${expected}枚（${Math.round((Date.now() - start) / 1000)}秒）`); return true; }
    await sleep(2000);
  }
  return false;
}

// ★2026-10-15: 「添付画像のエコー」ガード（manga-produce-kobetsu-ss から移植・2026-09-05 どらいちAIO 5冊目で13枚中4枚の事故）
//   ChatGPT が画像を返さず、添付した参照画像の【再アップロード品】を生成画像の場所に出すことがある。
//   md5 は再エンコードで変わるので、(a) 添付と md5 一致 (b) 150KB 未満 (c) dHash の距離 40 以下 のどれかなら捨てて待ち直す
const ECHO_CHECK_PY = join(dirname(SELF), '..', '..', 'manga-produce-kobetsu-ss', 'scripts', '_attach_echo_check.py');
// ★2026-10-21: 添付した絵を「少しだけ直させる」とき（胸の模様だけ直す等）は、正しい出来上がりが添付とほぼ同じ絵になる。
//   dHash の距離が 8 で ECHO と判定されて捨てられ、待ち直して時間切れになった（LINEスタンプ うるちゃん v2fix で2回）。
//   直させる生成だけ `--edit`（gen）／manifest の "edit": true／CHATGPT_EDIT_MODE=1 で dHash の判定を外す。md5 一致と小さすぎるは残す
// ★2026-10-22: ↑の `--edit` は「呼ぶ側が付け忘れると効かない」ので、翌日に付けずに呼ばれて同じ時間切れが再発した
//   （AI社員ファネルの横長画像・カード1枚だけ差し替え・dHash 19〜31 の見込み）。判定器そのものを直した＝
//   dHash で似ていても、画素のブロック差が 8 以上の箇所があれば「添付を直した絵」として通す（_attach_echo_check.py 冒頭に実測）。
//   `--edit` は無くても動く。互換のため残す
let EDIT_MODE = process.argv.includes('--edit') || process.env.CHATGPT_EDIT_MODE === '1';
function md5Of(buf) { return createHash('md5').update(buf).digest('hex'); }
async function isAttachEcho(cand, outPath, attach) {
  const attachMd5 = new Set(attach.map((f) => { try { return md5Of(readFileSync(f)); } catch { return ''; } }).filter(Boolean));
  if (attachMd5.has(md5Of(cand))) return 'md5 が添付と同じ';
  if (cand.length < 150000) return `${Math.round(cand.length / 1024)}KB（生成画像としては小さすぎる）`;
  if (EDIT_MODE) return '';
  if (!existsSync(ECHO_CHECK_PY)) return '';
  const tmp = outPath + '.cand.tmp.png';
  try {
    writeFileSync(tmp, cand);
    const out = await new Promise((resolve) => execFile(PY, [ECHO_CHECK_PY, tmp, ...attach],
      { encoding: 'utf-8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }, (e, so) => resolve(e ? '' : String(so).trim())));
    if (out.includes('添付を直した絵')) console.log(`  添付に似ていますが、直した箇所があるので生成物として扱います（${out.split(' ').slice(0, 4).join(' ')}）`);
    return out.startsWith('ECHO') ? out : '';
  } finally { try { unlinkSync(tmp); } catch {} }
}

// 既知 src 集合に無い「新しい生成画像」が現れるまで待つ（長い会話の DOM 仮想化にも強い）
// ★2026-10-23: 「第三者コンテンツとの類似性」などの断りの文が出たら、6分待たずにすぐ refused を返す。
//   清水さん「止まってたらちゃんと判断してくれない」「寓話の動画は放置で作ることが多いからこれで止まるとマジで困る」。
//   それまでは断られても画像が出るまで待ち続け、6分後に「タイムアウト」とだけ出ていた（理由が見えない・時間を捨てる）。
//   asstBefore＝送信前のアシスタントの返事の数。それより後の返事だけを見る（同じ会話の前の断りを拾わない）
const REFUSAL_RE = '第三者コンテンツ|安全基準に違反|コンテンツポリシー|content polic|third-party content|similarity to third|violat';
// ★2026-10-23 夜 直し: 断りの文は data-message-author-role="assistant" の枠の外に出る（その枠の中身は空だった）。
//   枠の中だけ見ていたので1回も検知できず、c15 で6分止まった（清水さん「また止まってるよ」）。
//   → 画面（main）の文の中の「断りの文」の出現回数を数え、送る前より増えたら断られたとみなす
const REFUSAL_COUNT_JS = `(() => { const t = (document.querySelector('main') || document.body).innerText || '';
  const m = t.match(new RegExp(${JSON.stringify(REFUSAL_RE)}, 'gi')); return m ? m.length : 0; })()`;
async function countAssistant(cdp) {
  return cdp.evaluate(REFUSAL_COUNT_JS);
}
// ★2026-10-31: 画像の上限（1日の枚数・多すぎる依頼）の文が出たら、すぐ limited を返す。
//   regen_missing.py が「LIMITED:」の印を見て、config/chatgpt-accounts.json の次のアカウントのブラウザへ自動で移る
//   （清水さん「ジェミニの音声が上限いったらアカウント切り替え…と同じようにこっちも設定しておいてほしい」）
const LIMIT_RE = '上限に達し|制限に達し|リクエストが多すぎ|画像の作成数|image generation limit|hit the (?:image |daily )?limit|reached (?:the|your) (?:image |daily )?limit|too many requests|limit resets|制限がリセット';
const LIMIT_COUNT_JS = `(() => { const t = (document.querySelector('main') || document.body).innerText || '';
  const m = t.match(new RegExp(${JSON.stringify(LIMIT_RE)}, 'gi')); return m ? m.length : 0; })()`;
async function waitForNewImage(cdp, knownSrcs, maxWaitMs = 360000, asstBefore = -1, limBefore = -1) {
  const js = `(async () => {
    const KNOWN = new Set(${JSON.stringify(knownSrcs)});
    const maxWait = ${maxWaitMs};
    const ASST0 = ${asstBefore};
    const LIM0 = ${limBefore};
    const RE = new RegExp(${JSON.stringify(REFUSAL_RE)}, 'i');
    const LRE = new RegExp(${JSON.stringify(LIMIT_RE)}, 'gi');
    const start = Date.now();
    while (Date.now() - start < maxWait) {
      const srcs = [...new Set(${GEN_IMGS}.map(i=>i.src))];
      const fresh = srcs.filter(s => !KNOWN.has(s));
      if (fresh.length) return { ready: true, latest: fresh[fresh.length-1] };
      if (LIM0 >= 0) {
        const t = (document.querySelector('main') || document.body).innerText || '';
        const hits = t.match(LRE) || [];
        if (hits.length > LIM0) {
          const i = t.search(new RegExp(LRE.source, 'i'));
          return { ready: false, limited: true, text: t.slice(Math.max(0, i - 40), i + 80) };
        }
      }
      if (ASST0 >= 0) {
        const t = (document.querySelector('main') || document.body).innerText || '';
        const hits = t.match(new RegExp(RE.source, 'gi')) || [];
        if (hits.length > ASST0) {
          const i = t.search(RE);
          return { ready: false, refused: true, text: t.slice(Math.max(0, i - 40), i + 80) };
        }
      }
      await new Promise(r => setTimeout(r, 4000));
    }
    return { ready: false, timedout: true };
  })()`;
  return cdp.evaluate(js, true);
}

async function pastePrompt(cdp, prompt) {
  const head = prompt.slice(0, 20);

  for (let attempt = 0; attempt < 3; attempt++) {
    // ⓪ ストレージ不足のダイアログが入力欄をふさいでいたら閉じる（2026-12-11）
    if (await dismissStorageDialog(cdp)) { console.log('  ストレージ不足のお知らせを閉じました（添付はチャットに入っています）'); await sleep(800); }
    // ① 入力欄の座標を取る
    const box = await cdp.evaluate(`(() => {
      const ed = (${ED_FIND});
      if (!ed) return 'NO_EDITOR';
      ed.scrollIntoView({ block: 'center' });
      const r = ed.getBoundingClientRect();
      if (r.width < 4 || r.height < 4) return 'HIDDEN';
      return JSON.stringify({ x: r.left + r.width / 2, y: r.top + r.height / 2 });
    })()`);
    if (box === 'NO_EDITOR' || box === 'HIDDEN') { await sleep(1200); continue; }

    // ② ★本物のマウスクリックでフォーカスを取る。
    //    JS の focus() だけだと Input.insertText が入らないことがある
    //    （遷移直後にコンポーザが作り直されるため・2026-08-25 実測）
    const { x, y } = JSON.parse(box);
    for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
      await cdp.send('Input.dispatchMouseEvent', {
        type, x, y, button: 'left',
        clickCount: type === 'mouseMoved' ? 0 : 1,
        buttons: type === 'mousePressed' ? 1 : 0,
      });
      await sleep(60);
    }
    await sleep(400);

    // ③ 既存の中身を消してから、本物の入力として流し込む
    await cdp.evaluate(`(() => {
      const ed = (${ED_FIND});
      if (ed && ed.tagName === 'TEXTAREA') ed.select();
      else if (document.execCommand) document.execCommand('selectAll', false, null);
      return 1;
    })()`);
    await cdp.send('Input.insertText', { text: prompt });
    await sleep(600);

    // ④ 入ったか確認する（入っていないまま送信ボタンを押さない）
    const got = await cdp.evaluate(`(() => {
      const ed = (${ED_FIND});
      if (!ed) return '';
      return (ed.tagName === 'TEXTAREA' ? ed.value : (ed.innerText || ed.textContent)) || '';
    })()`);
    if (got && String(got).indexOf(head) !== -1) return 'PASTED';
    await sleep(1200);
  }
  return 'PASTE_FAILED';
}

async function clickSend(cdp) {
  // ★2026-09-11 opt-in: CHATGPT_SEND_VIA_ENTER=1 なら送信ボタンを押さず、最初からエディタで Enter 送信する。
  //   同日、UI が「Chat / Work」型に変わったプロファイルで、送信ボタンの実クリックが React を通らず
  //   素の GET 送信（`?prompt-textarea=...` へ遷移）になり、20枚連続で「生成タイムアウト」になった
  //   （どらいち6冊目・DebugData と DebugAIO の両方で再現）。クリックが GET 遷移を起こすと下の Enter
  //   フォールバックまで届かないため、クリック自体を飛ばす入口を用意した。既定の動作は変えていない。
  if (process.env.CHATGPT_SEND_VIA_ENTER === '1') {
    await evalSafe(cdp, `(() => { const ed = (${ED_FIND}); if (ed) ed.focus(); return 1; })()`);
    for (const type of ['keyDown', 'keyUp']) {
      await cdp.send('Input.dispatchKeyEvent', {
        type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13,
      });
      await sleep(60);
    }
    await sleep(1500);
    const emptyNow = await evalSafe(cdp, `(() => {
      const ed = (${ED_FIND});
      if (!ed) return true;
      const v = (ed.tagName === 'TEXTAREA' ? ed.value : ed.innerText) || '';
      return v.trim().length === 0;
    })()`);
    return emptyNow ? 'SENT' : 'NOT_SENT';
  }
  // 送信ボタンの画面座標を取る
  const box = await cdp.evaluate(`(() => {
    let b = document.querySelector('button[data-testid="send-button"]')
      || document.querySelector('#composer-submit-button')
      || [...document.querySelectorAll('button')].find(x => /送信|Send prompt|Send message/i.test((x.getAttribute('aria-label')||'')));
    if (!b) return 'NO_SEND_BUTTON';
    if (b.disabled) return 'SEND_DISABLED';
    b.scrollIntoView({ block: 'center' });
    const r = b.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return 'SEND_HIDDEN';
    return JSON.stringify({ x: r.left + r.width / 2, y: r.top + r.height / 2 });
  })()`);
  if (typeof box === 'string' && box.startsWith('NO_') === false && box.startsWith('SEND_')) return box;
  if (box === 'NO_SEND_BUTTON') return box;

  // ★JS の btn.click() では React のハンドラが走らず、フォームが素の GET 送信になり
  //   `?prompt-textarea=...` へ画面遷移してしまう（2026-08-25 実測）。
  //   CDP の本物のマウスイベントで押す。
  const { x, y } = JSON.parse(box);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) {
    await cdp.send('Input.dispatchMouseEvent', {
      type, x, y, button: 'left',
      clickCount: type === 'mouseMoved' ? 0 : 1,
      buttons: type === 'mousePressed' ? 1 : 0,
    });
    await sleep(60);
  }

  // 押せたか確認する（入力欄が空になっていれば送信された）
  await sleep(1500);
  const empty = await evalSafe(cdp, `(() => {
    const ed = (${ED_FIND});
    if (!ed) return true;
    const v = (ed.tagName === 'TEXTAREA' ? ed.value : ed.innerText) || '';
    return v.trim().length === 0;
  })()`);
  if (empty) return 'SENT';

  // ★2026-08-31 フォールバック: ボタンが有効・遮蔽なしでもクリックが素通りするUI状態がある
  //   （サキのキャラシートで5連敗。実測: 実クリックNG／エディタへフォーカスして Enter はOK。
  //     60秒リトライはクリックを繰り返すだけなので、この症状には効かなかった）。
  //   クリックで送れなかったら、エディタにフォーカスを戻して Enter で送る（ProseMirror は Enter＝送信）。
  await evalSafe(cdp, `(() => { const ed = (${ED_FIND}); if (ed) ed.focus(); return 1; })()`);
  for (const type of ['keyDown', 'keyUp']) {
    await cdp.send('Input.dispatchKeyEvent', {
      type, key: 'Enter', code: 'Enter', windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13,
    });
    await sleep(60);
  }
  await sleep(1500);
  const emptyAfterEnter = await evalSafe(cdp, `(() => {
    const ed = (${ED_FIND});
    if (!ed) return true;
    const v = (ed.tagName === 'TEXTAREA' ? ed.value : ed.innerText) || '';
    return v.trim().length === 0;
  })()`);
  return emptyAfterEnter ? 'SENT' : 'NOT_SENT';
}

// ページ内 fetch で画像を base64 化 → CDP 経由でチャンク受信（巨大メッセージ回避）
async function downloadImage(cdp, url) {
  const meta = await cdp.evaluate(`(async () => {
    try {
      const resp = await fetch(${JSON.stringify(url)}, { credentials: 'include' });
      if (!resp.ok) return { ok: false, status: resp.status };
      const buf = new Uint8Array(await (await resp.blob()).arrayBuffer());
      let bin = '';
      for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode.apply(null, buf.subarray(i, i+0x8000));
      window.__imgB64 = btoa(bin);
      return { ok: true, size: buf.length, b64len: window.__imgB64.length };
    } catch (e) { return { ok: false, error: String(e) }; }
  })()`, true);
  if (!meta.ok) throw new Error('画像 fetch 失敗: ' + JSON.stringify(meta));
  const CH = 400000;
  let b64 = '';
  for (let i = 0; i < meta.b64len; i += CH) {
    b64 += await cdp.evaluate(`window.__imgB64.slice(${i}, ${i + CH})`);
  }
  await cdp.evaluate(`delete window.__imgB64`);
  return Buffer.from(b64, 'base64');
}

// ── 保存（拡張子と実フォーマットを一致させる）─────────────────
// ChatGPT が返す実体は PNG のことが多く、`out` に .jpg を指定しても
// 「中身は PNG・名前は .jpg」のファイルができてしまう。Kindle 等は拡張子で判定するため
// 実害が出る（2026-07-30 清水さん指摘「表紙はJPEGにしたい」）。
// sharp が無い環境では従来どおり生バイトで保存し、警告だけ出す。
function sniffFormat(buf) {
  if (buf.length > 8 && buf[0] === 0x89 && buf[1] === 0x50) return 'png';
  if (buf.length > 3 && buf[0] === 0xff && buf[1] === 0xd8) return 'jpeg';
  if (buf.length > 12 && buf.subarray(0, 4).toString('latin1') === 'RIFF'
      && buf.subarray(8, 12).toString('latin1') === 'WEBP') return 'webp';
  return 'unknown';
}

async function saveImage(outPath, buf) {
  const ext = (outPath.match(/\.([a-z0-9]+)$/i)?.[1] || '').toLowerCase();
  const want = (ext === 'jpg' || ext === 'jpeg') ? 'jpeg' : (ext === 'png' ? 'png' : null);
  const got = sniffFormat(buf);
  if (!want || want === got) {
    writeFileSync(outPath, buf);
    return { bytes: buf.length, format: got };
  }
  try {
    const sharp = (await import('sharp')).default;
    const out = want === 'jpeg'
      // 表紙・誌面は文字と細線が入るため 4:4:4（サブサンプリングなし）で保存する
      ? await sharp(buf).flatten({ background: '#ffffff' })
          .jpeg({ quality: 92, progressive: true, chromaSubsampling: '4:4:4' }).toBuffer()
      : await sharp(buf).png({ compressionLevel: 9 }).toBuffer();
    writeFileSync(outPath, out);
    return { bytes: out.length, format: want, convertedFrom: got };
  } catch (e) {
    // 【2026-08-12 追記】作業フォルダによっては sharp を解決できない
    // （実例: OneDrive 配下の書籍フォルダから実行したとき）。
    // 旧版はここで生データのまま保存し、警告に気づかないと
    // 「中身は PNG・名前は .jpg」のファイルがそのまま納品されていた。
    // ローカルの Python + Pillow で変換する経路を挟む（追加インストール・課金なし）。
    const py = await convertWithPillow(buf, outPath, want);
    if (py.ok) {
      console.log(`  sharp が使えないため Pillow で ${got} → ${want} に変換しました`);
      return { bytes: py.bytes, format: want, convertedFrom: got };
    }
    writeFileSync(outPath, buf);
    console.log(`⚠️ ${got} → ${want} への変換に失敗（sharp: ${e.message} ／ Pillow: ${py.error}）。生データのまま保存しました: ${outPath}`);
    return { bytes: buf.length, format: got };
  }
}

// sharp が使えない環境向けのフォールバック。ローカルの Python + Pillow で変換する。
// JPEG は表紙・誌面の文字が滲まないよう subsampling=0（4:4:4）で保存する。
function convertWithPillow(buf, outPath, want) {
  return new Promise((resolve) => {
    const tmp = outPath + '.src.tmp';
    try {
      writeFileSync(tmp, buf);
    } catch (e) {
      return resolve({ ok: false, error: e.message });
    }
    const code = want === 'jpeg'
      ? [
          'from PIL import Image',
          'im = Image.open(r"' + tmp + '")',
          'if im.mode in ("RGBA", "LA", "P"):',
          '    a = im.convert("RGBA")',
          '    bg = Image.new("RGB", a.size, (255, 255, 255))',
          '    bg.paste(a, mask=a.split()[-1])',
          '    im = bg',
          'else:',
          '    im = im.convert("RGB")',
          'im.save(r"' + outPath + '", "JPEG", quality=92, progressive=True, subsampling=0)',
        ].join('\n')
      : [
          'from PIL import Image',
          'im = Image.open(r"' + tmp + '")',
          'im.save(r"' + outPath + '", "PNG", optimize=True)',
        ].join('\n');
    execFile(PY, ['-c', code], { timeout: 60000 }, (err) => {
      try { unlinkSync(tmp); } catch {}
      if (err) return resolve({ ok: false, error: err.message.split('\n')[0] });
      try { resolve({ ok: true, bytes: statSync(outPath).size }); }
      catch (e2) { resolve({ ok: false, error: e2.message }); }
    });
  });
}

// 新規チャットへ遷移し、editor が出現するまで待つ
async function navigateToNewChat(cdp) {
  await cdp.send('Page.navigate', { url: 'https://chatgpt.com/' });
  // editor が描画されるまで最大15秒待機
  for (let i = 0; i < 30; i++) {
    await sleep(500);
    try {
      const ok = await cdp.evaluate(
        `!!(${ED_FIND})`
      );
      if (ok) {
        // フォーカスエミュレーションを再適用（navigate でリセットされるため）
        await stayAwake(cdp);
        // ★玉突き取り違え防止: 前チャットの生成画像がDOMから消え「真っさら(0枚)」に
        //   なるまで待ってから返す。これをしないと直後の waitForNewImage が
        //   前ページの残像を掴み、別名で誤保存される（2026-06-12 実証）。
        for (let j = 0; j < 20; j++) {
          let n = 99;
          try { n = await cdp.evaluate(`${GEN_IMGS}.length`); } catch {}
          if (n === 0) break;
          await sleep(600);
          if (j === 12) { // それでも残るなら再navigateして強制クリア
            try { await cdp.send('Page.navigate', { url: 'https://chatgpt.com/' }); } catch {}
            await sleep(1800);
          }
        }
        return;
      }
    } catch {}
  }
  throw new Error('新規チャット遷移後にエディタが現れませんでした');
}

async function generateOne(cdp, prompt, outPath, attach = []) {
  const slot = await acquireSlot();           // ★同時生成2本の上限（上の SLOT_* を参照）
  try {
    return await generateOneInner(cdp, prompt, outPath, attach);
  } finally {
    releaseSlot(slot);
  }
}

async function generateOneInner(cdp, prompt, outPath, attach = []) {
  // 【2026-09-12 追記】SSR で描かれたエディタに React がまだ付いていない間に送信すると、
  // ネイティブの form 送信（GET）に落ちて chatgpt.com/?prompt-textarea=… に戻り、何も送られない。
  // 重いプロファイルで連発したので、貼る前の待ち時間を環境変数で足せるようにした（既定 0＝従来どおり）。
  // 【2026-10-19 追記】新規チャット直後に添付すると、画面がまだ受け付けず「添付が完了しませんでした」で2回止まった（K10 サムネ）。
  //   4秒待つと4秒で添付が終わった → 添付があるときだけ既定 4000ms（環境変数で上書き可）
  const preWait = parseInt(process.env.CHATGPT_PRE_PASTE_WAIT_MS || (attach && attach.length ? '4000' : '0'), 10);
  if (preWait > 0) await sleep(preWait);
  if (attach && attach.length) {
    await attachFiles(cdp, attach);
    // 【2026-08-12 追記】添付が確認できないまま送信しない（未添付で生成すると画風・キャラが崩れる）
    const uploaded = await waitForUploads(cdp, attach.length, 120000);
    if (!uploaded) throw new Error('参照画像の添付が完了しませんでした（未添付のまま送信しません）');
  }
  const before = await listImageSrcs(cdp);
  const asstBefore = await countAssistant(cdp).catch(() => -1);
  const limBefore = await cdp.evaluate(LIMIT_COUNT_JS).catch(() => -1);
  const pasted = await pastePrompt(cdp, prompt);
  if (pasted !== 'PASTED') throw new Error('プロンプト入力失敗: ' + pasted);
  await sleep(800);
  // ★2026-10-15: 長い本文（約1万字超）を貼ると ChatGPT が本文を「貼り付けたテキスト.txt」の添付に変える。
  //   その形で送ると画像の側でセリフが作り替えられ、吹き出しが消えた（漫画LP p3・p5）。送らずに止める
  if (await cdp.evaluate(`(() => { const f = document.querySelector('form'); return !!f && /貼り付けたテキスト|Pasted text/i.test(f.innerText || ''); })()`)) {
    throw new Error('プロンプトが長すぎて「貼り付けたテキスト」の添付に変わりました（送信していません）。プロンプトを短くしてください（目安 8,000字以下）');
  }
  await sleep(1500);

  let sent = await clickSend(cdp);
  // 【2026-08-31 追記】短いプロンプトだと添付の後処理より先に送信を試みてしまい、
  // ボタンが無効のまま9秒で諦めて NOT_SENT になっていた（サキのキャラシートで3連敗）。
  // 送信ボタンが有効になるのを最大60秒待つ（本当に送れない時は今までどおりエラー）。
  for (let i = 0; i < 40 && sent !== 'SENT'; i++) { await sleep(1500); sent = await clickSend(cdp); }
  if (sent !== 'SENT') throw new Error('送信失敗: ' + sent);

  // 2026-09-12: 待ち時間を環境変数で伸ばせるようにした（既定は従来どおり 360000ms）。ChatGPT 側が混んで1枚に10分以上かかる日があった
  const known = [...before];
  let buf = null;
  // ★2026-10-22: 「複製」と判定して捨てた画像は、時間切れのときに別名で残してエラー文に書く。
  //   10/21・22 は直させた本物を複製と誤判定して捨て、出たのは「画像生成タイムアウト」だけだった（原因が見えず grab で拾い直していた）
  let discarded = null;
  const keepDiscarded = async (why) => {
    if (!discarded) return why;
    const side = outPath.replace(/(\.[a-z0-9]+)?$/i, (ext) => `_添付と似ていて捨てた候補${ext || '.png'}`);
    try { await saveImage(side, discarded.buf); } catch {}
    return `${why}。添付の複製と判定して捨てた画像が1枚あります（${discarded.why}）→ ${side} に残しました。中身が正しければそれを使ってください`;
  };
  for (let attempt = 1; attempt <= 5 && !buf; attempt++) {
    const res = await waitForNewImage(cdp, known, parseInt(process.env.CHATGPT_GEN_WAIT_MS || '', 10) || 360000, asstBefore, limBefore);
    // 上限は「LIMITED:」で始める（regen_missing.py がこの印で次のアカウントへ移る）
    if (res && res.limited) {
      LAST_LIMIT_TEXT = String(res.text || '');   // 戻る時刻を読むため（markExhausted）。文は長めに残す（時刻が80字より後ろにあることがある）
      throw new Error('LIMITED: ChatGPT の上限に当たりました（' + LAST_LIMIT_TEXT.replace(/\s+/g, ' ').slice(0, 200) + '）');
    }
    // 断りは「REFUSED:」で始める（regen_missing.py がこの印で言い換えてやり直す）
    if (res && res.refused) throw new Error('REFUSED: ChatGPT が断りました（' + String(res.text || '').replace(/\s+/g, ' ').slice(0, 80) + '）');
    if (!res.ready) throw new Error(await keepDiscarded('画像生成タイムアウト: ' + JSON.stringify(res)));
    const cand = await downloadImage(cdp, res.latest);
    const echo = (attach && attach.length) ? await isAttachEcho(cand, outPath, attach) : '';
    if (echo) {
      console.log(`  ⚠ 添付画像の複製を掴みました（${echo}）。破棄して待ち直します`);
      if (cand.length >= 150000) discarded = { buf: cand, why: echo.split(' ').slice(0, 2).join(' ') };
      known.push(res.latest);
      continue;
    }
    buf = cand;
  }
  if (!buf) throw new Error(await keepDiscarded('生成画像を取得できませんでした（添付画像の複製／極小画像のみ検出）'));
  const saved = await saveImage(outPath, buf);
  if (saved.convertedFrom) console.log(`  ${saved.convertedFrom} → ${saved.format} に変換して保存`);
  return saved.bytes;
}

// ── ★2026-08-26 batch の並列モード（既定2タブ） ─────────────────────
//   清水さん「全体的に複数の画像生成へやるときは基本入れたい」「ChatGPTだけでいい。全部丸にしておきたい」
//   regen_missing.py と同じ分割を batch 自体にも入れ、batch を直接叩くスキル
//   （lp-image-2 / lp-html-studio / seminar-deck / yukkuri-video / zoroya-hp-builder / aplus 等）でも効くようにした。
//   ・親は CDP に繋がず、タブ作成 → manifest を交互に分割 → 子プロセス起動 → 待つ → タブを閉じる だけ
//   ・子は CHATGPT_BATCH_CHILD=1 で起動され、従来どおりの batch を1タブで回す（このブロックを通らない）
//   ・順番は混ざらない（発注は prompt と out のペア。どのタブで終わっても out に入る）
function parseTabs() {
  const i = process.argv.indexOf('--tabs');
  if (i >= 0 && process.argv[i + 1]) return Math.max(1, parseInt(process.argv[i + 1], 10) || 1);
  const env = parseInt(process.env.REGEN_TABS || '', 10);
  return Math.max(1, env || DEFAULT_TABS);
}

async function closeTab(id) {
  try { await fetch(`${DEBUG_HOST}/json/close/${id}`); }
  catch (e) { console.log(`⚠ タブ ${id.slice(0, 8)} を閉じられませんでした（手で閉じてよい）: ${e.message}`); }
}

async function runBatchParallel(manifestPath, manifest, tabs) {
  const ts = () => new Date().toTimeString().slice(0, 8);
  console.log(`[${ts()}] batch ★${tabs}タブ並列: ${basename(manifestPath)}（全${manifest.length}枚）`);
  const pinned = process.env.CHATGPT_TARGET_ID;
  const created = [];
  const tabIds = pinned ? [pinned] : [];        // 呼び出し側が固定したタブは1本目としてそのまま使う
  while (tabIds.length < tabs) {
    const t = await openOwnTab();
    created.push(t.id);
    tabIds.push(t.id);
  }
  console.log(`[${ts()}] タブ: ${tabIds.map((t) => t.slice(0, 8)).join(' / ')}`);

  // 交互に割る（前半/後半で割ると重い絵が片方に偏ったとき終わりが揃わない）
  const parts = tabIds.map((_, i) => manifest.filter((__, j) => j % tabs === i));
  const labels = tabIds.map((_, i) => String.fromCharCode(65 + i));
  const dir = dirname(manifestPath);
  const partFiles = [];
  const children = [];
  const passThrough = process.argv.slice(4).filter((a, i, arr) => a !== '--tabs' && arr[i - 1] !== '--tabs');
  try {
    for (let i = 0; i < parts.length; i++) {
      if (!parts[i].length) continue;
      const pf = join(dir, `_batchpart_${process.pid}_${labels[i]}.json`);
      writeFileSync(pf, JSON.stringify(parts[i]), 'utf-8');
      partFiles.push(pf);
      const env = { ...process.env, CHATGPT_TARGET_ID: tabIds[i], CHATGPT_BATCH_CHILD: '1' };
      const child = spawn(process.execPath, [SELF, 'batch', pf, ...passThrough], { env, stdio: ['ignore', 'pipe', 'pipe'] });
      const prefix = `[${labels[i]}] `;
      const pipe = (stream) => {
        let buf = '';
        stream.on('data', (d) => {
          buf += d.toString();
          const lines = buf.split(/\r?\n/); buf = lines.pop();
          for (const l of lines) if (l.trim()) console.log(prefix + l);
        });
        stream.on('end', () => { if (buf.trim()) console.log(prefix + buf); });
      };
      pipe(child.stdout); pipe(child.stderr);
      children.push(new Promise((resolve) => child.on('close', (code) => resolve(code))));
      console.log(`[${ts()}] ${prefix}${parts[i].length}枚をタブ ${tabIds[i].slice(0, 8)} で開始`);
      if (i < parts.length - 1) await sleep(5000);   // 同時に new-chat へ遷移させない（実測は4秒差で問題なし）
    }
    await Promise.all(children);
  } finally {
    for (const id of created) await closeTab(id);
    for (const pf of partFiles) { try { unlinkSync(pf); } catch { /* 無ければよい */ } }
  }
  const missing = manifest.filter((m) => !(existsSync(m.out) && statSync(m.out).size > 0));
  console.log(`[${ts()}] === ★${tabs}タブ並列 完了 成功 ${manifest.length - missing.length}/${manifest.length}`
    + (missing.length ? ` ／ 未生成: ${missing.map((m) => basename(m.out)).join(', ')}` : '') + ' ===');
}

// ── エントリポイント ─────────────────────────────────────
const cmd = process.argv[2] || 'check';

// 親（並列の振り分け役）は CDP に繋がない。process.exit() で抜けると Windows の Node 25 で
// 子プロセスのパイプ後始末と衝突して `Assertion failed: UV_HANDLE_CLOSING` を出すので、
// フラグで下の本体を丸ごと飛ばして自然終了させる（2026-08-26 実測）。
let handledByParallel = false;
if (cmd === 'batch' && !process.env.CHATGPT_BATCH_CHILD) {
  const tabs = parseTabs();
  const manifest0 = JSON.parse(readFileSync(process.argv[3], 'utf-8'));
  if (tabs >= 2 && Array.isArray(manifest0) && manifest0.length >= 2) {
    await runBatchParallel(process.argv[3], manifest0, tabs);
    handledByParallel = true;
  }
}

if (!handledByParallel) {
// 始める前に：今のアカウントに上限の印が付いていたら、先に使えるアカウントへ移る（空振りの1枚を減らす）
if (SWITCH_ON && (cmd === 'gen' || cmd === 'batch')) {
  const { accs, hours } = accountsCfg();
  const me = accs.find((a) => String(a.port) === String(PORT));
  if (me && Date.now() / 1000 - (exhausted()[me.name] || 0) < hours * 3600) {
    console.log(`  アカウント ${me.name}（${me.port}）は上限中の印があるので、先に移ります`);
    await switchAccount();
  }
}
const wsUrl = await getChatGPTTarget();
let cdp = new CDP(wsUrl);
await cdp.connect();

// 1枚を作る。上限（LIMITED）なら次のアカウントへ移り、新しいチャットで同じ画像をやり直す（何度でも・全部上限なら待つ）
async function genSwitching(prompt, outPath, attach) {
  for (let n = 0; ; n++) {
    try {
      return await generateOne(cdp, prompt, outPath, attach);
    } catch (e) {
      if (!SWITCH_ON || n >= 6 || !String(e.message).startsWith('LIMITED')) {
        if (String(e.message).startsWith('LIMITED')) e.message += `\n${limitNote()}`;
        throw e;
      }
      console.log(`  ${String(e.message).slice(0, 120)}`);
      if (!(await switchAccount())) { e.message += `\n${limitNote()}`; throw e; }
      try { cdp.close(); } catch { /* 閉じていてよい */ }
      cdp = new CDP(await getChatGPTTarget());
      await cdp.connect();
      try { await cdp.send('Page.enable'); } catch { /* 続行 */ }
      await stayAwake(cdp);
      await navigateToNewChat(cdp);
    }
  }
}

// ★スロットリング対策（最重要）: CDP で繋いだだけのタブは Chrome に「バックグラウンド
// タブ」判定され throttle される → ChatGPT の画像生成・描画が30分超に激遅化する。
// タブを前面化＋フォーカスをエミュレートして「常に可視・フォーカスあり」と認識させ回避。
// （実測: 30分超 → 59秒）。詳細: docs/cdp-direct-fallback.md
try { await cdp.send('Page.enable'); } catch { /* 一部ドメインが無い環境でも続行 */ }
await stayAwake(cdp);

try {
  if (cmd === 'check') {
    console.log(JSON.stringify(await checkState(cdp), null, 2));

  } else if (cmd === 'new-tab') {
    const t = await openOwnTab();
    console.log(JSON.stringify({ id: t.id, url: t.url,
      使い方: `CHATGPT_TARGET_ID=${t.id} を付けて以降のコマンドを実行する` }, null, 2));

  } else if (cmd === 'new-chat') {
    await navigateToNewChat(cdp);
    console.log(JSON.stringify(await checkState(cdp), null, 2));

  } else if (cmd === 'gen') {
    const promptFile = process.argv[3], outPath = process.argv[4];
    if (!promptFile || !outPath) throw new Error('使い方: gen <promptFile> <outPath> [--new-chat]');
    const newChat = process.argv.includes('--new-chat');
    const prompt = readFileSync(promptFile, 'utf-8');
    // --attach <path> を複数指定可（参照画像を添付して生成）
    const attach = [];
    // 2026-11-06: `--attach a b c` のように1つの --attach の後ろに並べた画像も全部受け取る
    // （それまでは1枚目だけ取り、残りを黙って捨てていた。使い方の表記 `--attach <img> ...` と食い違っていた）
    for (let i = 0; i < process.argv.length; i++) {
      if (process.argv[i] !== '--attach') continue;
      for (let j = i + 1; j < process.argv.length && !process.argv[j].startsWith('--'); j++) attach.push(process.argv[j]);
    }
    if (newChat) {
      console.log(`新規チャットに切替…`);
      await navigateToNewChat(cdp);
    }
    console.log(`生成中…${attach.length ? `（添付${attach.length}枚）` : ''}${EDIT_MODE ? '（直しモード）' : ''} → ${outPath}`);
    const n = await genSwitching(prompt, outPath, attach);
    console.log(`✅ 保存: ${outPath}（${(n / 1024).toFixed(0)} KB）`);

  } else if (cmd === 'grab') {
    const outPath = process.argv[3];
    if (!outPath) throw new Error('使い方: grab <outPath>');
    const res = await waitForNewImage(cdp, [], 15000);
    if (!res.ready) throw new Error('生成済み画像が見つかりません');
    const buf = await downloadImage(cdp, res.latest);
    const saved = await saveImage(outPath, buf);
    if (saved.convertedFrom) console.log(`  ${saved.convertedFrom} → ${saved.format} に変換して保存`);
    console.log(`✅ 保存: ${outPath}（${(saved.bytes / 1024).toFixed(0)} KB）`);

  } else if (cmd === 'batch') {
    const manifest = JSON.parse(readFileSync(process.argv[3], 'utf-8'));
    const sameChat = process.argv.includes('--same-chat');
    const mode = sameChat ? '同一チャット（旧動作・--same-chat）' : '1枚ごと新規チャット（デフォルト）';
    console.log(`batch モード: ${mode}`);
    const failed = [];
    for (let i = 0; i < manifest.length; i++) {
      const m = manifest[i];
      const prompt = m.prompt || readFileSync(m.promptFile, 'utf-8');
      try {
        if (!sameChat) {
          await navigateToNewChat(cdp);
        }
        // 旧版（開発1・2026-09版）の manifest は "attachImages" で書いていたので両方読む
        const attach = m.attach || m.attachImages || [];
        EDIT_MODE = m.edit === true || process.argv.includes('--edit') || process.env.CHATGPT_EDIT_MODE === '1';
        console.log(`[${i}] 生成中…${attach.length ? `（添付${attach.length}枚）` : ''}${EDIT_MODE ? '（直しモード）' : ''} → ${m.out}`);
        const n = await genSwitching(prompt, m.out, attach);
        console.log(`[${i}] ✅ ${(n / 1024).toFixed(0)} KB`);
      } catch (e) {
        console.log(`[${i}] ❌ ${e.message}`);
        failed.push(i);
      }
      await sleep(3000);
    }
    console.log(`=== 完了 成功 ${manifest.length - failed.length}/${manifest.length} ／ 失敗:[${failed.join(',')}] ===`);

  } else {
    console.log('使い方: node cdp_chatgpt.mjs [check | new-tab | new-chat | gen <promptFile> <out> [--new-chat] [--attach <img> ...] | grab <out> | batch <manifest.json> [--same-chat]]');
  }
} finally {
  cdp.close();
}
} // if (!handledByParallel)

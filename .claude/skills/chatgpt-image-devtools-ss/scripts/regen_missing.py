#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
manifest の中で「まだ出来ていない画像」だけを 1枚ずつ生成する（大量生成・再開・取りこぼし回収の標準手段）。

    node cdp_chatgpt.mjs batch <manifest>  … 1枚失敗すると後続もそのまま流れる
    このスクリプト                          … 未生成分だけを何巡も拾い直す＋失敗時だけ自動で減速

使い方（manifest のあるフォルダで実行）:
    python regen_missing.py                          # image_manifest.json・15秒間隔・最大4巡
    python regen_missing.py my_manifest.json         # manifest を指定
    python regen_missing.py 30                       # 間隔30秒
    python regen_missing.py my_manifest.json 30 6    # manifest・間隔30秒・最大6巡
    python regen_missing.py my_manifest.json --tabs 1   # 並列にしない（従来どおり1タブ）
    ※ 引数は順不同（.json = manifest ／ 数字は「間隔秒 → 最大パス数」の順に解釈）

★2026-08-26 追加: 既定で【2タブ並列】で回す（清水さん指示
  「全体的に複数の画像生成へやるときは基本入れたい。二で割って二でやるようにしてみようか」）
    ・未生成が2枚以上あれば、自分専用のタブを2枚 `new-tab` で作り、未生成分を交互に2つへ割って
      自分自身を2本の子プロセスで走らせる。終わったらタブを閉じる
    ・実測（同日・計測_20260826）: 6枚 逐次 6分20秒 → 2タブ 2分55秒（約2.2倍）。
      1枚あたりの生成時間は並列でも落ちなかった（47〜62秒）
    ・タブ数の変更: `--tabs N` か 環境変数 `REGEN_TABS=N`。3以上は未計測
    ・🔴 2026-08-27: ChatGPT の同時生成は【アカウント全体で合計2本まで】。実体は cdp_chatgpt.mjs の
      スロットロック（%LOCALAPPDATA%\\chatgpt-image-gen-slots）で、このスクリプトからの生成も1枚ごとに
      スロットを取る。別セッション・フォークが同時に回していても合計2本を超えない（3本目は空き待ち）。
      フォーク3本×1タブ＝3本同時で「リクエストが多すぎます」のレート制限に当たったのが発端
    ・呼び出し側が CHATGPT_TARGET_ID を固定していれば、それを1本目のタブとして使い、残りだけ新しく作る
    ・⚠ CDP_SCRIPT で差し替えるスクリプトは CHATGPT_TARGET_ID に対応していること
      （cdp_chatgpt.mjs / manga の cdp_chatgpt_attach.mjs は対応済み）。未対応だと2本が同じタブを掴んで壊れる

manifest 形式（cdp_chatgpt.mjs batch と同一）:
    [{"prompt": "...", "out": "絶対パス\\img.png"}, ...]
    [{"promptFile": "...txt", "out": "...png", "attach": ["...png"]}, ...]

何度実行しても既に出来ている画像は飛ばすので、途中で止めて再開してよい。

★間隔のデフォルトは 15秒（2026-07-29 変更・清水さん指示「次回の大量生成はもっとスピード感を持って」）
  以前のデフォルトは 120秒だった。2026-07-27 の切り分けで
  「連投スロットリングは失敗の原因ではない（150秒空けても1枚目から失敗した／真因はOpenAI側の
  画像生成エラー）」ことを実証済みのため、待ち時間は保険としてしか効いていなかった。
  41枚で約1時間を捨てる計算になるので、既定は詰めて回し、
  **失敗が出た時だけ自動で減速する**（15秒 → 60秒 → 120秒。1枚成功したら15秒へ戻す）方式にした。
"""
import json
import re
import os
import subprocess
import sys
import time
import pathlib
import datetime

HERE = pathlib.Path(__file__).resolve().parent
# 既定は同ディレクトリの cdp_chatgpt.mjs。
# 環境変数 CDP_SCRIPT で差し替え可（例: 漫画は manga-produce-kobetsu-ss の
# cdp_chatgpt_attach.mjs を使う ＝ キャラシート＋コマ割りテンプレの添付が必須のため）
NODE_SCRIPT = pathlib.Path(os.environ.get("CDP_SCRIPT") or (HERE / "cdp_chatgpt.mjs"))
BASE = pathlib.Path.cwd()
# ★2026-08-26 変更: 受け渡しファイルとログを【プロセスごと】に分ける。
#   以前は `_one.json` / `_regen_log.txt` の固定名だったため、同じフォルダで2本以上を
#   並列に走らせると、片方がもう片方の `_one.json` を上書きした。
#   （プロンプトと出力先はセットで書かれるので「別の絵が別の名前で保存される」ことは無いが、
#     同じ絵が2回生成されて片方の発注が空振りする＝生成枠を無駄に食う）
#   1本だけで走らせる従来の使い方では、ファイル名に PID が付く以外の違いは無い。
# ★2026-11-13 変更: 受け渡しファイルとログは【manifest のあるフォルダ】に置く。
#   以前は実行した場所（cwd）に置いていたので、開発1 の直下で回すと直下に溜まり、
#   同期で git に入った（_one_*.json・_regen_log_*.txt が706個）。
#   画像の出力先・添付のパスの読み方（cwd）は変えていない。
def _work_dir():
    for a in sys.argv[1:]:
        if a.lower().endswith(".json"):
            p = pathlib.Path(a)
            p = p if p.is_absolute() else BASE / p
            if p.exists():
                return p.resolve().parent
            break
    return BASE


WORK = _work_dir()
TMP = WORK / ("_one_%d.json" % os.getpid())
LOG = WORK / ("_regen_log_%d.txt" % os.getpid())

# 失敗が続いた時だけ段階的に間隔を伸ばす（成功したら先頭に戻す）
BACKOFF_STEPS = [60, 120]
GEN_TIMEOUT_SEC = 600


DRY_RUN = [False]  # --dry-run: 生成せず、残り枚数と対象ファイル名だけ出して終わる

DEFAULT_TABS = 1   # 並列タブ数の既定（★値の正本はここ1箇所。SKILL.md に数字を書かない）
                   # 2026-08-29 清水さん指示で 2 → 1（連投で止まるため）。戻すなら REGEN_TABS=2


def parse_args(argv):
    manifest = "image_manifest.json"
    nums = []
    tabs = int(os.environ.get("REGEN_TABS") or DEFAULT_TABS)
    it = iter(argv)
    for a in it:
        if a == "--tabs":
            tabs = int(next(it))
        elif a == "--dry-run":
            # 生成せずに「残り何枚か」だけ出す（2026-09-12 清水さん○・出典 kn-20260902-wave-dispatch-callsite）
            DRY_RUN[0] = True
        elif a.lower().endswith(".json"):
            manifest = a
        elif a.isdigit():
            nums.append(int(a))
    delay = nums[0] if len(nums) > 0 else 15
    max_pass = nums[1] if len(nums) > 1 else 4
    return manifest, delay, max_pass, max(1, tabs)


LABEL = os.environ.get("REGEN_LABEL", "")   # 並列の子プロセスは「[A]」「[B]」を行頭に付ける


def log(msg):
    line = "[%s]%s %s" % (datetime.datetime.now().strftime("%H:%M:%S"), LABEL, msg)
    try:
        print(line, flush=True)
    except UnicodeEncodeError:   # 2026-10-27 出力をファイルに向けると cp932 で「↻」が書けず、断られたときのやり直しの所で落ちていた
        print(line.encode("cp932", "replace").decode("cp932"), flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def missing(manifest):
    return [e for e in manifest if not os.path.exists(e["out"])]


def pixel_hash(path):
    """画像の中身（ピクセル）のハッシュ。拡張子・再エンコードの違いを無視して同一性を見る。"""
    try:
        import hashlib
        from PIL import Image
        with Image.open(path) as im:
            return hashlib.md5(im.convert("RGB").tobytes()).hexdigest()
    except Exception:
        return None


def looks_like_attachment(entry):
    """★事故検出: 生成物として保存されたのが「添付した参照画像そのもの」でないか調べる。

    ChatGPT側が画像を返さなかった時、DOM上に残っている添付画像（キャラシート／
    コマ割りテンプレ）を拾って保存してしまうことがある（2026-07-29 実際に2枚発生）。
    ファイルは出来ているので従来は成功扱いになり、白紙のテンプレ画像が
    漫画ページとして混入した。中身のハッシュで突き合わせて弾く。
    """
    attach = entry.get("attach") or entry.get("attachImages") or []
    if not attach:
        return False
    h = pixel_hash(entry["out"])
    if not h:
        return False
    return any(pixel_hash(a) == h for a in attach)


def generate_one(entry):
    """1枚だけ生成する。成功したら True。"""
    TMP.write_text(json.dumps([entry], ensure_ascii=False), encoding="utf-8")
    try:
        r = subprocess.run(
            ["node", str(NODE_SCRIPT), "batch", str(TMP)],
            capture_output=True, text=True, timeout=GEN_TIMEOUT_SEC,
            encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return False, "timeout(%ds)" % GEN_TIMEOUT_SEC
    ok = os.path.exists(entry["out"])
    # ★2026-11-01 縦横比の見張り（manifest の "aspect": 0.75 など）。3%を超えてずれたら退避して作り直す
    #   （manga-quality.md §4-b。2つ目のアカウントで 1055x1491＝0.708 が3枚返ってきた）
    if ok and entry.get("aspect"):
        try:
            from PIL import Image
            with Image.open(entry["out"]) as im:
                w, h = im.size
            want = float(entry["aspect"])
            if abs(w / h - want) / want > 0.03:
                bad = pathlib.Path(entry["out"]).parent / "_没"
                bad.mkdir(exist_ok=True)
                dst = bad / (pathlib.Path(entry["out"]).stem + "_縦横比%dx%d.png" % (w, h))
                os.replace(entry["out"], dst)
                return False, "ASPECT: %dx%d（%.3f）が %.3f から3%%超ずれた＝%s に退避して作り直す" % (w, h, w / h, want, dst.name)
        except Exception as e:  # noqa: BLE001
            log("  縦横比を測れない: %s" % str(e)[:100])
    if ok and looks_like_attachment(entry):
        os.remove(entry["out"])
        return False, "添付した参照画像がそのまま保存された（生成失敗とみなし削除）"
    tail = ""
    if not ok:
        # ★2026-09-01: 従来は最終行（"=== 完了 成功 0/1 ==="）だけを拾っていたので
        #   【失敗の理由が1行も残らなかった】。理由が書かれているのは "❌" の行なので、
        #   それを優先して拾う（無ければ最終行 → stderr の順）。
        lines = [l for l in (r.stdout or "").strip().splitlines() if l.strip()]
        err = [l for l in lines if "❌" in l]
        if err:
            tail = err[-1][:200]
        elif lines:
            tail = lines[-1][:120]
        if not tail and r.stderr:
            tail = r.stderr.strip().splitlines()[-1][:200]
        # ★2026-10-31 専用タブが他から閉じられた（それまでは「Node.js v22」だけが残り、残りが全部空振りした）
        if "のタブが見つかりません" in (r.stderr or "") + (r.stdout or ""):
            tail = "TAB_GONE: 専用タブが閉じられた"
    return ok, tail


# ★2026-10-23 断られたら（「第三者コンテンツとの類似性」など）、言い換えて最大2回すぐやり直し、
#   それでもだめなら記録して飛ばす。放置で回しても1枚の断りで全体が止まらないようにする
#   （清水さん「止まってたらちゃんと判断してくれない」「放置で作ることが多いからこれで止まるとマジで困る。その仕組みを作っておいてほしい」）。
#   断りは cdp_chatgpt.mjs が数秒で「REFUSED:」として返す。記録＝manifest と同じフォルダの `_断られたカット.txt`
REFUSAL_RETRY_PREFIXES = [
    "これは完全にオリジナルのキャラクターと場面です。既存の映画・アニメ・漫画・ゲーム・キャラクター・ブランドには似せず、独自のデザインで描いてください。\n\n",
    "これは完全にオリジナルのキャラクターと場面です。既存の作品・キャラクターに似せないでください。服の色と形、髪型、背景の小物は、添付と指示の範囲で独自に描き分けてください。\n\n",
]


def _with_prefix(entry, prefix):
    e = dict(entry)
    if "prompt" in e:
        e["prompt"] = prefix + e["prompt"]
    elif "promptFile" in e:
        try:
            e["prompt"] = prefix + pathlib.Path(e["promptFile"]).read_text(encoding="utf-8-sig")
            e.pop("promptFile", None)
        except Exception:
            pass
    return e


def generate_with_refusal_retry(entry, mf):
    """1枚生成。断られたら言い換えて最大2回やり直す。戻り値 (ok, tail, refused_finally)"""
    ok, tail = generate_one(entry)
    if ok or "REFUSED" not in (tail or ""):
        return ok, tail, False
    name = os.path.basename(entry["out"])
    for n, prefix in enumerate(REFUSAL_RETRY_PREFIXES, 1):
        log("  ↻ %s は断られた。言い換えてやり直す（%d/%d）" % (name, n, len(REFUSAL_RETRY_PREFIXES)))
        time.sleep(10)
        ok, tail = generate_one(_with_prefix(entry, prefix))
        if ok:
            log("  ✅ 言い換えで通った: %s" % name)
            return True, tail, False
        if "REFUSED" not in (tail or ""):
            return False, tail, False
    note = mf.parent / "_断られたカット.txt"
    with open(note, "a", encoding="utf-8") as f:
        f.write("%s\t%s\t%s\n" % (datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), name, (tail or "")[:160]))
    log("  ⏭ %s は言い換えても断られたので飛ばす（%s に記録）。場面や見た目の文を直してから流し直す" % (name, note.name))
    return False, tail, True


# ============================================================
# ★2026-10-31 上限に当たったら次のアカウントへ（Gemini TTS のキー切り替えと同じ考え方）
#   cdp_chatgpt.mjs が「LIMITED:」を返したら、今のアカウントに印を付け（reset_hours の間は使わない）、
#   config/chatgpt-accounts.json の次のアカウントのブラウザ（ポート）を立ち上げて専用タブを作り、同じ画像から続ける。
#   全部に印が付いていたら、いちばん早く戻るアカウントまで待つ（放置で回しても止まらない）。
#   清水さん「画像生成型のスキルで画像生成が止まった時にはそれを使うっていうのは共通のルールにしておきたい」
#   止める＝環境変数 CHATGPT_ACCOUNT_SWITCH=0
# ============================================================
ROOT = HERE.parents[3]  # 開発1
ACCOUNTS_FILE = ROOT / "config" / "chatgpt-accounts.json"
# ★2026-11-13 Mac でも動くように（cdp_chatgpt.mjs と同じ場所を見る。Windows は今までどおり）
import tempfile
IS_WIN = os.name == "nt"
EXHAUSTED_FILE = pathlib.Path(os.environ.get("TEMP") or tempfile.gettempdir()) / "chatgpt-image-exhausted.json"
CHROME = os.environ.get("CHROME_EXE") or (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe" if IS_WIN
    else "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
PROFILE_ROOT = os.environ.get("CHROME_PROFILE_ROOT") or (
    os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome") if IS_WIN
    else os.path.join(os.path.expanduser("~"), ".chrome-debug"))


def _accounts():
    try:
        d = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
        return d.get("accounts", []), float(d.get("reset_hours", 3))
    except Exception:
        return [], 3.0


def _exhausted():
    try:
        return json.loads(EXHAUSTED_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


_LAST_LIMIT_TEXT = ""   # 直前の上限の文（cdp_chatgpt.mjs の「LIMITED: …（ChatGPT の文）」）


def _limit_until(text):
    """★2026-11-01 清水さん「僕の画面には15時13分にもう一度お試しくださいって書いてあるんだけど、その深夜っていうのはどういう判断なんだ」。
    印を付けた時刻＋reset_hours で戻る時刻を決め打ちしていた（15時間＝深夜と案内した）。ChatGPT の上限の文に出る時刻を読む。読めなければ None"""
    # 「上限は4時間後にリセット」「in 4 hours」の形（2026-11-01 y151 の画面＝別のセッションが見つけた）
    r = re.search(r"(\d+)\s*時間(?:\s*(\d+)\s*分)?\s*後|in\s+(\d+)\s*hours?(?:\s*(?:and\s*)?(\d+)\s*min)?", text or "", re.I)
    if r:
        return time.time() + int(r.group(1) or r.group(3)) * 3600 + int(r.group(2) or r.group(4) or 0) * 60
    m = re.search(r"(午前|午後|AM|PM|am|pm)?\s*(\d{1,2})\s*[:：時]\s*(\d{2})\s*分?\s*(AM|PM|am|pm)?", text or "")
    if not m:
        return None
    h, mi = int(m.group(2)), int(m.group(3))
    ap = (m.group(1) or m.group(4) or "").lower()
    if ap in ("午後", "pm") and h < 12:
        h += 12
    if ap in ("午前", "am") and h == 12:
        h = 0
    if h > 23 or mi > 59:
        return None
    now = time.localtime()
    t = time.mktime((now.tm_year, now.tm_mon, now.tm_mday, h, mi, 0, 0, 0, -1))
    return t + 86400 if t < time.time() - 60 else t


def _mark_exhausted(name):
    d = _exhausted()
    _, hours = _accounts()
    until = _limit_until(_LAST_LIMIT_TEXT)
    # 印の形はそのまま（印の時刻＋reset_hours＝戻る時刻）。画面の時刻が読めたら、その時刻に戻るように印をずらす
    d[name] = (until - hours * 3600) if until else time.time()
    if until:
        log("  %s は ChatGPT の画面の時刻で %s に戻る" % (name, time.strftime("%m/%d %H:%M", time.localtime(until))))
    EXHAUSTED_FILE.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


def _port_up(port):
    import urllib.request
    try:
        urllib.request.urlopen("http://127.0.0.1:%s/json/version" % port, timeout=3).read()
        return True
    except Exception:
        return False


def _start_browser(acc):
    if _port_up(acc["port"]):
        return True
    prof = os.path.join(PROFILE_ROOT, acc["profile"])
    subprocess.Popen([CHROME, "--remote-debugging-port=%s" % acc["port"], "--remote-allow-origins=*",
                      "--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding",
                      "--disable-background-timer-throttling", "--user-data-dir=%s" % prof,
                      "--no-first-run", "--no-default-browser-check", "--start-minimized", "https://chatgpt.com/"])
    for _ in range(30):
        time.sleep(1)
        if _port_up(acc["port"]):
            return True
    return False


def limit_note():
    """止まるときに、アカウントごとの上限の様子と一覧の場所を必ず出す（2026-11-01 清水さん「画像が止まった時に絶対それを見つけられるように」）"""
    accs, hours = _accounts()
    if not accs:
        log("  ※ 上限で止まったときに移るアカウントの一覧＝config/chatgpt-accounts.json（いまは無い）")
        return
    ex = _exhausted()
    rows = []
    for a in accs:
        t = ex.get(a["name"], 0)
        if time.time() - t < hours * 3600:
            rows.append("%s（%s）は %s まで上限" % (a["name"], a["port"], time.strftime("%m/%d %H:%M", time.localtime(t + hours * 3600))))
        else:
            rows.append("%s（%s）は使える" % (a["name"], a["port"]))
    log("  ※ アカウント：" + "／".join(rows) + "。増やすなら config/chatgpt-accounts.json に1行（決まり＝browser-image-gen-own-tab.md 7-b）")


def switch_account():
    """今のアカウントに上限の印を付け、使える次のアカウントへ移る。移れたら True。"""
    if os.environ.get("CHATGPT_ACCOUNT_SWITCH") == "0":
        return False
    accs, hours = _accounts()
    if not accs:
        log("  上限に当たったが、config/chatgpt-accounts.json が無いので切り替えない")
        return False
    cur = str(_cdp_port())
    now_acc = next((a for a in accs if str(a["port"]) == cur), None)
    if now_acc:
        _mark_exhausted(now_acc["name"])
    while True:
        ex = _exhausted()
        free = [a for a in accs if time.time() - ex.get(a["name"], 0) > hours * 3600 and str(a["port"]) != cur]
        for acc in free:
            if not _start_browser(acc):
                log("  アカウント %s（ポート %s）のブラウザが立ち上がらない＝飛ばす" % (acc["name"], acc["port"]))
                continue
            os.environ["CDP_PORT"] = str(acc["port"])
            try:
                tab = _new_tab()
            except Exception as e:  # noqa: BLE001
                log("  アカウント %s で専用タブを作れない（%s）＝飛ばす" % (acc["name"], str(e)[-160:]))
                os.environ["CDP_PORT"] = cur or os.environ["CDP_PORT"]
                continue
            os.environ["CHATGPT_TARGET_ID"] = tab
            log("  ⇄ 上限のため、アカウント %s（ポート %s・タブ %s）に切り替えて続けます" % (acc["name"], acc["port"], tab[:8]))
            return True
        if free:
            # 上限ではないアカウントがあるのに移れなかった（ブラウザ・ログインの問題）＝10分待って試し直す
            log("  使えるはずのアカウント（%s）に移れなかった。10分待って試し直します（ブラウザとログインを確かめる）"
                % "・".join(a["name"] for a in free))
            time.sleep(600)
            continue
        # 全部に印が付いている＝いちばん早く戻るものまで待つ
        soon = min(accs, key=lambda a: ex.get(a["name"], 0))
        wait = max(60, int(ex.get(soon["name"], 0) + hours * 3600 - time.time()))
        log("  どのアカウントも上限中。%s が戻るまで %d 分待ちます" % (soon["name"], wait // 60))
        time.sleep(min(wait, 1800))
        cur = ""  # 待ったあとは今のアカウントにも戻ってよい


# ============================================================
# ★2026-08-26 並列モード（既定2タブ）
# ============================================================
def _cdp_port():
    return os.environ.get("CDP_PORT") or "9222"


def _new_tab():
    """自分専用の ChatGPT タブを1枚作って ID を返す。new-tab は共有の cdp_chatgpt.mjs にしかない。"""
    # ★2026-11-01 前のタブの番号（CHATGPT_TARGET_ID）を付けたまま呼ぶと、別のポートでは「そのタブが無い」で断られる
    env = {k: v for k, v in os.environ.items() if k != "CHATGPT_TARGET_ID"}
    # ★2026-11-01 cdp_chatgpt.mjs は動き始めに既存の chatgpt.com のタブへつなぐ＝1枚も無いポート（立ち上げたばかり）では先に開く
    import urllib.request
    try:
        tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:%s/json/list" % _cdp_port(), timeout=5).read())
        if not any(t.get("type") == "page" and "chatgpt.com" in t.get("url", "") for t in tabs):
            req = urllib.request.Request("http://127.0.0.1:%s/json/new?https://chatgpt.com/" % _cdp_port(), method="PUT")
            urllib.request.urlopen(req, timeout=10).read()
            time.sleep(8)
    except Exception as e:  # noqa: BLE001
        log("  chatgpt.com のタブを開けない: %s" % str(e)[:120])
    r = subprocess.run(
        ["node", str(HERE / "cdp_chatgpt.mjs"), "new-tab"],
        capture_output=True, text=True, timeout=60, encoding="utf-8", errors="replace", env=env)
    if r.returncode != 0:
        raise RuntimeError("new-tab 失敗: %s" % (r.stderr or r.stdout)[-300:])
    return json.loads(r.stdout)["id"]


def _close_tab(tab_id):
    import urllib.request
    try:
        urllib.request.urlopen("http://127.0.0.1:%s/json/close/%s" % (_cdp_port(), tab_id), timeout=5).read()
    except Exception as e:  # noqa: BLE001
        log("タブ %s を閉じられませんでした（手で閉じてよい）: %s" % (tab_id[:8], e))


def run_parallel(mf, manifest, todo, delay, max_pass, tabs):
    """未生成分を tabs 本に交互に割り、自分自身を子プロセスで tabs 本走らせて待つ。"""
    total = len(manifest)
    log("manifest: %s（全%d枚・未生成%d枚）／ ★%dタブ並列・各タブ間隔%d秒・最大%d巡"
        % (mf.name, total, len(todo), tabs, delay, max_pass))

    pinned = os.environ.get("CHATGPT_TARGET_ID")
    created = []
    tab_ids = []
    if pinned:
        tab_ids.append(pinned)          # 呼び出し側が固定したタブは1本目としてそのまま使う
    while len(tab_ids) < tabs:
        t = _new_tab()
        created.append(t)
        tab_ids.append(t)
    log("タブ: %s" % " / ".join(t[:8] for t in tab_ids))

    # 交互に割る（前半/後半で割ると、重い絵が片方に偏ったときに終わりが揃わない）
    parts = [todo[i::tabs] for i in range(tabs)]
    part_files = []
    procs = []
    labels = [chr(ord("A") + i) for i in range(tabs)]
    try:
        for i, (chunk, tab_id) in enumerate(zip(parts, tab_ids)):
            if not chunk:
                continue
            pf = WORK / ("_part_%d_%s.json" % (os.getpid(), labels[i]))
            pf.write_text(json.dumps(chunk, ensure_ascii=False), encoding="utf-8")
            part_files.append(pf)
            env = dict(os.environ)
            env["CHATGPT_TARGET_ID"] = tab_id
            env["REGEN_CHILD"] = "1"
            env["REGEN_LABEL"] = "[%s]" % labels[i]
            env["PYTHONIOENCODING"] = "utf-8"
            p = subprocess.Popen(
                [sys.executable, str(pathlib.Path(__file__).resolve()), str(pf),
                 str(delay), str(max_pass), "--tabs", "1"],
                cwd=str(BASE), env=env)
            procs.append(p)
            log("[%s] %d枚をタブ %s で開始" % (labels[i], len(chunk), tab_id[:8]))
            if i < len(parts) - 1:
                time.sleep(5)           # 同時に new-chat へ遷移させない（実測は4秒差で問題なし）
        for p in procs:
            p.wait()
    finally:
        for t in created:
            _close_tab(t)
        for pf in part_files:
            try:
                pf.unlink()
            except OSError:
                pass

    rest = missing(manifest)
    if rest:
        log("★%dタブ並列 終了: 残り%d枚（%s）" % (tabs, len(rest),
            ", ".join(os.path.basename(e["out"]) for e in rest[:8])))
    else:
        log("★%dタブ並列 終了: 全%d枚 完了" % (tabs, total))


def main():
    # アカウントの切り替えはこの道具が受け持つ（cdp_chatgpt.mjs 側でも切り替えるようになったので、二重に移らないよう印を付けて呼ぶ・2026-11-01）
    os.environ["CHATGPT_SWITCH_BY_PARENT"] = "1"
    manifest_path, delay, max_pass, tabs = parse_args(sys.argv[1:])
    mf = pathlib.Path(manifest_path)
    if not mf.is_absolute():
        mf = BASE / mf
    if not mf.exists():
        log("manifest が見つかりません: %s" % mf)
        sys.exit(1)

    # utf-8-sig: PowerShell の Set-Content -Encoding utf8 は BOM 付きで書くため
    if not NODE_SCRIPT.exists():
        log("生成スクリプトが見つかりません: %s" % NODE_SCRIPT)
        sys.exit(1)

    manifest = json.loads(mf.read_text(encoding="utf-8-sig"))
    if not isinstance(manifest, list) or not all(isinstance(e, dict) and "out" in e for e in manifest):
        log("manifest の形式が不正です: %s\n"
            "  期待する形: [{\"prompt\": \"...\", \"out\": \"絶対パス\\\\img.png\"}, ...]\n"
            "  ※ PowerShell の ConvertTo-Json は要素1つだと配列にならないので注意"
            "（`@(...) | ConvertTo-Json -AsArray` を使う）" % mf)
        sys.exit(1)
    total = len(manifest)

    if DRY_RUN[0]:
        todo = missing(manifest)
        log("[dry-run] manifest: %s（全%d枚）／ 残り%d枚（生成しない）" % (mf.name, total, len(todo)))
        for e in todo:
            log("  未生成: %s" % os.path.basename(e["out"]))
        return

    # ★並列モード: 未生成が2枚以上あり、自分が子プロセスでなければ、タブを分けて走らせる
    if tabs >= 2 and not os.environ.get("REGEN_CHILD"):
        todo0 = missing(manifest)
        if len(todo0) >= 2:
            run_parallel(mf, manifest, todo0, delay, max_pass, tabs)
            return
        log("未生成が%d枚なので並列にしない（1タブで回す）" % len(todo0))

    log("manifest: %s（全%d枚）／ 既定間隔%d秒・最大%d巡" % (mf.name, total, delay, max_pass))

    refused_skip = set()  # 言い換えても断られた画像＝この実行では2巡目以降も送らない
    for p in range(1, max_pass + 1):
        todo = [e for e in missing(manifest) if e["out"] not in refused_skip]
        if not todo:
            if refused_skip:
                log("断られた%d枚を除いて完了（%s）。`_断られたカット.txt` を見て、場面か見た目の文を直してから流し直す"
                    % (len(refused_skip), "・".join(os.path.basename(x) for x in sorted(refused_skip))))
            else:
                log("全%d枚 完了" % total)
            return
        log("=== パス%d: 残り%d枚 / 全%d枚 ===" % (p, len(todo), total))

        made_this_pass = 0
        drawn_this_pass = 0  # ★2026-11-01 絵は返ってきたが縦横比のずれで退避した枚数（ChatGPT は受け付けている）
        backoff = -1  # -1 = 通常速度。0以上は BACKOFF_STEPS のインデックス
        for i, entry in enumerate(todo, 1):
            name = os.path.basename(entry["out"])
            ok, tail, refused = generate_with_refusal_retry(entry, mf)
            # 上限に当たったら、何度でも次のアカウントへ移る（全部上限なら switch_account の中で戻るまで待つ）。
            # 2026-11-01：1回しか移らず、移った先でも上限だと待たずに止まっていた（決まり 7-b は「全部上限なら戻るまで待つ」）
            switched = 0
            while not ok and "LIMITED" in (tail or "") and switched < 6 and \
                    (globals().__setitem__("_LAST_LIMIT_TEXT", tail or "") or switch_account()):
                switched += 1
                ok, tail, refused = generate_with_refusal_retry(entry, mf)
            if not ok and "TAB_GONE" in (tail or ""):
                try:
                    os.environ["CHATGPT_TARGET_ID"] = _new_tab()
                    log("  ↻ 専用タブが閉じられていたので、新しいタブ %s を作って続けます" % os.environ["CHATGPT_TARGET_ID"][:8])
                    ok, tail, refused = generate_with_refusal_retry(entry, mf)
                except Exception as e:  # noqa: BLE001
                    log("  専用タブを作り直せない: %s" % str(e)[:160])
            # ★2026-11-24 LW31 のインスタのカバー：参照画像の添付が1回通らなかっただけで「1枚も生成できない＝中断」になり、
            #   ChatGPT を使わずに note の見出しの絵を切り出して代わりにした（清水さん「これ直してほしい」・決まり 7-c は代わりを禁止）。
            #   同じ manifest を新しいタブで流し直したら1回で通った → 添付の失敗は新しいタブを作って同じ1枚を2回までやり直す
            attach_retry = 0
            while not ok and "添付が完了しませんでした" in (tail or "") and attach_retry < 2:
                attach_retry += 1
                try:
                    os.environ["CHATGPT_TARGET_ID"] = _new_tab()
                    log("  ↻ 参照画像の添付が通らなかったので、新しいタブ %s で添付からやり直します（%d/2）"
                        % (os.environ["CHATGPT_TARGET_ID"][:8], attach_retry))
                    time.sleep(10)
                    ok, tail, refused = generate_with_refusal_retry(entry, mf)
                except Exception as e:  # noqa: BLE001
                    log("  専用タブを作り直せない: %s" % str(e)[:160])
                    break
            if not ok and "添付が完了しませんでした" in (tail or ""):
                drawn_this_pass += 1  # 添付だけの失敗は「ChatGPT が受け付けていない」ではない＝中断せず次のパスでもう一度
            if refused:
                refused_skip.add(entry["out"])
            if ok:
                made_this_pass += 1
                if backoff >= 0:
                    log("  成功したので間隔を%d秒に戻します" % delay)
                    backoff = -1
                log("  [%d/%d] OK  %s" % (i, len(todo), name))
            else:
                log("  [%d/%d] NG  %s  %s" % (i, len(todo), name, tail))
                if (tail or "").startswith("ASPECT"):
                    drawn_this_pass += 1
                if backoff < len(BACKOFF_STEPS) - 1:
                    backoff += 1
                log("  失敗したので次は%d秒あけます（減速）" % BACKOFF_STEPS[backoff])

            if i < len(todo):
                time.sleep(delay if backoff < 0 else BACKOFF_STEPS[backoff])

        log("パス%d 終了: %d枚 生成 / 残り%d枚" % (p, made_this_pass, len(missing(manifest))))

        # ★2026-11-01 c09_01：縦横比のずれで退避した1枚だけのパスを「ChatGPT が受け付けていない」と見て中断していた。
        #   絵が返ってきている（drawn_this_pass）なら次のパスで描き直す
        if made_this_pass == 0 and drawn_this_pass == 0:
            limit_note()
            log("このパスで1枚も生成できませんでした。"
                "ChatGPT側が受け付けていない可能性が高いので中断します。"
                "（デバッグChromeの起動・ログイン状態・OpenAI側の障害を確認）")
            return
        if missing(manifest):
            wait = max(delay * 3, 60)
            log("次のパスまで%d秒 待機" % wait)
            time.sleep(wait)

    if missing(manifest):
        limit_note()
    log("最大パス数に到達。残り%d枚" % len(missing(manifest)))


if __name__ == "__main__":
    main()

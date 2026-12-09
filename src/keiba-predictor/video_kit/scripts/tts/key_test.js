#!/usr/bin/env node
/** いま使う鍵（キーのファイルの最後の行）で、声が1つ作れるかを確かめる。鍵の文字は出さない。
 *  node key_test.js [保存先.wav]   → 「OK 音声 ◯バイト」か「NG 理由」 */
const g = require("./gemini38");
const fs = require("fs");
(async () => {
  try {
    const buf = await g.tts("テストです。聞こえますか。", g.speakers().asumeshi);
    if (process.argv[2]) fs.writeFileSync(process.argv[2], buf);
    console.log("OK 音声", buf.length, "バイト");
  } catch (e) {
    console.log("NG", String(e.message).replace(/AIza[0-9A-Za-z_-]+/g, "（鍵）").slice(0, 200));
  }
})();

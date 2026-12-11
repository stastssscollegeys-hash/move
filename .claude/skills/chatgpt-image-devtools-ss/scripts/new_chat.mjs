// new_chat.mjs — ChatGPT を新規チャット画面に遷移
import { writeFileSync } from 'fs';

const PORT = process.env.CDP_PORT || '9222';

const res = await fetch(`http://localhost:${PORT}/json`);
const tabs = await res.json();
const t = tabs.find((x) => x.type === 'page' && x.url.includes('chatgpt.com'));
if (!t) { console.error('ChatGPT タブが見つかりません'); process.exit(1); }

const ws = new WebSocket(t.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r));

let seqId = 0;
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++seqId;
  const handler = (ev) => {
    let msg; try { msg = JSON.parse(ev.data); } catch { return; }
    if (msg.id === id) {
      ws.removeEventListener('message', handler);
      if (msg.error) reject(new Error(JSON.stringify(msg.error)));
      else resolve(msg.result);
    }
  };
  ws.addEventListener('message', handler);
  ws.send(JSON.stringify({ id, method, params }));
});

// 新規チャットに遷移
await send('Page.navigate', { url: 'https://chatgpt.com/' });
await new Promise((r) => setTimeout(r, 4000));

// フォーカスをエミュレート（throttle対策）。★2026-08-27 前面化は既定オフ
// （Page.bringToFront は最小化した専用Chromeを復元してキーボードフォーカスを奪うため）
if (process.env.CHATGPT_BRING_TO_FRONT === '1') { try { await send('Page.bringToFront'); } catch {} }
try { await send('Emulation.setFocusEmulationEnabled', { enabled: true }); } catch {}
try { await send('Page.setWebLifecycleState', { state: 'active' }); } catch {}

await new Promise((r) => setTimeout(r, 1000));

const state = await send('Runtime.evaluate', {
  expression: `JSON.stringify({ url: location.href, title: document.title, hasEditor: !!document.querySelector('div.ProseMirror, textarea#prompt-textarea, [contenteditable="true"]') })`,
  returnByValue: true,
});
console.log(state.result.value);

ws.close();

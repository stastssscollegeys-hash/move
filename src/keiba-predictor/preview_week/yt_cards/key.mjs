// key.mjs <tab url prefix> <css or -> <text or -> [Enter]  : 欄にフォーカス→全選択→実キーで入力→Enter（CDP の実キー入力）
setTimeout(()=>{console.log("TIMEOUT");process.exit(3)},25000);
const [tab, css, text, enter] = process.argv.slice(2);
const list = await (await fetch("http://localhost:9222/json")).json();
const t = list.find(x => x.type === "page" && x.url.startsWith(tab)); if (!t) { console.log("no tab"); process.exit(1); }
const ws = new WebSocket(t.webSocketDebuggerUrl); await new Promise(r => ws.onopen = r);
let id = 0; const pend = {}; ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id && pend[d.id]) { pend[d.id](d); delete pend[d.id]; } };
const send = (method, params = {}) => new Promise(r => { const i = ++id; pend[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
await send("Page.bringToFront");
if (css !== "-") await send("Runtime.evaluate", { expression: `(()=>{const e=document.querySelector(${JSON.stringify(css)}); e.focus(); e.select&&e.select(); return 1})()` });
if (text !== "-") await send("Input.insertText", { text });
if (enter) for (const type of ["keyDown", "keyUp"]) await send("Input.dispatchKeyEvent", { type, key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, nativeVirtualKeyCode: 13, text: type === "keyDown" ? "\r" : undefined });
const r = await send("Runtime.evaluate", { expression: css !== "-" ? `document.querySelector(${JSON.stringify(css)})?.value` : "1", returnByValue: true });
console.log(JSON.stringify(r.result.result.value)); process.exit(0);

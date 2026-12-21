"use strict";
// Shared by the two pages of the demo: what the agents report, and which step is on screen.
const $ = (id) => document.getElementById(id);
const RTT = 600;
let messages = [];          // in the order of the conversation; see fresh()
let loss = { loss: "selected", drop: [] };
let at = { m: 0, s: 0 };    // which message and which step is on screen
let landed = false;         // a page opened late goes to the newest message once
let waiting = false;        // sent, not yet explained

// ---- small helpers
function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  for (const k of kids) if (k !== null && k !== undefined) e.append(k);
  return e;
}
const p = (text, cls) => el("p", cls, text);
const NAMES = {
  A: { who: "İstasyon A", to: "İstasyon A'ya", of: "İstasyon A'nın" },
  B: { who: "Merkez B", to: "Merkez B'ye", of: "Merkez B'nin" },
};
const list = (xs) => xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} ve ${xs[xs.length - 1]}`;
const numbered = (is) => `${list(is.map((i) => String(i + 1)))} numaralı ${is.length === 1 ? "paket" : "paketler"}`;
const number = (x, digits = 0) => x.toLocaleString("tr-TR", { maximumFractionDigits: digits });
const percent = (x) => x >= 0.995 ? "%99'dan çok" : x >= 0.01 ? `%${number(100 * x)}` : x >= 0.001 ? `%${number(100 * x, 1)}` : "%0,1'den az";
const show = (t) => t === null ? "(geçersiz)" : t.includes("\ufffd") ? "(yarım harf)" : t.trim() || "(boşluk)";

// ---- what the events say
function fresh(e) {
  return { ...e, from: e.src, to: e.src === "A" ? "B" : "A", sent: false, lost: new Set(), passed: new Set(), again: new Set(), recover: null, deliver: null, failed: false };
}
function find(from, msg) { return messages.find((m) => m.from === from && m.msg === msg); }
function handle(e) {
  if (e.type === "mode") loss = e;
  else if (e.type === "ready") { if (!find(e.src, e.msg)) messages.push(fresh(e)); }
  else if (e.type === "packet" && e.kind === "data") {
    const m = find(e.dir[0], e.msg);
    if (!m) return;
    if (e.retry) m.again.add(e.pkt); else (e.dropped ? m.lost : m.passed).add(e.pkt);
  } else {
    const other = e.src === "A" ? "B" : "A";
    if (e.type === "sent") { const m = find(e.src, e.msg); if (m) m.sent = true; }
    else if (e.type === "recover") { const m = find(other, e.msg); if (m) m.recover = e; }
    else if (e.type === "deliver") { const m = find(other, e.msg); if (m) { m.deliver = e; m.deliveredAt = performance.now(); } }
    else if (e.type === "failed") { const m = find(e.sending ? e.src : other, e.msg); if (m) m.failed = true; }
  }
}
// The explanation of the model's work comes a moment after the message; do not wait for it forever.
const known = (m) => m.failed || (m.deliver && (!m.deliver.recover_calls || m.recover || performance.now() - m.deliveredAt > 3000));

// Another window can send a message too, so look at the message and not only at our own button.
const busy = (m) => waiting || (m.sent && !known(m));

const dataCount = (m) => m.packets.length;
const lostData = (m) => [...m.lost].filter((i) => i < dataCount(m)).sort((a, b) => a - b);
const lostParity = (m) => [...m.lost].filter((i) => i >= dataCount(m));
const packetName = (m, i) => i < dataCount(m) ? `${i + 1} numaralı paket` : m.parity > 1 ? `${i - dataCount(m) + 1}. yedek paket` : "yedek paket";
function holes(m) {
  const out = new Set();
  for (const i of lostData(m)) for (const x of m.packets[i]) if (x !== null && x < m.pieces.length) out.add(x);
  return out;
}

let drawn = null;
function changed(m) {           // false while the screen already shows this step in this state
  const key = m ? [at.m, at.s, m.sent, busy(m), Boolean(known(m)), messages.length].join() : "none";
  if (key === drawn) return false;
  drawn = key;
  return true;
}
function go(m, s) { at = { m, s }; render(); $("stage").scrollTop = 0; scrollTo(0, 0); }
function next() {
  const m = messages[at.m];
  if (!m || $("next").disabled) return;
  const steps = stepsOf(m);
  if (isSend(steps[at.s]) && !m.sent) { waiting = true; post({ cmd: "next" }); render(); return; }
  if (at.s < steps.length - 1) go(at.m, at.s + 1);
  else if (at.m < messages.length - 1) go(at.m + 1, 0);
  else if (m.index + 1 === m.total) { if (RECORDED) location.reload(); else go(0, 0); }
}
function back() {
  if ($("back").disabled) return;
  if (at.s > 0) go(at.m, at.s - 1);
  else if (at.m > 0) go(at.m - 1, stepsOf(messages[at.m - 1]).length - 1);
}
$("next").onclick = next; $("back").onclick = back;
document.addEventListener("keydown", (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.key === "ArrowRight" || e.key === "PageDown") { e.preventDefault(); next(); }
  if (e.key === "ArrowLeft" || e.key === "PageUp") { e.preventDefault(); back(); }
});

// The public site has no agents behind it: it plays back one real run, at its own pace.
const RECORDED = "recorded" in document.documentElement.dataset;
function playback() {
  const player = { settle: 0, again: 0 };
  let events = [], next = 0;
  const give = (e) => player.onmessage({ data: JSON.stringify(e) });
  // Everything up to the message that may be sent next; `pace` keeps the time between the events.
  player.run = (pace) => {
    const sent = events.slice(next).find((e) => e.type === "sent"), start = sent ? sent.t : 0;
    while (next < events.length) {
      const e = events[next++];
      if (pace) setTimeout(() => give(e), e.t - start); else give(e);
      if (e.type === "ready") break;
    }
  };
  fetch("recording.json").then((r) => r.json()).then((all) => { events = all; player.onopen(); player.run(false); })
    .catch(() => player.onerror());
  return player;
}
const post = (body) => {
  if (RECORDED) { if (body.cmd === "next") source.run(true); return; }
  fetch("/control", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
};
const source = RECORDED ? playback() : new EventSource("/events");
// The server repeats every event on each connection, so start from nothing.
source.onopen = () => { messages = []; landed = false; drawn = null; };
source.onmessage = (msg) => {
  handle(JSON.parse(msg.data));
  clearTimeout(source.settle);
  source.settle = setTimeout(update, 30);
};
source.onerror = () => { $("who").textContent = "Bağlantı koptu, yeniden deneniyor"; };
function update() {
  if (!landed && messages.length) { landed = true; if (at.m >= messages.length || (at.m === 0 && at.s === 0)) at = { m: messages.length - 1, s: 0 }; }
  const m = messages[at.m];
  if (m && known(m)) waiting = false;
  if (m && busy(m)) { clearTimeout(source.again); source.again = setTimeout(update, 200); }
  render();
}
addEventListener("DOMContentLoaded", () => render());

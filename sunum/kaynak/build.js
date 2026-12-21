// Builds the deck:  npm install pptxgenjs && node build.js   ->  ../CART_Sunum_v2.pptx and the notes.
// Every number is from docs/deneyler/ or from ornek.txt and dagitim.txt (made by the .py files); sources are in notlar.js.
const fs = require("fs");
const path_ = require("path");
const k = require("./kit");
const notes = require("./notlar");
const { pres, C, HEX, M, R, cx, cw, text, source, line, path, rect, packet, tick, mono, satellite, station } = k;

const SECTIONS = ["Giriş", "Problem", "Fikir", "Mekanizma", "İlk deney", "Demo", "Sonuçlar", "Sınırlılıklar", "Gelecek"];
const SECTION_OF = [0, 0, 1, 2, 2, 3, 3, 3, 3, 4, 5, 6, 6, 7, 7, 8, 8];
SECTIONS.forEach((t) => pres.addSection({ title: t }));
let n = 0;
function slide(title, layout = "Icerik") {
  const note = notes[n], s = pres.addSlide({ masterName: layout, sectionTitle: SECTIONS[SECTION_OF[n++]] });
  s.addText(title, { placeholder: "title" });
  s.addNotes([
    `KONUŞMACI: ${note.kim}   SÜRE: ${note.sure}`, `AMAÇ: ${note.amac}`, `ANLATIM:\n${note.anlat.map((x) => `- ${x}`).join("\n")}`,
    ...(note.sayi ? [`SAYILAR: ${note.sayi}`] : []), `GEÇİŞ: ${note.gecis}`, `KAYNAK: ${note.kaynak}`,
  ].join("\n\n"));
  return s;
}

// Two stations and a satellite; packets lie on the two halves of the link
function linkPicture(s, states) {
  const a = [6.7, 5.55], b = [12.25, 5.55], top = [9.475, 1.6];
  line(s, 6.2, 5.55, R, 5.55, { width: 2 });
  const legs = [[[a[0] + 0.3, a[1] - 1.02], [top[0] - 0.42, top[1] + 0.42]], [[top[0] + 0.42, top[1] + 0.42], [b[0] - 0.3, b[1] - 1.02]]];
  let i = 0;
  for (const [p, q] of legs) {
    line(s, p[0], p[1], q[0], q[1], { width: 1.25 });
    const turn = (Math.atan2(q[1] - p[1], q[0] - p[0]) * 180) / Math.PI;
    for (const f of [0.24, 0.5, 0.76]) {
      const w = 0.62, h = 0.36, x = p[0] + f * (q[0] - p[0]), y = p[1] + f * (q[1] - p[1]);
      if (states[i] === "lost") rect(s, x - w / 2, y - h / 2, w, h, { fill: C.paper, rotate: (turn + 360) % 360, name: "Zemin" });
      packet(s, x - w / 2, y - h / 2, w, h, states[i++], "", { rotate: (turn + 360) % 360 });
    }
  }
  satellite(s, top[0], top[1], 1.25);
  station(s, a[0], a[1], 1, 1.15);
  station(s, b[0], b[1], -1, 1.15);
}

{ // 01
  const s = slide("CART", "Kapak");
  text(s, "Context-Aware\nRecovery Transport\nfor AI Agents", M, 1.75, cw(6), 1.75, { size: 34, bold: true });
  text(s, "Uydu Haberleşmesinde\nBağlam Destekli Paket Kurtarma", M, 3.85, cw(5), 0.9, { size: 22, color: C.gray });
  linkPicture(s, ["data", "data", "data", "data", "lost", "recovered"]);
  line(s, M, 6.3, R, 6.3, { color: C.rule, width: 1 });
  text(s, "Yusuf Alperen Çelik\nMelik Ahmet Caymazoğlu", cx(0), 6.45, cw(4), 0.55, { size: 14 });
  text(s, "Gebze Teknik Üniversitesi\nBilgisayar Mühendisliği", cx(5) + 0.2, 6.45, cw(4), 0.55, { size: 14 });
  text(s, "CSE 476/575\nGüz 2026", cx(9), 6.45, cw(3), 0.55, { size: 14 });
}
{ // 02
  const s = slide("İçerik");
  ["Problem", "Temel fikir", "Çalışma mekanizması", "İlk deney", "Canlı demo", "Deneysel sonuçlar", "Sınırlılıklar", "Gelecek"].forEach((t, i) => {
    const x = cx(2 + 5 * Math.floor(i / 4)), y = 1.75 + 1.25 * (i % 4);
    line(s, x, y, x + cw(5), y, { width: 1.5 });
    text(s, String(i + 1), x, y + 0.17, 0.6, 0.45, { size: 26, bold: true });
    text(s, t, x + 0.6, y + 0.17, cw(5) - 0.6, 0.45, { size: 26 });
  });
}
{ // 03: a space-time diagram, to scale
  const s = slide("Bir paket kaybolursa?");
  text(s, [{ text: "600", options: { fontSize: 100 } }, { text: " ms", options: { fontSize: 36 } }], M, 1.75, cw(4), 1.5, { bold: true, color: C.red, valign: "middle" });
  text(s, "Bir gidiş-dönüş.\nYeniden istemek en az\nbu kadar bekletir.", M, 3.45, cw(4), 1.1, { size: 22 });
  text(s, "GEO uydu senaryomuzun\nvarsayımı. Her uydu sistemi\niçin geçerli değildir.", M, 5.2, cw(4), 0.9, { size: 18, color: C.gray });
  const x0 = 6.35, ms = (R - x0) / 1400, X = (t) => x0 + t * ms, half = 300, slot = 68;
  function lanes(y, h, name) {
    text(s, name, x0, y - 0.62, 5, 0.3, { size: 18, bold: true });
    [["İstasyon A", 0], ["Uydu", h / 2], ["Merkez B", h]].forEach(([t, d]) => {
      text(s, t, 4.95, y + d - 0.15, 1.3, 0.3, { size: 16, color: d === h / 2 ? C.gray : C.ink, valign: "middle" });
      line(s, x0, y + d, R, y + d, { color: d === h / 2 ? C.rule : C.ink, width: 1 });
    });
  }
  // one frame: sent in [end - 68, end], received 300 ms later
  function frame(y, h, end, state) {
    const nack = state === "nack", from = nack ? y + h : y, to = nack ? y : y + h, color = nack ? C.blue : C.ink, kind = nack ? "parity" : "data";
    const long = nack ? 40 : slot; // the NACK is a short frame
    const box = (t, at, st) => packet(s, X(t - long) + 0.02, at === y ? at - 0.2 : at + (nack ? 0.23 : 0.03), long * ms - 0.04, 0.17, st, "");
    box(end, from, kind);
    if (state === "lost") {
      line(s, X(end), from, X(end + half / 2), (from + to) / 2, { width: 1.25 });
      box(end + half, to, "lost");
    } else {
      line(s, X(end), from, X(end + half), to, { width: 1.25, color, arrow: true });
      box(end + half, to, kind);
    }
  }
  const y1 = 2.3, h1 = 1.0, y2 = 4.35, h2 = 1.25;
  lanes(y1, h1, "Kayıp yok");
  [1, 2, 3, 4].forEach((i) => frame(y1, h1, i * slot, "ok"));
  text(s, "572 ms", X(572) + 0.12, y1 + h1 - 0.36, 1.2, 0.3, { size: 18, bold: true });
  lanes(y2, h2, "İkinci paket kayıp, yeniden isteniyor");
  [1, 2, 3, 4].forEach((i) => frame(y2, h2, i * slot, i === 2 ? "lost" : "ok"));
  frame(y2, h2, 544, "nack");
  frame(y2, h2, 952, "again");
  text(s, "NACK", X(700) + 0.1, y2 + h2 / 2 + 0.06, 0.8, 0.3, { size: 16, color: C.blue, bold: true });
  text(s, "1.252 ms", R - 1.2, y2 - 0.62, 1.2, 0.3, { size: 18, bold: true, align: "right" });
  line(s, X(1252), y2 - 0.28, X(1252), y2 + h2, { width: 1 });
  line(s, X(572), y2 + h2 + 0.55, X(1252), y2 + h2 + 0.55, { color: C.red, width: 2.5 });
  text(s, "+680 ms", X(572), y2 + h2 + 0.62, 680 * ms, 0.32, { size: 20, bold: true, color: C.red, align: "center" });
  source(s, "Kaynak: protokol simülatörü, tek örnek mesaj (4 paket, 10 kbps, RTT 600 ms). Ağa erişim süresi dahil değildir.");
}
{ // 04
  const s = slide("Bağlam zaten biliniyorsa?");
  text(s, "Alıcı, eksik içeriği yeniden istemeden önce mevcut bağlamdan yararlanabilir.", M, 2.0, cw(4), 2.2, { size: 26, bold: true });
  text(s, "Bağlam: iki tarafta da bulunan, doğrulanmış önceki mesajlar.", M, 4.95, cw(3), 1.0, { size: 20, color: C.gray });
  const r = 1.95, y = 3.4, a = 7.6, b = 10.0 + 0.2, mid = (a + b) / 2;
  const ang = Math.acos((mid - a) / r), lens = [];
  for (let i = 0; i <= 32; i++) { const t = -ang + (2 * ang * i) / 32; lens.push([a + r * Math.cos(t), y + r * Math.sin(t)]); }
  for (let i = 1; i < 32; i++) { const t = Math.PI - ang + (2 * ang * i) / 32; lens.push([b + r * Math.cos(t), y + r * Math.sin(t)]); }
  path(s, lens, { close: true, fill: C.red, noLine: true });
  for (const x of [a, b]) rect(s, x - r, y - r, 2 * r, 2 * r, { shape: "ellipse", line: C.ink, width: 2, name: "Agent" });
  text(s, "Gönderici\nagent", a - r + 0.25, y - 0.4, 1.9, 0.8, { size: 22, bold: true, valign: "middle" });
  text(s, "Alıcı\nagent", b + r - 2.15, y - 0.4, 1.9, 0.8, { size: 22, bold: true, valign: "middle", align: "right" });
  text(s, "Ortak\ngeçmiş", mid - 0.6, y - 0.35, 1.2, 0.7, { size: 18, bold: true, color: C.paper, align: "center", valign: "middle" });
  const py = 6.0, w = 0.62, step = 0.86, first = mid - 1.5 * step - w / 2;
  const out = 2.35, foot = y + Math.sqrt(r * r - (out - (mid - a)) ** 2); // where the arrows leave and enter the circles
  path(s, [[mid - out, foot], [mid - out, py + 0.2], [first - 0.1, py + 0.2]], { arrow: true, width: 2 });
  ["data", "lost", "data", "data"].forEach((st, i) => packet(s, first + i * step, py, w, 0.4, st, ""));
  const lx = first + step + w / 2;
  path(s, [[mid, y + Math.sqrt(r * r - (mid - a) ** 2)], [mid, y + r + 0.12], [lx, y + r + 0.12], [lx, py - 0.05]], { color: C.red, width: 2.5, arrow: true });
  path(s, [[first + 3 * step + w + 0.1, py + 0.2], [mid + out, py + 0.2], [mid + out, foot + 0.04]], { arrow: true, width: 2 });
}
{ // 05
  const s = slide("Eksik olanı tamamlamak");
  const L = "lost";
  const cut = (kind) => [
    [["The ", 0], ["drop", kind], [" is ", 0], ["about", kind], [" 3", 0], [".", kind], ["2", 0]],
    [["h", kind], ["Pa ", 0], ["in", kind], [" six ", 0], ["hours", kind], [",", 0]],
    [["which", kind], [" matches ", 0], ["what", kind]],
    [["you ", 0], ["see", kind], [" on ", 0], ["the", kind]],
    [["regional ", 0], ["model", kind], [".", 0]],
  ];
  [["1", "Gönderilen", 0], ["2", "Gelen", L], ["3", "Doğrulanan", "red"]].forEach(([no, t, kind], i) => {
    const x = cx(4 * i);
    line(s, x, 1.65, x + cw(4), 1.65, { width: 1.5, color: i === 2 ? C.red : C.ink });
    text(s, [{ text: no + "  ", options: { bold: true } }, { text: t, options: { bold: true } }], x, 1.8, cw(4), 0.4, { size: 22, color: i === 2 ? C.red : C.ink });
    mono(s, x, 2.45, 20, cut(kind), { step: 1.7 });
  });
  line(s, M, 5.15, R, 5.15, { color: C.rule, width: 1 });
  text(s, "Modelin\nilk tahmini", M, 5.32, cw(2), 0.75, { size: 20, bold: true });
  mono(s, cx(2) + 0.05, 5.3, 20, [
    [["The ", 0], ["pressure", "wrong"], [" is ", 0], ["down", "wrong"], [" 3.2 hPa in six hours,", 0]],
    [["which matches what you see on the regional model.", 0]],
  ], { step: 1.5 });
  text(s, "11 parçanın 9'u doğru: akıcı ama yanlış. Bu yüzden doğrulama şart.", cx(2) + 0.05, 6.3, R - cx(2) - 0.05, 0.4, { size: 22, bold: true });
  source(s, "Kaynak: data/b2/iot.jsonl (kurgu hava istasyonu konuşması). 4 veri paketinden 2'si kayıp; kayıplar örnek için seçildi.");
}
{ // 06: the same sentence and the same lost packet, packed in two ways
  const s = slide("Komşu kelimeler ayrı pakette");
  const lines = [["The", "drop", "is", "about", "3.2"], ["hPa", "in", "six", "hours,", "which", "matches"], ["what", "you", "see", "on", "the"], ["regional", "model."]];
  const w = cw(6) - 0.2, size = 20, em = (size / 72) * 0.60205, step = 0.72, y = 2.4, LOST = 2;
  const inOrder = (i) => (i < 5 ? 1 : i < 10 ? 2 : i < 14 ? 3 : 4), dealt = (i) => (i % 4) + 1;
  const half = (x, head, color, packetOf, share, right) => {
    line(s, x, 1.55, x + w, 1.55, { width: 1.5, color });
    text(s, head, x, 1.68, w, 0.45, { size: 26, bold: true, color });
    let i = 0;
    lines.forEach((words, l) => {
      const runs = [];
      let at = 0;
      words.forEach((word, j) => {
        const no = packetOf(i++), last = runs[runs.length - 1];
        // neighbours that are lost together leave one long gap
        if (no === LOST && last && last[1] === "lost") last[0] += " " + word;
        else if (no === LOST) runs.push(...(j ? [[" ", 0]] : []), [word, "lost"]);
        else runs.push([(j ? " " : "") + word, 0]);
        if (j) at += 1;
        text(s, String(no), x + (at + word.length / 2) * em - 0.2, y + l * step + 0.37, 0.4, 0.26, { size: 16, align: "center", bold: no === LOST, color: no === LOST ? C.ink : C.gray });
        at += word.length;
      });
      mono(s, x, y + l * step, size, [runs]);
    });
    line(s, x, 5.42, x + w, 5.42, { width: 1, color: C.rule });
    text(s, share, x, 5.5, 1.35, 0.7, { size: 40, bold: true, color, valign: "middle" });
    text(s, "kurtarılan paket\n(ön deney)", x + 1.35, 5.5, 1.8, 0.7, { size: 16, color: C.gray, valign: "middle" });
    text(s, right, x + 3.35, 5.5, 1.0, 0.7, { size: 22, bold: true, color, valign: "middle" });
    text(s, "doğru tahmin\n(tek mesaj)", x + 4.35, 5.5, w - 4.35, 0.7, { size: 16, color: C.gray, valign: "middle" });
  };
  half(M, "Sırayla gönderseydik", C.ink, inOrder, "%8", "11/72");
  half(R - w, "Dağıtarak gönderiyoruz", C.red, dealt, "%78", "52/69");
  text(s, "Rakam, kelimenin gittiği paket. İki yanda da 2. paket kayıp ve 5 kelime eksik.", M, 6.4, cw(12), 0.34, { size: 18 });
  source(s, "Çizim kelimelerle basitleştirildi. Ön deney: ilk tasarım, 8 kelimelik paket, FEC yok, 1 paket kayıp (DENEY_2). Tek mesaj: 2 paket kayıp, ilk tahmin.");
}
{ // 07
  const s = slide("Üç aşamalı kurtarma");
  const w = 3.2, y = 2.25, h = 1.95, xs = [M, (M + R - w) / 2, R - w];
  const box = (i, no, head, body, fill, color, border) => {
    rect(s, xs[i], y, w, h, fill ? { fill } : { line: border, width: 2 });
    text(s, no, xs[i] + 0.2, y + 0.15, 0.5, 0.5, { size: 28, bold: true, color });
    text(s, head, xs[i] + 0.65, y + 0.15, w - 0.75, 0.5, { size: 22, bold: true, color, valign: "middle" });
    text(s, body, xs[i] + 0.2, y + 0.8, w - 0.25, 1.05, { size: 18, color });
  };
  box(0, "1", "FEC", "Kayıp, gelen yedekten\nfazla değilse eksik paket\nkesin hesaplanır.", C.blue, C.paper);
  box(1, "2", "Bağlam + model", "En az 1 yedek geldiyse ve\naçık, veri paketlerinin en\nfazla %40'ı ise denenir.", C.red, C.paper);
  box(2, "3", "Yeniden iste", "Yalnızca yedeğin\nkarşılayamadığı kadar\npaket istenir (NACK).", null, C.blue, C.blue);
  // forward
  const my = y + h / 2;
  line(s, xs[0] + w, my, xs[1], my, { arrow: true, width: 2 });
  text(s, "yetmezse", xs[0] + w, my - 0.36, xs[1] - xs[0] - w, 0.28, { size: 16, align: "center" });
  line(s, xs[1] + w, my, xs[2], my, { arrow: true, width: 2 });
  text(s, "şart yoksa,\naday biterse", xs[1] + w, my - 0.62, xs[2] - xs[1] - w, 0.54, { size: 14, align: "center" });
  // in, and back from stage 3
  line(s, xs[0] + 0.5, 1.5, xs[0] + 0.5, y, { arrow: true, width: 2 });
  text(s, "paketler", xs[0] + 0.62, 1.47, 1.2, 0.28, { size: 16 });
  path(s, [[xs[2] + w / 2, y], [xs[2] + w / 2, 1.75], [xs[0] + w - 0.6, 1.75], [xs[0] + w - 0.6, y]], { arrow: true, width: 2, color: C.blue });
  text(s, "yeniden gelen paketler", xs[1], 1.43, w, 0.28, { size: 16, color: C.blue, align: "center" });
  // the gate
  const gy = 5.0, gh = 0.72, gw = xs[1] + w - M;
  s.addText([{ text: "Hash doğrulaması", options: { fontSize: 24, bold: true } }, { text: "   bütün mesaj, 8 B BLAKE2b", options: { fontSize: 18 } }],
    { shape: "rect", x: M, y: gy, w: gw, h: gh, fill: { color: C.ink }, color: C.paper, align: "left", valign: "middle", margin: [14, 0, 0, 0], objectName: "Hash doğrulaması", lang: "tr-TR" });
  line(s, xs[0] + w / 2, y + h, xs[0] + w / 2, gy, { arrow: true, width: 2 });
  line(s, xs[1] + w / 2 - 0.5, y + h, xs[1] + w / 2 - 0.5, gy, { arrow: true, width: 2 });
  text(s, "aday", xs[1] + w / 2 - 1.2, y + h + 0.24, 0.6, 0.28, { size: 16, align: "right" });
  line(s, xs[1] + w / 2 + 0.3, gy, xs[1] + w / 2 + 0.3, y + h, { arrow: true, width: 2 });
  text(s, "sıradaki", xs[1] + w / 2 + 0.42, y + h + 0.24, 1.1, 0.28, { size: 16 });
  path(s, [[M + gw, gy + gh / 2], [xs[2] + w / 2, gy + gh / 2], [xs[2] + w / 2, y + h]], { arrow: true, width: 2 });
  text(s, "tutmazsa", M + gw + 0.2, gy + gh / 2 - 0.34, 1.2, 0.28, { size: 16 });
  // out
  line(s, xs[0] + w / 2, gy + gh, xs[0] + w / 2, 6.35, { arrow: true, width: 2 });
  tick(s, xs[0] + w / 2 - 0.55, gy + gh + 0.17, 0.3);
  text(s, "Teslim", xs[0] + w / 2 - 0.8, 6.37, 1.6, 0.42, { size: 24, bold: true, align: "center" });
  text(s, "Hash tutmadan hiçbir metin teslim edilmez.", xs[1], 6.37, 6.6, 0.42, { size: 22, bold: true });
  source(s, "Kaynak: src/cart/core/receiver.py, src/cart/baselines/hybrid.py");
}
{ // 08
  const s = slide("Önce deterministik kurtarma");
  const w = 0.96, h = 0.58, step = 1.1, px = cx(3), tx = px + 5 * step + 0.45;
  const rows = [
    ["Gönderilen", ["data", "data", "data", "data", "parity"], "4 veri + 1 yedek"],
    ["Bir paket kayıp", ["data", "data", "lost", "data", "parity"], "Kayıp 1, yedek 1"],
    ["FEC hesaplar", ["data", "data", "recovered", "data", "parity"], "Kesin sonuç, model yok"],
    ["İki paket kayıp", ["lost", "data", "lost", "data", "parity"], "Açık 1, model denenir"],
  ];
  const ys = [1.8, 2.9, 3.75, 5.15];
  rows.forEach(([a, st, b], i) => {
    text(s, a, M, ys[i], cw(3), h, { size: 24, bold: true, valign: "middle" });
    st.forEach((x, j) => packet(s, px + j * step + (j === 4 ? 0.12 : 0), ys[i], w, h, x, j === 4 ? "Y" : String(j)));
    text(s, b, tx, ys[i], R - tx, h, { size: 20, valign: "middle", color: i === 3 ? C.red : C.ink, bold: i === 3 });
  });
  line(s, M, 2.64, R, 2.64, { color: C.rule, width: 1 });
  line(s, M, 4.74, R, 4.74, { color: C.rule, width: 1 });
  text(s, "Kural: kayıp paket sayısı ≤ gelen yedek sayısı ise FEC yeter. Model FEC'in yerine geçmez.", M, 6.15, cw(12), 0.4, { size: 20 });
  source(s, "Reed–Solomon kodu; yedek sayısı mesaja göre değişir, en az 1'dir. Kaynak: src/cart/baselines/erasure.py, plain.py");
}
{ // 09
  const s = slide("Tahmin et. Doğrula.");
  const xs = [cx(0), cx(4), cx(8)], w = cw(4);
  // the two gaps and the equation that ties them
  mono(s, xs[0], 1.75, 22, [[["above 15 m/", 0], ["s", "lost"], [" from now", 0]]]);
  mono(s, 5.35, 1.75, 22, [[['"14:00", "', 0], ["15", "lost"], [':00"]', 0]]]);
  const em = (22 / 72) * 0.60205, g1 = xs[0] + 11.5 * em, g2 = 5.35 + 11 * em;
  path(s, [[g1, 2.22], [g1, 2.52], [g2, 2.52], [g2, 2.22]], { color: C.blue, width: 2 });
  text(s, "yedek paketin denklemi: birini bilen ötekini hesaplar", g1 + 0.12, 2.58, 5.5, 0.3, { size: 16, color: C.blue });
  text(s, "Model 15'i tek başına\nbilemez: 16'ya %35,\n15'e %33 veriyor.", xs[2] + 0.55, 1.7, w - 0.55, 0.95, { size: 18, color: C.gray });
  // three steps over a table of real candidates
  const hy = 3.2;
  [["Model aday üretir", C.red], ["Denklem ötekini verir", C.blue], ["Hash karar verir", C.ink]].forEach(([t, f], i) => {
    s.addText(t, { shape: "rect", x: xs[i], y: hy, w: i < 2 ? w - 0.35 : w, h: 0.6, fill: { color: f }, color: C.paper, fontSize: 22, bold: true, align: "left", valign: "middle", margin: [12, 0, 0, 0], objectName: `Adım ${i + 1}`, lang: "tr-TR" });
    if (i < 2) line(s, xs[i] + w - 0.35, hy + 0.3, xs[i + 1], hy + 0.3, { arrow: true, width: 2 });
  });
  [["s", "%99", "15", "15:00", 1], ["h", "%0,2", "ople", "ople:00"], ["sec", "%0,2", "iff", "iff:00"], ["S", "%0,1", " num", " num:00"]].forEach(([g, p, o, full, ok], i) => {
    const y = 4.05 + i * 0.6, color = ok ? C.red : C.gray;
    if (i) line(s, M, y - 0.09, xs[1] + w - 0.35, y - 0.09, { color: C.rule, width: 1 });
    text(s, g, xs[0] + 0.17, y, 1.4, 0.42, { size: 22, mono: true, bold: !!ok, color, valign: "middle" });
    text(s, p, xs[0] + 1.8, y, 1.3, 0.42, { size: 20, color, valign: "middle" });
    text(s, o.trim(), xs[1] + 0.17, y, 1.4, 0.42, { size: 22, mono: true, bold: !!ok, color, valign: "middle" });
    text(s, ok ? "olası" : "anlamsız, geriye düşer", xs[1] + 1.25, y, 2.35, 0.42, { size: ok ? 18 : 16, color, valign: "middle" });
  });
  tick(s, xs[2] + 0.17, 4.12, 0.3, C.red);
  text(s, "Tutarsa: teslim", xs[2] + 0.7, 4.05, w - 0.7, 0.42, { size: 22, bold: true, color: C.red, valign: "middle" });
  line(s, xs[2], 4.56, R, 4.56, { color: C.rule, width: 1 });
  text(s, "Tutmazsa: sıradaki aday", xs[2] + 0.17, 4.65, w - 0.17, 0.42, { size: 20, valign: "middle" });
  line(s, xs[2], 5.16, R, 5.16, { color: C.rule, width: 1 });
  text(s, "Aday kalmazsa: NACK", xs[2] + 0.17, 5.25, w - 0.17, 0.42, { size: 20, valign: "middle" });
  text(s, "Hash yanlış tahmini yakalar. Kimlik doğrulama ya da şifreleme değildir.", M, 6.42, cw(12), 0.36, { size: 18 });
  source(s, "Kaynak: sunum/kaynak/ornek.txt (gerçek model çıktısı). Mesajın diğer eksikleri gösterilmedi; hash bütün mesajla karşılaştırılır.");
}
const BAR = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelColor: HEX.ink, dataLabelColor: HEX.ink, catAxisLabelFontSize: 16, dataLabelFontSize: 16, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showValue: true, dataLabelPosition: "outEnd" };
{ // 10
  const s = slide("İlk yaklaşım yetmedi.");
  const w = cw(6) - 0.2, xs = [M, R - w];
  const half = (x, label, head, body, color, strip) => {
    line(s, x, 1.65, x + w, 1.65, { width: 1.5, color });
    text(s, label, x, 1.78, w, 0.3, { size: 16, color: C.gray });
    text(s, head, x, 2.06, w, 0.45, { size: 26, bold: true, color });
    strip.forEach((st, i) => packet(s, x + i * 0.57, 2.72, 0.47, 0.36, st, ""));
    text(s, body, x, 3.25, w, 0.7, { size: 20 });
  };
  half(xs[0], "İlk CART", "Model tek başına", "Yedek yok; tahmini digest doğruluyor.\nMesaj başına 9,6 çerçeve.", C.ink, Array(10).fill("data"));
  half(xs[1], "CART + FEC", "Önce FEC, sonra model", "Tahmini yedek paket ve hash sınıyor.\nMesaj başına 6,4 çerçeve, FEC ile aynı.", C.red, [...Array(5).fill("data"), "parity"]);
  line(s, xs[0] + w + 0.05, 2.9, xs[1] - 0.05, 2.9, { arrow: true, width: 2 });
  text(s, "Ortalama teslim süresi, ms", M, 4.17, 6, 0.32, { size: 18, bold: true });
  s.addChart(pres.charts.BAR, [{ name: "Ortalama teslim süresi (ms)", labels: ["Yalnız yeniden isteme", "İlk CART", "FEC", "CART + FEC"], values: [779, 632, 547, 498] }], {
    ...BAR, x: M, y: 4.6, w: cw(12), h: 2.15, barDir: "bar", catAxisOrientation: "maxMin", chartColors: ["8FA0AD", HEX.ink, HEX.blue, HEX.red], barGapWidthPct: 35,
    valAxisMinVal: 0, valAxisMaxVal: 850, dataLabelFontBold: true, dataLabelFormatCode: "0", objectName: "Grafik: ortalama süre", altText: "Ortalama teslim süresi: yalnız yeniden isteme 779, ilk CART 632, FEC 547, CART + FEC 498 ms",
    layout: { x: 0.2, y: 0.02, w: 0.78, h: 0.96 },
  });
  source(s, "450 uzun mesaj × 3 tekrar; kayıp varsayımı %10, bağımsız; 26 kbps, RTT 600 ms (simülasyon). Kaynak: DENEY_5");
}
{ // 11
  const s = slide("Sistem çalışırken.", "Demo");
  const y = 4.75, w = 0.95, h = 0.6;
  line(s, M, y + h / 2, R, y + h / 2, { color: C.paper, width: 1.5 });
  [2.2, 3.55, 4.9, 6.25, 7.6, 8.95, 10.3].forEach((x, i) => {
    if (i === 3) s.addShape("rect", { x, y, w, h, fill: { color: C.red }, line: { color: C.paper, width: 1.75, dashType: "dash" }, objectName: "Paket (kayıp)" });
    else rect(s, x, y, w, h, { fill: C.paper, name: "Paket" });
  });
  for (const x of [M, R - 0.6]) rect(s, x, y, 0.6, h, { fill: C.ink, name: "Agent" });
  text(s, "A", M, y, 0.6, h, { size: 24, bold: true, color: C.paper, align: "center", valign: "middle" });
  text(s, "B", R - 0.6, y, 0.6, h, { size: 24, bold: true, color: C.paper, align: "center", valign: "middle" });
  text(s, "Canlı demo", M, 6.05, 6, 0.45, { size: 26, bold: true, color: C.paper });
}
{ // 12
  const s = slide("Nasıl test ettik?");
  const w = (R - M + 0.45) / 4, bw = w - 0.45, xs = [0, 1, 2, 3].map((i) => M + i * w), y = 1.75, h = 1.95;
  [["Uydu kanalı", "Sionna + OpenNTN"], ["Kayıp listesi", "listeden bir kesit"], ["Protokol", "olay simülatörü"], ["Teslim süresi", "ilk gönderimden\ntam teslime, ms"]].forEach(([a, b], i) => {
    rect(s, xs[i], y, bw, h, { line: C.ink, width: 1.5 });
    text(s, a, xs[i] + 0.15, y + 0.12, w - 0.5, 0.35, { size: 20, bold: true });
    text(s, b, xs[i] + 0.15, y + 0.47, w - 0.5, 0.55, { size: 16, color: C.gray });
    if (i < 3) line(s, xs[i] + bw, y + h / 2, xs[i + 1], y + h / 2, { arrow: true, width: 2 });
  });
  satellite(s, xs[0] + bw / 2, y + 1.42, 0.8);
  const trace = fs.readFileSync(path_.join(__dirname, "../../data/sionna/robust_urban-nlos_3kmh_+0dB.txt"), "utf8").split("\n").filter((x) => !x.startsWith("#")).join("");
  // the first 24 frames in a row with as many losses as the whole list has on average (13.7%, 3 of 24)
  const cell = 0.17, from = [...trace].findIndex((_, i) => i % 24 === 0 && trace.slice(i, i + 24).split("1").length === 4);
  [...trace.slice(from, from + 24)].forEach((b, i) => {
    const x = xs[1] + 0.17 + (i % 12) * 0.2, yy = y + 1.15 + Math.floor(i / 12) * 0.32;
    if (b === "1") s.addShape("rect", { x, y: yy, w: cell, h: 0.24, line: { color: C.gray, width: 1, dashType: "sysDash" }, objectName: "Kayıp çerçeve" });
    else rect(s, x, yy, cell, 0.24, { fill: C.ink, name: "Çerçeve" });
  });
  packet(s, xs[2] + 0.17, y + 1.25, 0.45, 0.36, "data"); packet(s, xs[2] + 0.75, y + 1.25, 0.45, 0.36, "lost"); packet(s, xs[2] + 1.33, y + 1.25, 0.45, 0.36, "data"); packet(s, xs[2] + 1.91, y + 1.25, 0.45, 0.36, "parity");
  line(s, xs[3] + 0.17, y + 1.55, xs[3] + 2.35, y + 1.55, { width: 2 });
  for (const x of [0.17, 2.35]) line(s, xs[3] + x, y + 1.4, xs[3] + x, y + 1.7, { width: 2 });
  const rows = [
    ["Mesaj", "450 uzun (ortanca 122–153 kelime), 636 kısa (37–55 kelime)"],
    ["Kanal", "14 koşul: açık arazi ve şehir, −8 ile +10 dB, 10 ve 26 kbps; RTT 600 ms"],
    ["Kayıp", "Çerçevelerin %3 ile %62'si, koşula göre"],
    ["Yöntem", "8 yöntem; ana karşılaştırma CART + FEC ile aynı sayıda yedekli FEC"],
  ];
  rows.forEach(([a, b], i) => {
    const yy = 4.1 + i * 0.5;
    line(s, M, yy, R, yy, { color: C.rule, width: 1 });
    text(s, a, M, yy + 0.07, cw(2), 0.38, { size: 20, bold: true, valign: "middle" });
    text(s, b, cx(2), yy + 0.07, cw(10), 0.38, { size: 20, valign: "middle" });
  });
  text(s, "Bütün sonuçlar simülasyondur; gerçek bir uyduda ölçüm yapılmadı.", M, 6.3, cw(12), 0.4, { size: 22, bold: true, color: C.red });
  source(s, "3GPP TR 38.811 kanal modeli; her koşul 3 tekrar, toplam 364.896 satır. Kaynak: DENEY_6, DENEY_7");
}
{ // 13
  const s = slide("Uzun mesajlarda avantaj");
  text(s, [{ text: "9", options: { color: C.red } }, { text: "/14", options: { color: C.ink } }], M, 1.45, cw(5), 1.6, { size: 110, bold: true, valign: "middle" });
  text(s, "kanal koşulunda CART + FEC,\naynı sayıda yedek gönderen\nFEC'ten anlamlı ölçüde hızlı.", M, 3.2, cw(5), 1.1, { size: 22, bold: true });
  text(s, "Kalan 5 koşulda fark belirsiz.", M, 4.35, cw(5), 0.35, { size: 20 });
  [["Şehir", 5, 6], ["Açık arazi", 3, 6], ["26 kbps hat", 1, 2]].forEach(([t, good, all], i) => {
    const y = 5.05 + i * 0.52;
    text(s, t, M, y, 1.6, 0.34, { size: 18, valign: "middle" });
    for (let j = 0; j < all; j++) rect(s, M + 1.65 + j * 0.46, y, 0.36, 0.34, j < good ? { fill: C.red, name: "Anlamlı" } : { line: C.gray, width: 1.25, name: "Belirsiz" });
  });
  const x = cx(5) + 0.35, w = R - x;
  text(s, "Ortalama teslim süresi, ms", x, 1.6, w, 0.32, { size: 18, bold: true });
  rect(s, x, 2.06, 0.22, 0.22, { fill: C.blue, name: "Lejant" }); text(s, "FEC", x + 0.32, 2.0, 0.8, 0.34, { size: 18, valign: "middle" });
  rect(s, x + 1.15, 2.06, 0.22, 0.22, { fill: C.red, name: "Lejant" }); text(s, "CART + FEC", x + 1.47, 2.0, 2, 0.34, { size: 18, valign: "middle" });
  const snr = ["−4", "−2", "0", "+2", "+4", "+6"].map((v) => `${v} dB`);
  s.addChart(pres.charts.BAR, [{ name: "FEC", labels: snr, values: [1972, 1211, 912, 766, 704, 674] }, { name: "CART + FEC", labels: snr, values: [1622, 1055, 837, 732, 694, 673] }], {
    ...BAR, x, y: 2.55, w, h: 3.15, barDir: "col", barGrouping: "clustered", chartColors: [HEX.blue, HEX.red], barGapWidthPct: 30, valAxisMinVal: 0, valAxisMaxVal: 2100, showLegend: false,
    dataLabelFontSize: 14, dataLabelFormatCode: "0", objectName: "Grafik: şehir koşulları", altText: "Şehir koşullarında FEC ve CART + FEC ortalama teslim süresi", layout: { x: 0, y: 0.02, w: 1, h: 0.86 },
  });
  line(s, x, 5.78, R, 5.78, { color: C.rule, width: 1 });
  ["−351", "−156", "−75", "−35", "−11", "−1"].forEach((d, i) => text(s, d, x + (i * w) / 6, 5.86, w / 6, 0.34, { size: 18, bold: i < 5, color: i < 5 ? C.red : C.gray, align: "center" }));
  text(s, "Eşli fark, ms. Son sütunda belirsiz. Şehir, 10 kbps, RTT 600 ms.", x, 6.25, w, 0.3, { size: 16, color: C.gray });
  source(s, "Anlamlı: eşli farkın %95 güven aralığı sıfırı içermiyor. 450 uzun mesaj × 3 tekrar, simülasyon. Kaynak: DENEY_6, 3. bölüm");
}
{ // 14
  const s = slide("Her koşulda değil.");
  const X = [cx(0), cx(2), cx(5) - 0.25, cx(8) - 0.5], W = [cw(2), cw(3) - 0.4, cw(3) - 0.4, cw(4) + 0.5];
  ["", "Avantaj var", "Yok ya da az", "Ölçülen"].forEach((t, i) => t && text(s, t, X[i], 1.6, W[i], 0.4, { size: 22, bold: true, color: i === 1 ? C.red : C.ink }));
  const rows = [
    ["Mesaj", "Uzun", "Kısa", "Kısada 14 koşulun hiçbirinde\nkazanç yok, 3'ünde 4–44 ms geride"],
    ["Sinyal", "Zayıf", "İyi ya da çok zayıf", "Kayıp %3 iken fark 1 ms, belirsiz;\n%62 iken mesajların %43'ü ulaşmıyor"],
    ["Yedek", "Fazlasına yer yok", "Bir yedek daha\ngönderilebiliyor", "2 yedekli FEC, 14 koşulun 8'inde\ndaha hızlı; 6'sında belirsiz"],
    ["Hesaplama", "Alıcıda GPU", "Yavaş bilgisayar", "Kurtarma başına ortalama\n176 ms (Tesla T4)"],
  ];
  rows.forEach((r, i) => {
    const y = 2.15 + i * 1.12;
    line(s, M, y, R, y, { width: i ? 1 : 1.5, color: i ? C.rule : C.ink });
    r.forEach((t, j) => text(s, t, X[j], y + 0.17, W[j], 0.8, { size: j === 3 ? 18 : 22, bold: j === 0, color: j === 1 ? C.red : j === 3 ? C.gray : C.ink, valign: "middle" }));
  });
  source(s, "Karşılaştırma: 1 yedekli CART + FEC; simülasyon. T4 süresi: şehir, 0 dB, uzun mesaj. Kaynak: DENEY_6");
}
{ // 15
  const s = slide("Nerede işe yarayabilir?");
  text(s, "Uygun olabileceği yerler; hiçbirinde deneme yapılmadı.", M, 1.3, cw(12), 0.36, { size: 20, color: C.gray });
  // three senders, one kind of receiver: the strong side
  const bx = cx(9) - 0.3, bw = R - bx, top = 1.88, row = 1.0;
  rect(s, bx, top, bw, 3 * row, { fill: C.ink, name: "Alıcı" });
  s.addText("Model burada çalışır", { shape: "rect", x: bx, y: top + 3 * row, w: bw, h: 0.44, fill: { color: C.red }, color: C.paper, fontSize: 18, bold: true, align: "left", valign: "middle", margin: [14, 0, 0, 0], objectName: "Model", lang: "tr-TR" });
  [["Uzak ölçüm\nistasyonu", "ölçüm ve durum raporu", "Yerinde kimse yok, tek bağlantı uydu", "Merkez"],
    ["Açık denizdeki\ngemi", "konum, hava ve arıza bilgisi", "Karasal ağ yok, her istek uydudan döner", "Kıyıdaki ofis"],
    ["Afet bölgesindeki\nekip", "durum ve ihtiyaç raporu", "Yerdeki ağ çökmüşse istek uydudan döner", "Koordinasyon\nmerkezi"]].forEach(([from, what, why, to], i) => {
    const y = top + (i + 0.5) * row, x = cx(3) - 0.1;
    text(s, from, M, y - 0.38, cw(3) - 0.2, 0.76, { size: 22, bold: true, valign: "middle" });
    line(s, x, y, bx, y, { arrow: true, width: 2 });
    text(s, what, x, y - 0.36, bx - x - 0.2, 0.32, { size: 18 });
    text(s, why, x, y + 0.06, bx - x - 0.2, 0.3, { size: 16, color: C.gray });
    text(s, to, bx + 0.2, y - 0.38, bw - 0.3, 0.76, { size: 22, bold: true, color: C.paper, valign: "middle" });
  });
  text(s, "Dördü bir aradaysa mantıklı", M, 5.5, cw(6), 0.34, { size: 18, bold: true });
  [["Sinyal zayıf", "kayıp yüksek"], ["Beklemek pahalı", "gidiş-dönüş uzun"], ["Mesaj uzun", "paket küçük"], ["Alıcı güçlü", "modeli o çalıştırır"]].forEach(([a, b], i) => {
    line(s, cx(3 * i), 5.92, cx(3 * i) + cw(3), 5.92, { width: 1.5 });
    text(s, a, cx(3 * i), 6.0, cw(3), 0.36, { size: 22, bold: true });
    text(s, b, cx(3 * i), 6.38, cw(3), 0.3, { size: 16, color: C.gray });
  });
  source(s, "Senaryolar düşünce düzeyindedir, gerçek bir kuruluma dayanmaz. Kaynak: docs/SUNUM.md, 5. bölüm");
}
{ // 16
  const s = slide("Bağlamın farkında olan ağlar");
  const by = 3.1, bh = 2.0, bw = cw(4) - 0.4;
  rect(s, M, by, bw, bh, { fill: C.red });
  text(s, "Bugün", M + 0.2, by + 0.15, bw - 0.4, 0.35, { size: 18, color: C.paper });
  text(s, "CART + FEC", M + 0.2, by + 0.5, bw - 0.4, 0.5, { size: 28, bold: true, color: C.paper });
  text(s, "Simülasyonda ölçüldü,\nUDP üzerinde gösterildi.", M + 0.2, by + 1.1, bw - 0.4, 0.75, { size: 18, color: C.paper });
  const x = cx(5), w = R - x, jx = (M + bw + x) / 2, mid = by + bh / 2;
  text(s, "Araştırma yönleri: henüz geliştirilmedi", x, 1.42, w, 0.35, { size: 18, color: C.gray });
  const hh = 1.36, tops = [-1, 0, 1].map((i) => mid - hh / 2 + i * (hh + 0.18));
  tops.forEach((y, i) => {
    rect(s, x, y, w, hh, { line: C.ink, width: 1.5 });
    if (i === 1) line(s, M + bw, mid, x, mid, { arrow: true, width: 2 });
    else path(s, [[jx, mid], [jx, y + hh / 2], [x, y + hh / 2]], { arrow: true, width: 2 });
    const [a, b] = [["Bağlam destekli protokoller", "İki ucun da bildiğini ağ\nyeniden taşımayabilir."], ["Adaptif yedeklilik", "Yedek miktarı hattın durumuna\ngöre değişebilir."], ["Geri kanalsız iletim", "Yeniden istemek mümkün değilken\nbağlam mesajı kurtarabilir."]][i];
    text(s, a, x + 2.15, y + 0.14, w - 2.3, 0.42, { size: 24, bold: true });
    text(s, b, x + 2.15, y + 0.56, w - 2.3, 0.7, { size: 18, color: C.gray });
  });
  const gx = x + 0.25, c = tops.map((y) => y + hh / 2);
  for (const d of [0, 0.62]) rect(s, gx + d + 0.05, c[0] - 0.45, 0.9, 0.9, { shape: "ellipse", line: C.ink, width: 1.75, name: "Agent" });
  [1, 2, 3].forEach((p, r) => { for (let j = 0; j < 3 + p; j++) rect(s, gx + j * 0.27, c[1] - 0.44 + r * 0.33, 0.22, 0.22, { fill: j < 3 ? C.ink : C.blue, name: "Paket" }); });
  packet(s, gx, c[2] - 0.15, 0.4, 0.3, "data"); packet(s, gx + 0.5, c[2] - 0.15, 0.4, 0.3, "data"); line(s, gx + 1.0, c[2], gx + 1.65, c[2], { arrow: true, width: 2 });
  source(s, "Kaynak: docs/SUNUM.md, 6. bölüm. Bu yönlerin hiçbiri denenmedi.");
}
{ // 17
  const s = slide("Teşekkürler.", "Kapak");
  text(s, "Sorular", M, 1.9, cw(4), 0.6, { size: 34, bold: true, color: C.gray });
  linkPicture(s, ["data", "data", "data", "data", "recovered", "data"]);
  line(s, M, 6.3, R, 6.3, { color: C.rule, width: 1 });
  text(s, "Yusuf Alperen Çelik\nMelik Ahmet Caymazoğlu", cx(0), 6.45, cw(4), 0.55, { size: 14 });
  text(s, "Kod, deneyler ve belgeler", cx(5) + 0.2, 6.45, cw(4), 0.28, { size: 14 });
  text(s, "github.com/melik-droid/CART", cx(9), 6.45, cw(3), 0.28, { size: 14 });
}

const seconds = notes.reduce((t, x) => t + Number(x.sure.split(":")[0]) * 60 + Number(x.sure.split(":")[1]), 0);
if (n !== notes.length || seconds !== 1500) throw new Error(`${n} slides, ${notes.length} notes, ${seconds} s`);
const md = ["# CART sunumu: konuşmacı notları", "", "Bu dosyayı `kaynak/build.js` üretir; metni değiştirmek için `kaynak/notlar.js` düzenlenir. Toplam süre 25 dakika.", "",
  ...notes.flatMap((x, i) => [`## ${i + 1}. ${x.baslik}`, "", `**Konuşan:** ${x.kim} · **Süre:** ${x.sure}`, "", `**Amaç:** ${x.amac}`, "", ...x.anlat.map((a) => `- ${a}`), "",
    ...(x.sayi ? [`**Sayılar:** ${x.sayi}`, ""] : []), `**Geçiş:** ${x.gecis}`, "", `**Kaynak:** ${x.kaynak}`, ""])];
fs.writeFileSync(path_.join(__dirname, "../KONUSMACI_NOTLARI.md"), md.join("\n"));
k.save(path_.join(__dirname, "../CART_Sunum_v2.pptx")).then(() => console.log("ok"));

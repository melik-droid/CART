// Shared grid, colours and drawing helpers of the deck. Units: inches, slide 13.333 x 7.5.
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const JSZip = require(require.resolve("jszip", { paths: [require.resolve("pptxgenjs")] }));

const HEX = { ink: "171717", paper: "F5F2E9", gray: "62625D", rule: "D8D5CB", red: "D63B30", blue: "536D80" };
const THEME = {
  dk1: HEX.ink, lt1: HEX.paper, dk2: HEX.gray, lt2: HEX.rule, accent1: HEX.red, accent2: HEX.blue,
  accent3: HEX.ink, accent4: HEX.gray, accent5: HEX.rule, accent6: "8FA0AD", hlink: HEX.ink, folHlink: HEX.gray,
};
const FONT = "Helvetica Neue";
const MONO = "Menlo"; // on every Mac; IBM Plex Mono is not installed on the presentation computers
const MONO_EM = 0.60205; // advance of every Menlo glyph

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "CART: Context-Aware Recovery Transport for AI Agents";
pres.author = "Yusuf Alperen Çelik, Melik Ahmet Caymazoğlu";
const S = pres.SchemeColor;
const C = { ink: S.text1, paper: S.background1, gray: S.text2, rule: S.background2, red: S.accent1, blue: S.accent2 };

// 12 columns, margin 0.6, gutter 0.2
const M = 0.6, R = 12.733, COL = (R - M - 11 * 0.2) / 12;
const cx = (n) => M + n * (COL + 0.2); // left edge of column n (0-based)
const cw = (n) => n * COL + (n - 1) * 0.2; // width of n columns

const slideNumber = (color) => ({ x: 12.133, y: 6.95, w: 0.6, h: 0.25, align: "right", fontSize: 12, color, margin: 0 });
const title = (x, y, w, h, fontSize, color) => ({
  placeholder: { options: { name: "title", type: "title", x, y, w, h, fontSize, color, bold: true, align: "left", valign: "top", margin: 0 }, text: "" },
});
pres.defineSlideMaster({ title: "Kapak", background: { color: C.paper }, objects: [title(M, 0.45, 6.8, 1.3, 80, C.ink)] });
pres.defineSlideMaster({ title: "Icerik", background: { color: C.paper }, objects: [title(M, 0.5, cw(12), 0.75, 40, C.ink)], slideNumber: slideNumber(C.gray) });
pres.defineSlideMaster({ title: "Demo", background: { color: C.red }, objects: [title(M, 0.45, cw(12), 1.4, 80, C.paper)], slideNumber: slideNumber(C.paper) });

let count = 0;
const name = (kind) => `${kind} ${++count}`;

function text(s, t, x, y, w, h, o = {}) {
  s.addText(t, {
    x, y, w, h, margin: 0, isTextBox: true, fontSize: o.size || 20, color: o.color || C.ink, bold: !!o.bold,
    align: o.align || "left", valign: o.valign || "top", lang: "tr-TR", objectName: name("Metin"),
    ...(o.mono ? { fontFace: MONO } : {}), ...(o.spacing ? { lineSpacingMultiple: o.spacing } : {}),
  });
}
const source = (s, t) => text(s, t, M, 6.95, 11.2, 0.25, { size: 12, color: C.gray });

function line(s, x1, y1, x2, y2, o = {}) {
  s.addShape("line", {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1), flipH: x2 < x1, flipV: y2 < y1,
    objectName: name(o.arrow ? "Ok" : "Çizgi"),
    line: { color: o.color || C.ink, width: o.width || 1.5, dashType: o.dash ? "dash" : "solid", ...(o.arrow ? { endArrowType: "triangle" } : {}) },
  });
}
// Line through 3 or more points, as one freeform
function path(s, points, o = {}) {
  const xs = points.map((p) => p[0]), ys = points.map((p) => p[1]);
  const x = Math.min(...xs), y = Math.min(...ys);
  s.addShape("custGeom", {
    x, y, w: Math.max(...xs) - x, h: Math.max(...ys) - y, objectName: name(o.fill ? "Şekil" : "Ok"),
    points: [...points.map((p, i) => ({ x: p[0] - x, y: p[1] - y, moveTo: i === 0 })), ...(o.close ? [{ close: true }] : [])],
    ...(o.fill ? { fill: { color: o.fill } } : {}),
    ...(o.noLine ? {} : { line: { color: o.color || C.ink, width: o.width || 1.5, ...(o.arrow ? { endArrowType: "triangle" } : {}) } }),
  });
}
function rect(s, x, y, w, h, o = {}) {
  s.addShape(o.shape || "rect", {
    x, y, w, h, objectName: name(o.name || "Kutu"), ...(o.rotate ? { rotate: o.rotate } : {}),
    ...(o.fill ? { fill: { color: o.fill } } : {}),
    ...(o.line ? { line: { color: o.line, width: o.width || 1.5, dashType: o.dash ? "dash" : "solid" } } : {}),
  });
}
// The one way a packet looks, in the whole deck
const PACKET = {
  data: { fill: "ink", text: "paper" }, parity: { fill: "blue", text: "paper" },
  lost: { line: "gray", dash: true, text: "gray" }, recovered: { fill: "red", text: "paper" },
};
function packet(s, x, y, w, h, state, label, o = {}) {
  const p = PACKET[state];
  s.addText(label || "", {
    shape: "rect", x, y, w, h, margin: 0, align: "center", valign: "middle", fontSize: o.size || 18, bold: true, color: C[p.text],
    ...(p.fill ? { fill: { color: C[p.fill] } } : { line: { color: C[p.line], width: 1.5, dashType: "dash" } }),
    ...(o.rotate ? { rotate: o.rotate } : {}), objectName: name("Paket"), lang: "tr-TR",
  });
}
function tick(s, x, y, size, color = C.ink) {
  path(s, [[x, y + size * 0.55], [x + size * 0.36, y + size * 0.9], [x + size, y + size * 0.1]], { color, width: 3 });
}
// Text in fixed-width letters. Each line is a list of [text, state]; lost pieces become empty dashed boxes.
function mono(s, x, y, size, lines, o = {}) {
  const em = (size / 72) * MONO_EM, step = (size / 72) * (o.step || 1.75);
  lines.forEach((runs, i) => {
    let at = 0;
    const out = runs.map(([t, state]) => {
      const from = at;
      at += t.length;
      if (state === "lost")
        s.addShape("rect", { x: x + from * em + 0.015, y: y + i * step + 0.02, w: t.length * em - 0.03, h: (size / 72) * 1.3, objectName: name("Kayıp parça"), line: { color: C.gray, width: 1.25, dashType: "sysDash" } });
      return {
        text: state === "lost" ? "\u00A0".repeat(t.length) : t.replace(/ /g, "\u00A0"),
        options: { color: state === "red" ? C.red : o.color || C.ink, bold: state === "red", ...(state === "wrong" ? { strike: "sngStrike" } : {}) },
      };
    });
    s.addText(out, { x, y: y + i * step, w: at * em + 0.3, h: (size / 72) * 1.4, margin: 0, isTextBox: true, wrap: false, fontFace: MONO, fontSize: size, valign: "middle", objectName: name("Örnek"), lang: "en-US" });
  });
}
function satellite(s, x, y, k = 1) { // centre
  line(s, x - 0.75 * k, y, x + 0.75 * k, y, { width: 1.5 });
  rect(s, x - 0.2 * k, y - 0.26 * k, 0.4 * k, 0.52 * k, { fill: C.ink, name: "Uydu" });
  for (const side of [-1, 1]) for (const i of [0, 1])
    rect(s, x + side * (0.36 + 0.29 * i) * k - (side < 0 ? 0.26 * k : 0), y - 0.19 * k, 0.26 * k, 0.38 * k, { fill: C.paper, line: C.ink, name: "Panel" });
}
function station(s, x, y, dir, k = 1) { // foot; dir: 1 looks right, -1 left
  path(s, [[x - 0.26 * k, y], [x, y - 0.62 * k], [x + 0.26 * k, y]], { close: true, fill: C.ink, noLine: true });
  const a0 = dir > 0 ? 45 : -45, dish = [];
  const cxx = x, cyy = y - 0.72 * k, r = 0.42 * k;
  for (let i = 0; i <= 24; i++) {
    const a = ((a0 + i * 7.5) * Math.PI) / 180;
    dish.push([cxx + r * Math.cos(a), cyy + r * Math.sin(a)]);
  }
  path(s, dish, { close: true, fill: C.ink, noLine: true });
}

// pptxgenjs charts, made to follow the schema: strict readers such as Keynote drop them otherwise
function fixChart(xml) {
  xml = xml.replace(/<c:crossesAt val="autoZero"\/>/g, '<c:crosses val="autoZero"/>').replace('<c:roundedCorners val="1"/>', '<c:roundedCorners val="0"/>');
  // an axis that is named but never declared
  const declared = new Set([...xml.matchAll(/<c:(?:cat|val|ser|date)Ax>\s*<c:axId val="(\d+)"/g)].map((m) => m[1]));
  xml = xml.replace(/<c:axId val="(\d+)"\/>/g, (m, id) => (declared.has(id) ? m : ""));
  // one level of categories; labels at the end of the bar; points before labels
  xml = xml.replace(/<c:multiLvlStrRef>([\s\S]*?)<\/c:multiLvlStrRef>/g, (m, x) => `<c:strRef>${x.replace(/multiLvlStrCache/g, "strCache").replace(/<\/?c:lvl>/g, "")}</c:strRef>`);
  xml = xml.replace(/<c:showLeaderLines val="0"\/>/g, "").replace(/<\/c:txPr>\s*<c:showLegendKey/g, '</c:txPr><c:dLblPos val="outEnd"/><c:showLegendKey');
  return xml.replace(/(<c:invertIfNegative val="0"\/>)(<c:dLbls>[\s\S]*?<\/c:dLbls>)\s*((?:<c:dPt>[\s\S]*?<\/c:dPt>\s*)+)/g, "$1$3$2");
}

// Folder entries in the package make some programs refuse the file, or the chart that owns the workbook
const dropFolders = (zip) => { for (const [f, entry] of Object.entries(zip.files)) if (entry.dir) delete zip.files[f]; };

// The table behind a chart ("Edit Data"), written from the values in the chart itself.
// The one from pptxgenjs is not accepted by Keynote, which then leaves the chart out.
async function workbook(chart) {
  const points = (xml) => [...xml.matchAll(/<c:pt idx="\d+">\s*<c:v>([^<]*)<\/c:v>/g)].map((m) => m[1]);
  const series = chart.match(/<c:ser>[\s\S]*?<\/c:ser>/g).map((x) => ({
    name: points(x.match(/<c:tx>[\s\S]*?<\/c:tx>/)[0])[0], cats: points(x.match(/<c:cat>[\s\S]*?<\/c:cat>/)[0]), values: points(x.match(/<c:val>[\s\S]*?<\/c:val>/)[0]),
  }));
  const rows = [["", ...series.map((x) => x.name)], ...series[0].cats.map((c, i) => [c, ...series.map((x) => Number(x.values[i]))])];
  const cell = (v, r, c) => {
    const ref = `${"ABCDEFG"[c]}${r + 1}`;
    return typeof v === "number" ? `<c r="${ref}"><v>${v}</v></c>` : `<c r="${ref}" t="inlineStr"><is><t>${v}</t></is></c>`;
  };
  const head = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
  const rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships", pack = "http://schemas.openxmlformats.org/package/2006";
  const type = "application/vnd.openxmlformats-officedocument.spreadsheetml", noFolders = { createFolders: false };
  const book = new JSZip();
  book.file("[Content_Types].xml", `${head}<Types xmlns="${pack}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="${type}.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="${type}.worksheet+xml"/></Types>`, noFolders);
  book.file("_rels/.rels", `${head}<Relationships xmlns="${pack}/relationships"><Relationship Id="rId1" Type="${rel}/officeDocument" Target="xl/workbook.xml"/></Relationships>`, noFolders);
  book.file("xl/workbook.xml", `${head}<workbook xmlns="${main}" xmlns:r="${rel}"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>`, noFolders);
  book.file("xl/_rels/workbook.xml.rels", `${head}<Relationships xmlns="${pack}/relationships"><Relationship Id="rId1" Type="${rel}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`, noFolders);
  book.file("xl/worksheets/sheet1.xml", `${head}<worksheet xmlns="${main}"><sheetData>${rows.map((x, i) => `<row r="${i + 1}">${x.map((v, c) => cell(v, i, c)).join("")}</row>`).join("")}</sheetData></worksheet>`, noFolders);
  return book.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
}

async function save(file) {
  await pres.writeFile({ fileName: file });
  // pptxgenjs cannot write theme colours, and writes an axis position that PowerPoint repairs
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  for (const f of Object.keys(zip.files)) {
    if (/^ppt\/theme\/theme\d+\.xml$/.test(f)) {
      const colors = Object.entries(THEME).map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join("");
      const xml = await zip.file(f).async("string");
      zip.file(f, xml.replace(/<a:clrScheme[\s\S]*?<\/a:clrScheme>/, `<a:clrScheme name="CART">${colors}</a:clrScheme>`));
    } else if (/^ppt\/charts\/chart\d+\.xml$/.test(f)) {
      zip.file(f, fixChart(await zip.file(f).async("string")));
    } else if (/^ppt\/embeddings\/.*\.xlsx$/.test(f)) {
      const chart = await zip.file(`ppt/charts/chart${f.match(/(\d+)\.xlsx$/)[1]}.xml`).async("string");
      zip.file(f, await workbook(chart));
    }
  }
  dropFolders(zip);
  fs.writeFileSync(file, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
}
module.exports = { pres, C, HEX, FONT, M, R, cx, cw, text, source, line, path, rect, packet, tick, mono, satellite, station, save };

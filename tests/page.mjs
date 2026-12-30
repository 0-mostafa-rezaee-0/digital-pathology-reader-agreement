// Opens web/index.html in jsdom (a simulated browser without layout), uses it like a visitor and
// prints what the page shows. Usage: node page.mjs path/to/node_modules/jsdom
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const { JSDOM } = createRequire(import.meta.url)(resolve(process.argv[2]));
const web = fileURLToPath(new URL("../web/", import.meta.url));
const dom = new JSDOM(readFileSync(`${web}index.html`, "utf8"), { pretendToBeVisual: true });
if (process.env.WIDTH) {
  Object.defineProperty(dom.window.HTMLElement.prototype, "clientWidth", { get: () => Number(process.env.WIDTH) });
}
globalThis.window = dom.window;
globalThis.document = dom.window.document;
const asked = [];
globalThis.fetch = async (path) => {
  asked.push(path);
  return { ok: true, text: async () => readFileSync(web + path, "utf8") };
};
await import(pathToFileURL(`${web}app.mjs`));

const $ = (id) => document.getElementById(id);
const text = (id) => $(id).textContent.trim();
const settle = async () => {
  for (let i = 0; i < 400; i += 1) {
    await new Promise((r) => { setTimeout(r, 25); });
    if (text("tableText") !== "Working…" && i > 1) return;
  }
  throw new Error("the page never finished");
};
const set = async (id, value, event = "change") => {
  $(id).value = value;
  $(id).dispatchEvent(new dom.window.Event(event));
  await settle();
};
const look = () => ({
  table: text("tableText"), readers: text("readersText"), seat: text("seatText"), single: text("singleText"),
  limits: $("limits").hidden || $("singleSection").hidden ? "" : text("limitsText"),
  problem: $("problem").hidden ? "" : text("problem"), answers: !$("answers").hidden,
  charts: ["readersChart", "seatChart"].map((id) => $(id).querySelectorAll("svg *").length),
  margin: text("marginValue"),
  bad: [...document.querySelectorAll("p, dd, td, svg text, output")].map((e) => e.textContent)
    .filter((t) => /NaN|undefined|Infinity|null|\[object/.test(t)),
  badShapes: [...document.querySelectorAll("svg *")].filter((e) => [...e.attributes]
    .some((a) => /NaN|undefined|Infinity/.test(a.value))).length,
});

const out = {};
await settle();
out.start = look();
let saved = null;
globalThis.Blob = class { constructor([content]) { saved = JSON.parse(content); } };
globalThis.URL = Object.assign(Object.create(URL), { createObjectURL: () => "blob:x", revokeObjectURL: () => {} });
dom.window.HTMLAnchorElement.prototype.click = () => {};
await set("margin", "0.2", "input");
$("save").click();
out.saved = [saved.one_more_reader.margin, saved.one_more_reader.verdict];
await set("margin", "0.05", "input");
await set("cutoff", "");
out.fullScale = look();
await set("seat", "");
out.nobody = look();
await set("seat", "Pathologist 3");
await set("cutoff", "3");
out.other = look();
await set("margin", "0.01", "input");
out.strict = look();
for (const key of ["tils", "experts", "cats", "catsSurface", "voices"]) {
  document.querySelector(`[data-example="${key}"]`).click();
  await settle();
  out[key] = look();
}
document.querySelector('[data-example="tils"]').click();
await settle();
await set("cluster", "");
out.noSlides = look();
const box = $("readerBoxes").querySelector('input[value="unknown1105"]');
box.checked = false;
box.dispatchEvent(new dom.window.Event("change"));
await settle();
out.fewer = look();
document.querySelector('[data-example="voices"]').click();
await settle();
await set("cutoff", "40");
out.voicesCut = look();
await set("seat", "listener 2");
out.listener = look();

const paste = async (value) => {
  $("text").value = value;
  $("useText").click();
  await settle();
  return look();
};
out.names = await paste("case;<b>A</b>;B;AI\n1;low;low;low\n2;1+;low;1+\n3;1+;1+;1+\n4;low;1+;low\n");
out.large = await paste(`case,A,B,C\n${Array.from({ length: 70000 }, (_, i) => `${i},${i % 90},${i % 80},${i % 70}`).join("\n")}`);
out.markup = document.querySelectorAll("main b").length;
out.empty = await paste("");
out.short = await paste("case,A,B\n1,2\n");
out.constant = await paste("case,A,B\n1,2,2\n2,2,2\n3,2,2\n");
document.querySelector('[data-example="her2"]').click();
await settle();
out.back = look();

for (const id of ["share", "shift", "stretch"]) {
  for (const value of [$(id).min, $(id).max]) await set(id, value, "input");
}
out.share = text("shareText");
$("draw").click();
await settle();
$("drawMany").click();
await settle();
out.panels = text("panelText");
out.plans = {};
for (const option of [...$("question").options].map((o) => o.value)) {
  await set("question", option);
  const answers = [text("planText")];
  for (const input of $("planControls").querySelectorAll("input")) {
    for (const value of [input.min, input.max]) {
      input.value = value;
      input.dispatchEvent(new dom.window.Event("input"));
      answers.push(text("planText"));
    }
  }
  out.plans[option] = answers;
}
out.planNote = text("planNote");
out.asked = [...new Set(asked)];
out.end = look();
process.stdout.write(JSON.stringify(out, null, 1));
process.exit(0);

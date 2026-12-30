import * as stats from "./stats.mjs";
import { buildTable, guessRoles, looksLikeReader, parseCells } from "./table.mjs";
import { installTooltip, planeChart, rowsChart, sharesChart, stackChart, ticks } from "./charts.mjs";

const $ = (id) => document.getElementById(id);
const REPS = 1000;
const MAX_WORK = 600_000; // cases x readers x readers; about six seconds on a laptop

const EXAMPLES = {
  her2: {
    button: "HER2, 15 pathologists", file: "her2_gastric.csv", seat: "Pathologist 10",
    kind: "categories", cutoff: "2",
    text: "460 stomach cancers, scored 0 to 3 by 15 pathologists. A score of 2 or more can lead to "
      + "a drug or to a second test. There is no algorithm here. A real pathologist sits in its "
      + "seat, so you can see how a person does on the test. Try others.",
  },
  tils: {
    button: "Lymphocytes, 5 readers", file: "til_readers.csv", seat: "pathologist3254",
    kind: "numbers", cutoff: "",
    text: "564 regions from 64 breast cancer slides. Each reader estimated how much of the tissue "
      + "around the tumor is filled with immune cells, from 0 to 100%. One reader sits in the "
      + "algorithm's seat.",
  },
  experts: {
    button: "Lymphocytes, 6 experts", file: "til_experts.csv", seat: "expert2240",
    kind: "numbers", cutoff: "",
    text: "63 regions that six experts scored, many of them chosen because other readers had "
      + "disagreed. One expert sits in the algorithm's seat.",
  },
  cats: {
    button: "Real algorithm (cat slides)", file: "cat_lamina_propria.csv", seat: "algorithm",
    kind: "numbers", cutoff: "",
    text: "One small region on each of 105 slides of cat intestine, not from people. 11 veterinary "
      + "pathologists and a published model marked the lymphocytes they saw in the lamina propria. "
      + "The table holds the number of marks.",
  },
  catsSurface: {
    button: "The same, surface layer", file: "cat_epithelium.csv", seat: "algorithm",
    kind: "numbers", cutoff: "",
    text: "The same 105 regions of cat intestine, the same pathologists and the same model. Here "
      + "they marked lymphocytes in the epithelium, the thin surface layer.",
  },
  voices: {
    button: "Voices (simulated)", file: "voices_simulated.csv", seat: "algorithm",
    kind: "numbers", cutoff: "",
    text: "Simulated. 60 voices rated for breathiness from 0 to 100 by 8 listeners and a program. "
      + "The program ranks voices very well but uses only the middle of the scale.",
  },
};

const state = { rows: null, roles: {}, result: null, table: null, margins: {} };

// ---------- words and numbers ----------

const least = (list) => list.reduce((a, b) => Math.min(a, b), Infinity);
const most = (list) => list.reduce((a, b) => Math.max(a, b), -Infinity);
const pct = (v, digits = 0) => (Number.isFinite(v) ? `${(100 * v).toFixed(digits)}%` : "not defined");
const num = (v, digits = 2) => (Number.isFinite(v)
  ? v.toFixed(digits).replace(/^-(0(\.0+)?)$/, "$1").replace("-", "−") : "not defined");
const range = (ci, show) => (ci && ci.every(Number.isFinite) ? `${show(ci[0])} to ${show(ci[1])}` : "no interval");

function tiles(box, items) {
  box.replaceChildren(...items.map(([name, value, note]) => {
    const [div, dt, dd, small] = ["div", "dt", "dd", "small"].map((t) => document.createElement(t));
    dt.textContent = name;
    dd.textContent = value;
    small.textContent = note;
    dd.append(small);
    div.append(dt, dd);
    return div;
  }));
}

function fillTable(table, header, rows) {
  const line = (cells, tag) => {
    const tr = document.createElement("tr");
    cells.forEach((c) => {
      const cell = document.createElement(tag);
      cell.textContent = c;
      tr.append(cell);
    });
    return tr;
  };
  const [head, body] = [document.createElement("thead"), document.createElement("tbody")];
  head.append(line(header, "th"));
  body.append(...rows.map((r) => line(r, "td")));
  table.replaceChildren(head, body);
}

function options(select, items, chosen) {
  select.replaceChildren(...items.map(([value, text]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = text;
    return option;
  }));
  if (items.some(([value]) => value === chosen)) select.value = chosen;
}

// ---------- 1. the table ----------

function setTable(text, { seat, kind, cutoff } = {}) {
  const rows = parseCells(text);
  const roles = guessRoles(rows[0] ?? []);
  const table = buildTable(rows, roles); // stops here with a message if the table is not usable
  state.rows = rows;
  state.roles = roles;
  state.margins = {};
  const header = rows[0].filter((h) => h !== roles.case && h !== roles.cluster);
  options($("seat"), [["", "Nobody: readers only"], ...header.map((h) => [h, h])], seat ?? roles.algorithm ?? "");
  options($("cluster"), [["", "None: every case stands alone"],
    ...rows[0].filter((h) => h !== roles.case).map((h) => [h, h])], roles.cluster ?? "");
  $("readerBoxes").replaceChildren(...header.filter((h) => h !== roles.algorithm).map((h) => {
    const [label, box] = [document.createElement("label"), document.createElement("input")];
    Object.assign(box, { type: "checkbox", value: h, checked: looksLikeReader(h) });
    box.addEventListener("change", update);
    label.append(box, h);
    return label;
  }));
  $("kind").value = kind ?? stats.guessKind(table);
  cutoffChoices(table, cutoff);
  return update();
}

function cutoffChoices(table, chosen = "") {
  const values = stats.scoreValues(table);
  let items;
  if ($("kind").value === "categories") {
    items = values.slice(1).map((v) => {
      const name = table.labels ? table.labels[v] : String(v);
      return [String(v), `yes or no: is it ${name} or higher?`];
    });
  } else {
    items = ticks(values[0], values[values.length - 1], 8)
      .filter((t) => t >= values[0] && t < values[values.length - 1])
      .map((t) => [String(t), `yes or no: is it above ${t}?`]);
  }
  options($("cutoff"), [["", "the full scale"], ...items], chosen);
}

/** Read the controls, run the analysis, and draw. */
function currentTable() {
  const seat = $("seat").value;
  const cluster = $("cluster").value;
  const readers = [...$("readerBoxes").querySelectorAll("input:checked")].map((b) => b.value);
  const roles = {
    case: state.roles.case, cluster: cluster || undefined, algorithm: seat || undefined, readers,
  };
  if (cluster && cluster === seat) throw new Error("One column cannot be both the slide and the candidate.");
  return buildTable(state.rows, roles);
}

function chosenCutoff() {
  const raw = $("cutoff").value;
  if (raw === "") return null;
  // "Above t" means larger than t. The analysis asks for "at least", so step a hair above.
  const t = Number(raw);
  return $("kind").value === "categories" ? t : t + Math.max(1e-9, Math.abs(t) * 1e-12);
}

function problem(message) {
  $("problem").hidden = !message;
  $("problem").textContent = message ?? "";
  $("answers").hidden = Boolean(message);
}

let ticket = 0;
async function update() {
  const mine = (ticket += 1);
  $("tableText").textContent = "Working…";
  await new Promise((resolve) => { setTimeout(resolve, 20); }); // let the page draw first
  if (mine !== ticket) return;
  try {
    const table = currentTable();
    const cutoff = chosenCutoff();
    const readers = table.readers.length;
    if (table.ratings.length * readers ** 2 > MAX_WORK) {
      throw new Error(`This table is too large for the page. With ${readers} readers it can take ${Math.floor(MAX_WORK / readers ** 2).toLocaleString("en-US")} cases. The Python package takes more.`);
    }
    const result = stats.analyze(table, { kind: $("kind").value, cutoff, reps: REPS });
    Object.assign(state, { table, result });
    problem(null);
    marginControl();
    draw();
  } catch (error) {
    $("tableText").textContent = "";
    problem(error.message);
  }
}

const usesPoints = () => state.result.kind === "numbers" && $("cutoff").value === "";

function marginControl() {
  const slider = $("margin");
  const key = usesPoints() ? "points" : "share";
  const start = state.result.one_more_reader?.margin ?? state.result.readers_as_candidates?.[0].margin ?? 0.05;
  if (key === "points") {
    const step = 10 ** Math.floor(Math.log10(start * 2)) / 2;
    Object.assign(slider, { min: step, max: Math.ceil((start * 5) / step) * step, step });
    slider.value = state.margins[key] ?? Math.round(start / step) * step;
  } else {
    Object.assign(slider, { min: 0.01, max: 0.2, step: 0.01 });
    slider.value = state.margins[key] ?? 0.05;
  }
  $("marginLabel").textContent = "Margin: extra disagreement I would accept, ";
}

const margin = () => Number($("margin").value);
const showIndex = (v) => (usesPoints() ? num(v, 1) : num(100 * v, 1));

function draw() {
  const { result, table } = state;
  const missing = result.missing ? `, ${result.missing} scores missing` : "";
  const slides = result.n_clusters < result.n_cases ? ` from ${result.n_clusters} slides or patients` : "";
  const { algorithm, cluster } = state.roles;
  const unused = table.ignored.filter((h) => h !== algorithm && h !== cluster);
  const skipped = unused.length ? ` Not used: ${unused.join(", ")}.` : "";
  const few = result.n_clusters < 30 ? ` Fewer than 30 ${slides ? "slides or patients" : "cases"}: read every interval as rough.` : "";
  $("tableText").textContent = `${result.n_cases} cases${slides}, ${result.n_readers} readers${missing}.${skipped}${few}`;
  drawReaders(result, table);
  drawSeat();
  drawSingle(result, table);
  drawPlan();
}

// ---------- 2. readers with each other ----------

const labelOf = (value) => (state.table.labels ? state.table.labels[value] : String(value));

function drawReaders(result, table) {
  const { categories, cutoff, numbers } = result;
  const values = stats.scoreValues(table);
  const legend = $("readersLegend");
  legend.replaceChildren();
  const cutName = $("cutoff").value === "" ? "" : result.kind === "categories"
    ? `${labelOf(result.cutoff.cutoff)} or higher` : `above ${$("cutoff").value}`;

  if (cutoff) {
    $("readersText").textContent = `Two readers land on the same side of the cut-off for ${pct(cutoff.percent_agreement.value)} of cases.`;
    tiles($("readersTiles"), [
      ["Fleiss' kappa", num(cutoff.fleiss_kappa.value), range(cutoff.fleiss_kappa.ci, num)],
      ["Agreement on “yes”", pct(cutoff.positive_agreement.value), range(cutoff.positive_agreement.ci, pct)],
      ["Agreement on “no”", pct(cutoff.negative_agreement.value), range(cutoff.negative_agreement.ci, pct)],
    ]);
  } else if (categories) {
    $("readersText").textContent = `Two readers give a case the same score ${pct(categories.percent_agreement.value)} of the time.`;
    tiles($("readersTiles"), [
      ["Fleiss' kappa", num(categories.fleiss_kappa.value), range(categories.fleiss_kappa.ci, num)],
      ["Weighted kappa, mean of pairs", num(categories.mean_pairwise_weighted_kappa.value),
        range(categories.mean_pairwise_weighted_kappa.ci, num)],
      ["All readers agree", categories.all_agree === null ? "not defined" : pct(categories.all_agree), "of fully scored cases"],
    ]);
  } else if (numbers) {
    const icc = numbers.icc["ICC(2,1)"];
    const rank = numbers.icc["ICC(3,1)"];
    $("readersText").textContent = `Two readers usually differ by less than ${num(numbers.reader_gap.value, 0)} points (95% limit).`;
    tiles($("readersTiles"), [
      ["ICC(2,1), same number", num(icc.value), range(icc.ci_resampled, num)],
      ["ICC(3,1), same ranking", num(rank.value), range(rank.ci_resampled, num)],
      ["95% limit of the gap", `${num(numbers.reader_gap.value, 0)} points`, range(numbers.reader_gap.ci, (v) => num(v, 0))],
    ]);
  } else {
    $("readersText").textContent = "Too few cases were scored by every reader.";
    tiles($("readersTiles"), []);
  }

  if (categories && values.length <= 6) {
    const shade = (c) => `r${values.length === 1 ? 0 : Math.round((c * 5) / (values.length - 1))}`;
    $("readersCaption").textContent = "How each reader used the scale";
    sharesChart($("readersChart"), table.readers, categories.category_share, result.labels, shade,
      "Share of cases in each category, one bar per reader");
    legend.append(...result.labels.map((name, c) => {
      const [span, i] = [document.createElement("span"), document.createElement("i")];
      i.className = shade(c);
      span.append(i, name);
      return span;
    }));
  } else {
    const yes = Boolean(cutoff);
    $("readersCaption").textContent = yes ? `Share of cases each reader calls ${cutName}` : "Mean score of each reader";
    const known = table.ratings[0].map((_, j) => table.ratings.map((r) => r[j]).filter((v) => !Number.isNaN(v)));
    const mean = known.map((list) => list.reduce((a, b) => a + b, 0) / list.length);
    const shown = yes ? cutoff.positive_share_per_reader : mean;
    rowsChart($("readersChart"), table.readers.map((name, j) => ({
      name, value: shown[j], tip: `${name}: ${yes ? pct(shown[j]) : num(shown[j], 1)}`,
    })), {
      low: yes ? 0 : Math.min(0, values[0]), high: yes ? 1 : most(shown) * 1.15,
      format: yes ? (v) => pct(v) : (v) => num(v, 0), label: $("readersCaption").textContent,
    });
  }

  const rows = [];
  const add = (name, entry, show) => rows.push([name, show(entry.value), range(entry.ci_resampled ?? entry.ci, show)]);
  if (cutoff) {
    add("Percent agreement of two readers", cutoff.percent_agreement, (v) => pct(v, 1));
    add("Fleiss' kappa", cutoff.fleiss_kappa, num);
    add("Gwet's AC1", cutoff.gwet_ac1, num);
    add("Agreement on “yes”", cutoff.positive_agreement, (v) => pct(v, 1));
    add("Agreement on “no”", cutoff.negative_agreement, (v) => pct(v, 1));
  }
  if (categories) {
    add("Percent agreement, full scale", categories.percent_agreement, (v) => pct(v, 1));
    add("Fleiss' kappa, full scale", categories.fleiss_kappa, num);
    add("Gwet's AC1, full scale", categories.gwet_ac1, num);
    add("Cohen's kappa, mean of pairs", categories.mean_pairwise_kappa, num);
    add("Weighted kappa, mean of pairs", categories.mean_pairwise_weighted_kappa, num);
  }
  if (numbers) {
    for (const form of stats.ICC_FORMS) add(form, numbers.icc[form], num);
    add("95% limit of the gap between two readers", numbers.reader_gap, (v) => num(v, 1));
  }
  fillTable($("agreementTable"), ["Measure", "Value", "95% interval"], rows);
  $("agreementNote").textContent = [
    cutoff ? `The first lines ask one question: is the score ${cutName}?` : "",
    numbers ? `ICC uses the ${numbers.n} cases that every reader scored${categories ? ", and treats the categories as numbers" : ""}. Forms with 1 describe one reader; forms with k describe the average of all readers.` : "",
    `Intervals come from drawing whole ${result.n_clusters < result.n_cases ? "slides or patients" : "cases"} again ${REPS} times. They describe these readers. Other readers could give other values.`,
  ].filter(Boolean).join(" ");
}

// ---------- 3. one more reader ----------

function drawSeat() {
  const { result, table } = state;
  const m = margin();
  const points = usesPoints();
  $("marginValue").textContent = points ? `${num(m, m < 1 ? 2 : 1)} points` : `${num(100 * m, 0)} percentage point${Math.round(100 * m) === 1 ? "" : "s"}`;
  const others = result.readers_as_candidates ?? [];
  const seat = result.one_more_reader;
  const name = $("seat").value;
  const settled = ["within margin", "worse than margin", "not settled"];
  const judged = others.filter((r) => settled.includes(stats.verdict(r, m)));
  const pass = judged.filter((r) => stats.verdict(r, m) === "within margin").length;
  const crowd = judged.length ? ` Of the ${judged.length} other readers, ${pass} would pass the same test.` : "";
  $("seatFigure").hidden = !(others.length || seat);
  if (seat) {
    const found = stats.verdict(seat, m);
    const rate = (v) => (points ? `${num(-v, 1)} points apart` : pct(v));
    $("seatText").textContent = {
      "within margin": `Result for ${name}: passes. The whole interval is better than the margin.`,
      "worse than margin": `Result for ${name}: does not pass. The whole interval is worse than the margin.`,
      "not settled": `Result for ${name}: not settled. The interval crosses the margin.`,
      "too few readers": `No result for ${name}: at least three readers are needed beside the candidate.`,
      "too few cases": `No result for ${name}: fewer than 10 cases, slides or patients.`,
      "no variation": `No result for ${name}: every case gives the same picture, so chance cannot be judged.`,
      "too little overlap": `No result for ${name}: too few cases were scored by the candidate and by two readers.`,
    }[found] + crowd;
    tiles($("seatTiles"), seat.index === null ? [] : [
      ["Candidate with a reader", rate(seat.algorithm_reader), points ? "mean gap" : "of cases agree"],
      ["Reader with a reader", rate(seat.reader_reader), points ? "mean gap" : "of cases agree"],
      ["Index", showIndex(seat.index), `${range(seat.ci_readers ?? seat.ci_cases, showIndex)}, ${points ? "points" : "percentage points"}`],
    ]);
  } else {
    $("seatText").textContent = judged.length
      ? `Nobody sits in the algorithm's seat. ${pass} of ${judged.length} readers would pass the test against the rest.`
      : "Nobody sits in the algorithm's seat, and there are too few readers or cases to test the readers.";
    tiles($("seatTiles"), []);
  }
  const rows = [...(seat ? [{ name, strong: true, r: seat }] : []),
    ...others.map((r, j) => ({ name: table.readers[j], r })).sort((a, b) => b.r.index - a.r.index)]
    .filter(({ r }) => r.index !== null)
    .map(({ name: who, strong, r }) => ({
      name: who, strong, value: r.index, narrow: r.ci_cases, wide: r.ci_readers,
      tip: `${who}: ${showIndex(r.index)}. These readers: ${range(r.ci_cases, showIndex)}. Other readers too: ${range(r.ci_readers, showIndex)}. ${stats.verdict(r, m)}.`,
    }));
  if (rows.length) {
    const all = rows.flatMap((r) => [r.value, ...r.narrow]).concat(-m, m);
    const low = least(all);
    const high = most(all);
    const pad = (high - low) * 0.35;
    $("seatCaption").textContent = points ? "Index, in points of the score" : "Index, in percentage points of agreement";
    rowsChart($("seatChart"), rows, {
      low: low - pad, high: high + pad, zero: 0, margin: -m, label: $("seatCaption").textContent,
      format: points ? (v) => num(v, 0) : (v) => num(100 * v, 0),
    });
  }
  fillTable($("seatTable"), ["Candidate", "Index", "These readers only", "Other readers too", "Result"],
    [...(seat ? [[name, seat]] : []), ...others.map((r, j) => [table.readers[j], r])].map(([who, r]) => [
      who, r.index === null ? "none" : showIndex(r.index), range(r.ci_cases, showIndex), range(r.ci_readers, showIndex), stats.verdict(r, m)]));
}

// ---------- 4. one reader at a time ----------

function drawSingle(result, table) {
  const rows = (result.algorithm_vs_each_reader ?? []).filter((r) => r.concordance);
  $("singleSection").hidden = !rows.length;
  if (!rows.length) return;
  const categories = result.kind === "categories";
  const pick = (r) => (categories ? { value: r.weighted_kappa.kappa, ci: r.weighted_kappa.ci } : r.concordance);
  const usable = rows.filter((r) => Number.isFinite(pick(r).value));
  const sorted = usable.map((r) => pick(r).value).sort((a, b) => a - b);
  const what = categories ? "weighted kappa" : "concordance";
  const lead = `Call one reader the truth, and the ${what} of ${$("seat").value} is `;
  $("singleText").textContent = sorted.length
    ? `${lead}${num(sorted[0])} to ${num(sorted[sorted.length - 1])}, depending on which reader you pick.` : "";
  $("singleCaption").textContent = categories
    ? "Weighted kappa with each reader, on the full scale" : "Concordance with each reader (1 is perfect)";
  rowsChart($("singleChart"), usable.map((r) => {
    const { value, ci } = pick(r);
    const extra = categories ? ` Same score on ${pct(r.agreement.value)} of ${r.n} cases.`
      : ` Correlation ${num(r.pearson.value)}, mean difference ${num(r.limits.bias, 1)}, ${r.n} cases.`;
    return { name: r.reader, value, wide: ci, tip: `${r.reader}: ${num(value)} (${range(ci, num)}).${extra}` };
  }), { low: Math.min(0, ...sorted), high: 1, format: (v) => num(v, 1), label: $("singleCaption").textContent });
  $("limits").hidden = categories;
  if (!categories) {
    options($("partner"), usable.map((r) => [r.reader, r.reader]), $("partner").value);
    drawLimits(result, table);
  }
}

function drawLimits(result, table) {
  const row = result.algorithm_vs_each_reader.find((r) => r.reader === $("partner").value);
  const j = table.readers.indexOf(row.reader);
  const points = table.ratings.map((r, i) => ({ a: table.algorithm[i], b: r[j], i }))
    .filter(({ a, b }) => !Number.isNaN(a) && !Number.isNaN(b))
    .map(({ a, b, i }) => ({ x: (a + b) / 2, y: a - b, tip: `${table.cases[i]}: ${a} and ${b}` }));
  const { bias, lower, upper } = row.limits;
  const xs = points.map((p) => p.x);
  const ys = points.map((p) => p.y).concat(lower, upper, 0);
  const x = [least(xs), most(xs)];
  const pad = (most(ys) - least(ys)) * 0.06;
  const flat = (v, name, kind) => ({ class: kind, name, points: [[x[0], v], [x[1], v]] });
  planeChart($("limitsChart"), {
    points: points.map((p) => ({ ...p, r: 4 })), xRange: x, yRange: [least(ys) - pad, most(ys) + pad],
    xName: "mean of the two scores", yName: `${$("seat").value} minus ${row.reader}`,
    lines: [flat(0, "", "axis"), flat(bias, "mean", "line s0"), flat(lower, "lower limit", "margin"), flat(upper, "upper limit", "margin")],
    label: `Difference between ${$("seat").value} and ${row.reader} against their mean`,
  });
  $("limitsText").textContent = `${$("seat").value} scores ${num(Math.abs(bias), 1)} points ${bias >= 0 ? "higher" : "lower"} on average. `
    + `About 95% of differences lie between ${num(lower, 0)} and ${num(upper, 0)}. The correlation is ${num(row.pearson.value)}.`;
}

// ---------- 5. traps ----------

/** Expected table of two readers who are each right 90% of the time, independently. */
function prevalenceKappa(share) {
  const [right, wrong] = [0.9, 0.1];
  const both = share * right ** 2 + (1 - share) * wrong ** 2;
  const neither = share * wrong ** 2 + (1 - share) * right ** 2;
  const split = right * wrong;
  const found = stats.cohenKappa([[neither, split], [split, both]].map((r) => r.map((v) => v * 1000)));
  return { kappa: found.kappa, agreement: both + neither };
}

function drawShare() {
  const share = Number($("share").value) / 100;
  $("shareValue").textContent = pct(share);
  const line = Array.from({ length: 50 }, (_, i) => [i + 1, prevalenceKappa((i + 1) / 100).kappa]);
  const { kappa, agreement } = prevalenceKappa(share);
  planeChart($("shareChart"), {
    points: [{ x: share * 100, y: kappa, class: "s1", r: 7, tip: `Kappa ${num(kappa)}` }],
    lines: [{ class: "margin", name: "agreement", points: [[1, agreement], [50, agreement]] },
      { class: "line s1", name: "kappa", nameAt: 24, points: line }],
    xRange: [0, 50], yRange: [0, 1], xName: "positive cases (%)", yName: "agreement and kappa",
    label: "Kappa falls as positive cases become rare",
  });
  $("shareText").textContent = `At ${pct(share)} positive: agreement ${pct(agreement)}, kappa ${num(kappa)}.`;
}

const pairs40 = (() => {
  const next = stats.uniformStream(40);
  const bell = () => stats.normalQuantile(Math.min(0.999, Math.max(0.001, next())));
  return Array.from({ length: 40 }, () => {
    const reader = 10 + 80 * next();
    return [reader, reader + 5 * bell()];
  });
})();

function drawScale() {
  const [shift, stretch] = [Number($("shift").value), Number($("stretch").value)];
  $("shiftValue").textContent = num(shift, 0);
  $("stretchValue").textContent = `× ${num(stretch)}`;
  const reader = pairs40.map(([r]) => r);
  const program = pairs40.map(([, p]) => 50 + stretch * (p - 50) + shift);
  const table = { readers: ["reader"], ratings: reader.map((r) => [r]), algorithm: program, clusters: reader.map((_, i) => i), labels: null };
  const found = stats.singleReader(table);
  const icc = stats.icc(reader.map((r, i) => [r, program[i]]));
  planeChart($("scaleChart"), {
    points: reader.map((r, i) => ({ x: r, y: program[i], tip: `Reader ${num(r, 0)}, program ${num(program[i], 0)}` })),
    lines: [{ class: "margin", name: "perfect agreement", points: [[0, 0], [100, 100]] }],
    xRange: [0, 100], yRange: [-30, 140], xName: "reader", yName: "program", label: "Program against reader, simulated",
  });
  tiles($("scaleTiles"), [
    ["Correlation", num(found.pearson), "does not notice"],
    ["ICC(3,1), same ranking", num(icc["ICC(3,1)"].value), "forgives a shift"],
    ["ICC(2,1), same number", num(icc["ICC(2,1)"].value), "notices both"],
    ["Mean difference", `${num(found.bias, 1)} points`, "the shift itself"],
  ]);
}

const lottery = { table: null, seen: [] };

async function drawPanels(times) {
  if (!lottery.table) {
    const text = await (await fetch(`examples/${EXAMPLES.her2.file}`)).text();
    lottery.table = buildTable(parseCells(text), { case: "case", algorithm: "Pathologist 10" });
  }
  const { ratings, algorithm, readers } = lottery.table;
  const side = (v) => v >= 2;
  let panel;
  for (let t = 0; t < times; t += 1) {
    const order = readers.map((_, j) => [Math.random(), j]).sort((a, b) => a[0] - b[0]);
    panel = order.slice(0, 3).map(([, j]) => j).sort((a, b) => a - b);
    let [mine, theirs] = [0, 0];
    ratings.forEach((row, i) => {
      const votes = panel.map((j) => side(row[j]));
      mine += votes.filter((v) => v === side(algorithm[i])).length / 3;
      theirs += (Number(votes[0] === votes[1]) + Number(votes[0] === votes[2]) + Number(votes[1] === votes[2])) / 3;
    });
    lottery.seen.push((mine - theirs) / ratings.length);
  }
  stackChart($("panelChart"), lottery.seen, {
    low: -0.4, high: 0.2, margin: 0.05, format: (v) => num(100 * v, 0), label: "Index for each panel of three readers",
  });
  if (!panel) return; // only redrawn, for a new window size
  const last = lottery.seen[lottery.seen.length - 1];
  const above = lottery.seen.filter((v) => v > -0.05).length;
  $("panelText").textContent = `Last panel: pathologists ${panel.map((j) => readers[j].replace("Pathologist ", "")).join(", ")}, index ${num(100 * last, 1)}. `
    + `Better than −5 with ${above} of ${lottery.seen.length} panels.`;
}

// ---------- 6. planner ----------

const slider = (id, name, min, max, step, value, show) => ({ id, name, min, max, step, value, show });
const PLANS = {
  proportion: {
    name: "measure how often two readers agree",
    controls: [slider("p", "Expected agreement", 0.5, 0.99, 0.01, 0.85, pct),
      slider("h", "Interval: plus or minus", 0.02, 0.15, 0.005, 0.05, (v) => pct(v, 1))],
    run: (v) => stats.casesForProportion(v.p, v.h),
    note: "Wilson interval for one pair of readers.",
  },
  kappa: {
    name: "measure kappa between two readers",
    controls: [slider("k", "Expected kappa", 0.2, 0.95, 0.05, 0.6, num),
      slider("p", "Positive cases", 0.02, 0.5, 0.01, 0.3, pct),
      slider("h", "Interval: plus or minus", 0.05, 0.3, 0.01, 0.1, num)],
    run: (v) => stats.casesForKappa(v.k, v.p, v.h),
    note: "Large-sample formula for yes or no scores. Rare positives raise the number quickly.",
  },
  icc: {
    name: "measure an ICC",
    controls: [slider("r", "Expected ICC", 0.3, 0.97, 0.01, 0.7, num),
      slider("n", "Readers", 2, 12, 1, 4, String), slider("h", "Interval: plus or minus", 0.03, 0.2, 0.01, 0.1, num)],
    run: (v) => stats.casesForIcc(v.r, v.n, v.h),
    note: "Bonett's formula for a one-way ICC. It does not cover uncertainty about which readers were asked.",
  },
  limits: {
    name: "measure limits of agreement",
    controls: [slider("h", "Interval around each limit, in SDs of the differences", 0.1, 0.8, 0.01, 0.3, num)],
    run: (v) => stats.casesForLimits(v.h),
    note: "For two methods and one score per case.",
  },
  reader: {
    name: "test whether an algorithm is one more reader",
    controls: [slider("m", "Margin", 0.02, 0.25, 0.01, 0.1, pct),
      slider("i", "True index of the algorithm", -0.1, 0.1, 0.01, 0, (v) => num(100 * v, 0)),
      slider("s", "Spread between cases (SD)", 0.05, 0.6, 0.01, 0.2, num),
      slider("r", "Uncertainty from the readers (SE)", 0, 0.16, 0.005, 0.03, (v) => num(v, 3))],
    run: (v) => stats.casesForOneMoreReader({ sdPerCase: v.s, margin: v.m, trueIndex: v.i, seReaders: v.r }),
    note: "For 80% power. More cases never shrink the part that comes from the readers. Only more readers do.",
  },
};
const planValues = {};

function buildPlan() {
  const key = $("question").value;
  planValues[key] ??= Object.fromEntries(PLANS[key].controls.map((c) => [c.id, c.value]));
  $("planControls").replaceChildren(...PLANS[key].controls.map((c) => {
    const [label, out, input] = ["label", "output", "input"].map((t) => document.createElement(t));
    const id = `plan-${c.id}`;
    label.htmlFor = id;
    Object.assign(input, { id, type: "range", min: c.min, max: c.max, step: c.step, value: planValues[key][c.id] });
    out.textContent = c.show(planValues[key][c.id]);
    input.addEventListener("input", () => {
      planValues[key][c.id] = Number(input.value);
      out.textContent = c.show(Number(input.value));
      answerPlan();
    });
    label.append(`${c.name} `, out, input);
    return label;
  }));
  answerPlan();
}

function answerPlan() {
  const key = $("question").value;
  let text;
  try {
    const n = PLANS[key].run(planValues[key]);
    text = n === null ? "No number of cases is enough. Ask more readers, or accept a wider margin."
      : `${n.toLocaleString("en-US")} cases${n < 30 ? " by the formula, which is unreliable below about 30" : ""}`;
  } catch (error) {
    text = error.message;
  }
  $("planText").textContent = text;
}

function drawPlan() {
  const key = $("question").value;
  const found = state.result?.one_more_reader;
  let note = PLANS[key].note;
  if (key === "reader" && found?.planning && found.kind !== "gap") {
    note += ` For the table and seat above, the spread is ${num(found.planning.sd_per_case)} and the part from its ${found.n_readers} readers is ${num(found.planning.se_readers, 3)}. From a small pilot, both are rough.`;
  }
  note += " If several regions come from one slide, more are needed.";
  $("planNote").textContent = note;
}

// ---------- wiring ----------

async function loadExample(key) {
  const example = EXAMPLES[key];
  document.querySelectorAll("[data-example]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.example === key)));
  $("exampleText").textContent = example.text;
  try {
    const answer = await fetch(`examples/${example.file}`);
    if (!answer.ok) throw new Error(`status ${answer.status}`);
    const text = await answer.text();
    $("text").value = text;
    await setTable(text, example);
  } catch (error) {
    problem(`The example could not be loaded (${error.message}). Paste a table instead.`);
  }
}

async function useOwn() {
  document.querySelectorAll("[data-example]").forEach((b) => b.setAttribute("aria-pressed", "false"));
  $("exampleText").textContent = "Your own table. It stays in this browser.";
  try {
    await setTable($("text").value);
  } catch (error) {
    $("tableText").textContent = "";
    problem(error.message);
  }
}

$("examples").append(...Object.entries(EXAMPLES).map(([key, { button }]) => {
  const b = document.createElement("button");
  b.type = "button";
  b.dataset.example = key;
  b.textContent = button;
  b.addEventListener("click", () => loadExample(key));
  return b;
}));
$("useText").addEventListener("click", useOwn);
$("file").addEventListener("change", async () => {
  const [file] = $("file").files;
  if (!file) return;
  $("text").value = await file.text();
  useOwn();
});
for (const id of ["seat", "cluster", "cutoff"]) $(id).addEventListener("change", update);
$("kind").addEventListener("change", () => {
  try { cutoffChoices(currentTable()); } catch { /* update() shows the message */ }
  update();
});
$("margin").addEventListener("input", () => {
  if (!state.result) return;
  state.margins[usesPoints() ? "points" : "share"] = margin();
  drawSeat();
});
$("partner").addEventListener("change", () => drawLimits(state.result, state.table));
$("share").addEventListener("input", drawShare);
$("shift").addEventListener("input", drawScale);
$("stretch").addEventListener("input", drawScale);
$("draw").addEventListener("click", () => drawPanels(1));
$("drawMany").addEventListener("click", () => drawPanels(100));
options($("question"), Object.entries(PLANS).map(([key, plan]) => [key, plan.name]), "reader");
$("question").addEventListener("change", () => { buildPlan(); drawPlan(); });
$("save").addEventListener("click", () => {
  const m = margin();
  const now = (r) => ({ ...r, margin: m, verdict: stats.verdict(r, m) }); // the margin may have moved
  const { one_more_reader: seat, readers_as_candidates: others } = state.result;
  const full = { ...state.result, ...(seat && { one_more_reader: now(seat) }), ...(others && { readers_as_candidates: others.map(now) }) };
  const text = JSON.stringify(full, (_, v) => (Number.isNaN(v) ? null : v), 2);
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  link.download = "reader-agreement.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});
let resizing;
window.addEventListener("resize", () => {
  clearTimeout(resizing);
  resizing = setTimeout(() => {
    if (state.result) draw();
    drawShare();
    drawScale();
    if (lottery.seen.length) drawPanels(0);
  }, 200);
});

installTooltip($("tip"));
drawShare();
drawScale();
buildPlan();
drawPlan();
loadExample("her2");

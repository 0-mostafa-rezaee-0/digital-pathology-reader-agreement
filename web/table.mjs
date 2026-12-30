// Reads a pasted or uploaded table. Nothing leaves the browser.

import { relabel } from "./stats.mjs";

const CASE = /^(case|case[ _-]?id|id|item|region|roi|no\.?)$/i;
const CLUSTER = /^(slide|patient|cluster|group|wsi)([ _-]?id)?$/i;
const ALGORITHM = /^(algorithm|algo|ai|model|software|computer)([ _-].*)?$/i;
const NOT_A_READER = /^(age|sex|gender|date|time|notes?|comments?|batch|site|diagnosis)$/i;
const NUMBER = /^[+-]?(\d+([.,]\d+)?|[.,]\d+)(e[+-]?\d+)?$/i;
const MISSING = new Set(["", "na", "n/a", "nan", "null", "none", "."]);

export const isMissing = (text) => MISSING.has(text.toLowerCase());

/** Split delimited text into cells. Handles quotes, and commas, semicolons or tabs. */
export function parseCells(text) {
  const clean = text.replace(/^\ufeff/, "");
  const first = clean.split(/\r?\n/, 1)[0];
  const separator = [",", ";", "\t"].reduce(
    (best, c) => (first.split(c).length > first.split(best).length ? c : best));
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let i = 0; i < clean.length; i += 1) {
    const c = clean[i];
    if (quoted) {
      if (c === '"' && clean[i + 1] === '"') { cell += '"'; i += 1; }
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"' && cell === "") quoted = true;
    else if (c === separator) { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && clean[i + 1] === "\n") i += 1;
      row.push(cell); rows.push(row); row = []; cell = "";
    } else cell += c;
  }
  if (quoted) throw new Error("A quotation mark is opened and never closed.");
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows.map((r) => r.map((v) => v.trim())).filter((r) => r.some((v) => v !== ""));
}

/** First guess at what each column is: case, cluster, algorithm or reader. */
export function guessRoles(header) {
  const roles = {};
  const taken = new Set();
  for (const [role, pattern] of [["case", CASE], ["cluster", CLUSTER], ["algorithm", ALGORITHM]]) {
    const found = header.find((h) => pattern.test(h) && !taken.has(h));
    if (found !== undefined) { roles[role] = found; taken.add(found); }
  }
  return roles;
}

/** A plain number. A decimal comma is accepted, as in 12,5. */
const number = (text) => (NUMBER.test(text) ? Number(text.replace(",", ".")) : null);

/** Columns whose name says that they hold no ratings. */
export const looksLikeReader = (name) => !CLUSTER.test(name) && !NOT_A_READER.test(name);

/** Sort "0, 0+, 1+, 10" the way a person would. */
export function naturalOrder(a, b) {
  const key = (s) => {
    const m = /^\s*(-?\d+(?:\.\d+)?)(.*)$/.exec(s);
    return m ? [0, Number(m[1]), m[2]] : [1, 0, s];
  };
  const [x, y] = [key(a), key(b)];
  for (let i = 0; i < 3; i += 1) if (x[i] !== y[i]) return x[i] < y[i] ? -1 : 1;
  return 0;
}

export function buildTable(rows, roles = guessRoles(rows[0] ?? []), order = null) {
  if (rows.length < 2) throw new Error("The table needs a header row and at least one case.");
  const [header, ...body] = rows;
  if (new Set(header).size !== header.length) throw new Error("Two columns have the same name.");
  body.forEach((row, i) => {
    if (row.length !== header.length) {
      throw new Error(`Row ${i + 2} has ${row.length} cells, but the header has ${header.length}.`);
    }
  });
  const column = (name) => body.map((row) => row[header.indexOf(name)]);
  const special = new Set([roles.case, roles.cluster, roles.algorithm]);
  const wanted = roles.readers ? (h) => roles.readers.includes(h) : looksLikeReader;
  const readers = header.filter((h) => !special.has(h) && wanted(h) && !column(h).every(isMissing));
  if (readers.length < 2) throw new Error("At least two reader columns with scores are needed.");
  const scored = roles.algorithm ? [...readers, roles.algorithm] : readers;
  const cells = new Set(scored.flatMap(column).filter((c) => !isMissing(c)));
  let labels = null;
  if (order || [...cells].some((c) => number(c) === null)) {
    const limit = [...cells].sort().find((c) => /^[<>≤≥~]/.test(c));
    if (limit && !order) {
      throw new Error(`"${limit}" is not a number. Replace it with one, or leave the cell empty.`);
    }
    labels = order ?? [...cells].sort(naturalOrder);
    const unknown = [...cells].filter((c) => !labels.includes(c));
    if (unknown.length) throw new Error(`Not in the given order: ${unknown.join(", ")}.`);
    if (labels.length > 12) {
      const odd = labels.filter((c) => number(c) === null).pop();
      throw new Error(`Some scores are not numbers, for example "${odd}".`);
    }
  }
  const convert = (c) => (isMissing(c) ? Number.NaN : labels ? labels.indexOf(c) : number(c));
  const columns = readers.map((name) => column(name).map(convert));
  return {
    readers,
    ratings: body.map((_, i) => columns.map((c) => c[i])),
    algorithm: roles.algorithm ? column(roles.algorithm).map(convert) : null,
    clusters: roles.cluster ? relabel(column(roles.cluster)) : body.map((_, i) => i),
    labels,
    cases: roles.case ? column(roles.case) : body.map((_, i) => String(i + 1)),
    ignored: header.filter((h) => !special.has(h) && !readers.includes(h)),
  };
}

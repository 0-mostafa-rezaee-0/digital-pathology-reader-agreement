// The browser twin of src/reader_agreement. Same formulas, same random draws, same answers.
// tests/test_web.py runs both on the same tables and compares every number.

// ---------- random numbers (mulberry32, as in rng.py) ----------

export function uniformStream(seed) {
  let state = seed >>> 0;
  return () => {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------- distributions ----------

const LANCZOS = [676.5203681218851, -1259.1392167224028, 771.3234287776531, -176.6150291621406,
  12.507343278686905, -0.13857109526572012, 9.984369578019572e-6, 1.5056327351493116e-7];

function logGamma(x) {
  if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - logGamma(1 - x);
  x -= 1;
  let sum = 0.9999999999998099;
  LANCZOS.forEach((c, i) => { sum += c / (x + i + 1); });
  const t = x + 7.5;
  return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(sum);
}

/** Regularized incomplete beta function I_x(a, b), by continued fraction. */
export function incompleteBeta(x, a, b) {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  if (x > (a + 1) / (a + b + 2)) return 1 - incompleteBeta(1 - x, b, a);
  const front = Math.exp(logGamma(a + b) - logGamma(a) - logGamma(b)
    + a * Math.log(x) + b * Math.log1p(-x)) / a;
  const tiny = 1e-300;
  let c = 1;
  let d = 1 - ((a + b) * x) / (a + 1);
  d = 1 / (Math.abs(d) < tiny ? tiny : d);
  let h = d;
  for (let m = 1; m < 20000; m += 1) {
    for (const step of [
      (m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m)),
      (-(a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1)),
    ]) {
      d = 1 + step * d;
      d = 1 / (Math.abs(d) < tiny ? tiny : d);
      c = 1 + step / c;
      if (Math.abs(c) < tiny) c = tiny;
      h *= d * c;
    }
    if (Math.abs(d * c - 1) < 1e-15) break;
  }
  return front * h;
}

/** Where an increasing function on 0..1 reaches the target. */
function invertUnit(f, target) {
  let low = 0;
  let high = 1;
  for (let i = 0; i < 200 && high - low > 1e-17 * Math.max(low, 1e-300); i += 1) {
    const middle = (low + high) / 2;
    if (middle === low || middle === high) break;
    if (f(middle) < target) low = middle; else high = middle;
  }
  return (low + high) / 2;
}

export function fQuantile(p, d1, d2) {
  // Solve in whichever tail is small, so that digits are not lost near 1.
  if (d1 >= d2) {
    const x = invertUnit((v) => incompleteBeta(v, d1 / 2, d2 / 2), p);
    if (x < 0.5) return (d2 * x) / (d1 * (1 - x));
  }
  const y = invertUnit((v) => incompleteBeta(v, d2 / 2, d1 / 2), 1 - p);
  return (d2 * (1 - y)) / (d1 * y);
}

export function tQuantile(p, df) {
  if (p < 0.5) return -tQuantile(1 - p, df);
  if (p === 0.5) return 0;
  return Math.sqrt(fQuantile(2 * p - 1, 1, df));
}

export function normalQuantile(p) {
  if (p < 0.5) return -normalQuantile(1 - p);
  if (p === 0.5) return 0;
  // Rational start (Abramowitz and Stegun 26.2.23), then Newton steps.
  const r = Math.sqrt(-2 * Math.log(1 - p));
  let z = r - (2.515517 + 0.802853 * r + 0.010328 * r * r)
    / (1 + 1.432788 * r + 0.189269 * r * r + 0.001308 * r ** 3);
  for (let i = 0; i < 6; i += 1) {
    const density = Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
    z += (p - normalCdf(z)) / density;
  }
  return z;
}

export function normalCdf(z) {
  // Marsaglia's series. Exact to about 15 digits for |z| < 7.
  if (z < -8) return 0;
  if (z > 8) return 1;
  let sum = z;
  let term = z;
  for (let i = 3; Math.abs(term) > 1e-17 * Math.abs(sum) && i < 400; i += 2) {
    term *= (z * z) / i;
    sum += term;
  }
  return 0.5 + sum * Math.exp(-0.5 * z * z) / Math.sqrt(2 * Math.PI);
}

// ---------- small helpers ----------

const NO = Number.NaN;
const has = (v) => !Number.isNaN(v);
const total = (list) => list.reduce((a, b) => a + b, 0);
const average = (list) => total(list) / list.length;
const variance = (list) => {
  const m = average(list);
  return total(list.map((v) => (v - m) ** 2)) / (list.length - 1);
};

/** Quantile with straight lines between points, as numpy does it. The list must be sorted. */
export function quantile(sorted, p) {
  const place = (sorted.length - 1) * p;
  const below = Math.floor(place);
  const above = Math.min(below + 1, sorted.length - 1);
  return sorted[below] + (sorted[above] - sorted[below]) * (place - below);
}

/** Add up rows of per-case sums. */
export function addRows(rows) {
  const out = new Float64Array(rows[0].length);
  for (const row of rows) for (let j = 0; j < out.length; j += 1) out[j] += row[j];
  return out;
}

// ---------- resampling ----------

export class Resampler {
  constructor(clusters, reps = 1000, seed = 1, level = 0.95) {
    this.clusters = clusters;
    this.nClusters = clusters.reduce((a, b) => Math.max(a, b), 0) + 1;
    this.reps = reps;
    this.level = level;
    const next = uniformStream(seed);
    this.counts = new Uint16Array(reps * this.nClusters);
    for (let r = 0; r < reps; r += 1) {
      for (let g = 0; g < this.nClusters; g += 1) {
        this.counts[r * this.nClusters + Math.floor(next() * this.nClusters)] += 1;
      }
    }
  }

  replicate(rows, statistic) {
    const width = rows[0].length;
    const sums = Array.from({ length: this.nClusters }, () => new Float64Array(width));
    rows.forEach((row, i) => {
      const into = sums[this.clusters[i]];
      for (let j = 0; j < width; j += 1) into[j] += row[j];
    });
    // Skip the zeros: most cells of a cross table are empty.
    const filled = sums.map((s) => {
      const where = [];
      for (let j = 0; j < width; j += 1) if (s[j] !== 0) where.push(j);
      return { where: Uint32Array.from(where), what: Float64Array.from(where, (j) => s[j]) };
    });
    const out = [];
    for (let r = 0; r < this.reps; r += 1) {
      const sum = new Float64Array(width);
      for (let g = 0; g < this.nClusters; g += 1) {
        const times = this.counts[r * this.nClusters + g];
        if (times) {
          const { where, what } = filled[g];
          for (let q = 0; q < where.length; q += 1) sum[where[q]] += times * what[q];
        }
      }
      out.push(statistic(sum));
    }
    return out;
  }

  interval(rows, statistic) {
    return percentileInterval(this.replicate(rows, statistic), this.level);
  }
}

export function percentileInterval(values, level = 0.95) {
  const usable = values.filter(Number.isFinite).sort((a, b) => a - b);
  if (usable.length < 20) return [NO, NO];
  const tail = (1 - level) / 2;
  return [quantile(usable, tail), quantile(usable, 1 - tail)];
}

// ---------- categories ----------

export function weightMatrix(k, kind = "none") {
  return Array.from({ length: k }, (_, i) => Array.from({ length: k }, (__, j) => {
    const gap = Math.abs(i - j);
    if (kind === "none") return gap === 0 ? 1 : 0;
    if (kind === "linear") return 1 - gap / (k - 1);
    return 1 - gap ** 2 / (k - 1) ** 2;
  }));
}

export function wilson(successes, n, level = 0.95) {
  if (n === 0) return [NO, NO];
  const z = normalQuantile((1 + level) / 2);
  const p = successes / n;
  const centre = (p + (z * z) / (2 * n)) / (1 + (z * z) / n);
  const half = (z / (1 + (z * z) / n)) * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n));
  return [Math.max(0, centre - half), Math.min(1, centre + half)];
}

export function crossTable(a, b, values) {
  const place = new Map(values.map((v, i) => [v, i]));
  const table = values.map(() => new Array(values.length).fill(0));
  a.forEach((x, i) => { if (has(x) && has(b[i])) table[place.get(x)][place.get(b[i])] += 1; });
  return table;
}

export function cohenKappa(table, kind = "none", level = 0.95) {
  const k = table.length;
  const w = weightMatrix(k, kind);
  const n = total(table.map(total));
  const p = table.map((row) => row.map((v) => v / n));
  const row = p.map(total);
  const col = p.map((_, j) => total(p.map((r) => r[j])));
  let observed = 0;
  let expected = 0;
  for (let i = 0; i < k; i += 1) {
    for (let j = 0; j < k; j += 1) {
      observed += p[i][j] * w[i][j];
      expected += row[i] * col[j] * w[i][j];
    }
  }
  if (expected >= 1 - 1e-12) return { kappa: NO, ci: [NO, NO], observed, expected, n };
  const kappa = (observed - expected) / (1 - expected);
  const pullRow = w.map((r) => total(r.map((v, j) => v * col[j])));
  const pullCol = w.map((_, j) => total(row.map((v, i) => v * w[i][j])));
  let spread = -((kappa - expected * (1 - kappa)) ** 2);
  for (let i = 0; i < k; i += 1) {
    for (let j = 0; j < k; j += 1) {
      spread += p[i][j] * (w[i][j] - (pullRow[i] + pullCol[j]) * (1 - kappa)) ** 2;
    }
  }
  const se = Math.sqrt(Math.max(spread, 0) / n) / (1 - expected);
  const z = normalQuantile((1 + level) / 2);
  const ci = [Math.max(-1, kappa - z * se), Math.min(1, kappa + z * se)];
  return { kappa, se, ci, observed, expected, n };
}

const countsPerCase = (ratings, values) => ratings.map((row) => values.map(
  (v) => row.reduce((n, x) => n + (x === v ? 1 : 0), 0)));

function multiReaderSums(counts) {
  return counts.map((row) => {
    const votes = total(row);
    if (votes < 2) return new Float64Array(row.length + 2);
    const pairs = total(row.map((c) => c * (c - 1))) / (votes * (votes - 1));
    return Float64Array.from([1, pairs, ...row.map((c) => c / votes)]);
  });
}

const percentAgreement = (s) => s[1] / s[0];

function fleissKappa(s) {
  let expected = 0;
  for (let j = 2; j < s.length; j += 1) expected += (s[j] / s[0]) ** 2;
  return expected >= 1 - 1e-12 ? NO : (percentAgreement(s) - expected) / (1 - expected);
}

function gwetAc1(s) {
  let expected = 0;
  for (let j = 2; j < s.length; j += 1) expected += (s[j] / s[0]) * (1 - s[j] / s[0]);
  expected /= s.length - 3;
  return (percentAgreement(s) - expected) / (1 - expected);
}

function specificSums(positive) {
  return positive.map((row) => {
    const known = row.filter(has);
    const yes = total(known);
    const no = known.length - yes;
    const others = known.length - 1;
    if (known.length < 2) return new Float64Array(4);
    return Float64Array.from([yes * (yes - 1), yes * others, no * (no - 1), no * others]);
  });
}

function pairCells(ratings, values) {
  const k = values.length;
  const place = new Map(values.map((v, i) => [v, i]));
  const readers = ratings[0].length;
  const pairs = [];
  for (let a = 0; a < readers; a += 1) for (let b = a + 1; b < readers; b += 1) pairs.push([a, b]);
  const cells = ratings.map((row) => {
    const out = new Float64Array(pairs.length * k * k);
    pairs.forEach(([a, b], p) => {
      if (has(row[a]) && has(row[b])) out[p * k * k + place.get(row[a]) * k + place.get(row[b])] = 1;
    });
    return out;
  });
  return { pairs, cells };
}

function kappaAt(sums, offset, k, w) {
  let n = 0;
  for (let q = 0; q < k * k; q += 1) n += sums[offset + q];
  const row = new Float64Array(k);
  const col = new Float64Array(k);
  let observed = 0;
  for (let i = 0; i < k; i += 1) {
    for (let j = 0; j < k; j += 1) {
      const p = sums[offset + i * k + j] / n;
      row[i] += p;
      col[j] += p;
      observed += p * w[i][j];
    }
  }
  let expected = 0;
  for (let i = 0; i < k; i += 1) for (let j = 0; j < k; j += 1) expected += row[i] * col[j] * w[i][j];
  return expected >= 1 - 1e-12 || !n ? NO : (observed - expected) / (1 - expected);
}

function choose(n, m) {
  if (m > n) return 0;
  let out = 1;
  for (let i = 0; i < m; i += 1) out = (out * (n - i)) / (i + 1);
  return out;
}

export function unanimityCurve(counts) {
  const readers = counts.map(total).reduce((a, b) => Math.max(a, b), 0);
  const full = counts.filter((row) => total(row) === readers);
  const out = [];
  for (let m = 2; m <= readers; m += 1) {
    out.push(average(full.map((row) => total(row.map((c) => choose(c, m))) / choose(readers, m))));
  }
  return out;
}

// ---------- numbers ----------

export const ICC_FORMS = ["ICC(1,1)", "ICC(2,1)", "ICC(3,1)", "ICC(1,k)", "ICC(2,k)", "ICC(3,k)"];

const anovaSums = (ratings) => ratings.map((row) => Float64Array.from(
  [1, total(row) ** 2, total(row.map((v) => v * v)), ...row]));

function meanSquares(s) {
  const n = s[0];
  const k = s.length - 3;
  let all = 0;
  let squares = 0;
  for (let j = 3; j < s.length; j += 1) { all += s[j]; squares += s[j] ** 2; }
  const correction = all ** 2 / (n * k);
  const cases = s[1] / k - correction;
  const readers = squares / n - correction;
  const error = Math.max(s[2] - correction - cases - readers, 0);
  return {
    n, k, msr: cases / (n - 1), msc: readers / (k - 1), mse: error / ((n - 1) * (k - 1)),
    msw: (readers + error) / (n * (k - 1)),
  };
}

function iccValues(s) {
  const { n, k, msr, msc, mse, msw } = meanSquares(s);
  return {
    "ICC(1,1)": (msr - msw) / (msr + (k - 1) * msw),
    "ICC(2,1)": (msr - mse) / (msr + (k - 1) * mse + (k * (msc - mse)) / n),
    "ICC(3,1)": (msr - mse) / (msr + (k - 1) * mse),
    "ICC(1,k)": (msr - msw) / msr,
    "ICC(2,k)": (msr - mse) / (msr + (msc - mse) / n),
    "ICC(3,k)": (msr - mse) / msr,
  };
}

export function icc(ratings, level = 0.95) {
  const sums = addRows(anovaSums(ratings));
  const { n, k, msr, msc, mse, msw } = meanSquares(sums);
  const value = iccValues(sums);
  const tail = 1 - (1 - level) / 2;
  const simple = (ratio, d1, d2) => {
    const low = ratio / fQuantile(tail, d1, d2);
    const high = ratio * fQuantile(tail, d2, d1);
    return [[(low - 1) / (low + k - 1), (high - 1) / (high + k - 1)], [1 - 1 / low, 1 - 1 / high]];
  };
  const [one, oneK] = simple(msr / msw, n - 1, n * (k - 1));
  const [three, threeK] = simple(msr / mse, n - 1, (n - 1) * (k - 1));
  const rho = value["ICC(2,1)"];
  const a = (k * rho) / (n * (1 - rho));
  const b = 1 + (k * rho * (n - 1)) / (n * (1 - rho));
  const df = (a * msc + b * mse) ** 2
    / ((a * msc) ** 2 / (k - 1) + (b * mse) ** 2 / ((n - 1) * (k - 1)));
  const lowF = has(df) ? fQuantile(tail, n - 1, df) : NO;
  const highF = has(df) ? fQuantile(tail, df, n - 1) : NO;
  const rest = k * msc + (k * n - k - n) * mse;
  const two = rho < 1 - 1e-12 ? [(n * (msr - lowF * mse)) / (lowF * rest + n * msr),
    (n * (highF * msr - mse)) / (rest + n * highF * msr)] : [NO, NO];
  const twoK = two.map((v) => (k * v) / (1 + (k - 1) * v));
  const intervals = [one, two, three, oneK, twoK, threeK];
  return Object.fromEntries(ICC_FORMS.map((f, i) => [f, { value: value[f], ci: intervals[i] }]));
}

function varianceParts(s) {
  const { n, k, msr, msc, mse } = meanSquares(s);
  return { cases: Math.max((msr - mse) / k, 0), readers: Math.max((msc - mse) / n, 0), rest: mse };
}

const readerGap = (s) => {
  const part = varianceParts(s);
  return 1.96 * Math.sqrt(2 * (part.readers + part.rest));
};

const twoWaySums = (a, b) => a.map((x, i) => (has(x) && has(b[i])
  ? Float64Array.from([1, x, b[i], x * x, b[i] * b[i], x * b[i]]) : new Float64Array(6)));

const moments = (s) => {
  const ma = s[1] / s[0];
  const mb = s[2] / s[0];
  return [ma, mb, s[3] / s[0] - ma ** 2, s[4] / s[0] - mb ** 2, s[5] / s[0] - ma * mb];
};

const pearson = (s) => {
  const [, , va, vb, cab] = moments(s);
  return cab / Math.sqrt(va * vb);
};

const concordance = (s) => {
  const [ma, mb, va, vb, cab] = moments(s);
  return (2 * cab) / (va + vb + (ma - mb) ** 2);
};

export function blandAltman(a, b, level = 0.95) {
  const pairs = a.map((x, i) => [x, b[i]]).filter(([x, y]) => has(x) && has(y));
  const difference = pairs.map(([x, y]) => x - y);
  const middle = pairs.map(([x, y]) => (x + y) / 2);
  const n = pairs.length;
  const bias = average(difference);
  const sd = Math.sqrt(variance(difference));
  const t = tQuantile((1 + level) / 2, n - 1);
  const seBias = sd / Math.sqrt(n);
  const seLimit = sd * Math.sqrt(1 / n + 1.96 ** 2 / (2 * (n - 1)));
  const lower = bias - 1.96 * sd;
  const upper = bias + 1.96 * sd;
  const m = average(middle);
  const spread = total(middle.map((v) => (v - m) ** 2));
  const slope = spread ? total(difference.map((d, i) => d * (middle[i] - m))) / spread : null;
  return {
    n, bias, sd, bias_ci: [bias - t * seBias, bias + t * seBias],
    lower, lower_ci: [lower - t * seLimit, lower + t * seLimit],
    upper, upper_ci: [upper - t * seLimit, upper + t * seLimit], slope,
  };
}

// ---------- one more reader ----------

export function credit(x, y, kind, cutoff) {
  if (!has(x) || !has(y)) return NO;
  if (kind === "exact") return x === y ? 1 : 0;
  if (kind === "cutoff") return (x >= cutoff) === (y >= cutoff) ? 1 : 0;
  return -Math.abs(x - y);
}

const indexOf = (s) => (s[1] - s[2]) / s[0];

/** Per case: a flag, mean credit with the algorithm, mean credit between readers. */
function creditSums(ratings, algorithm, kind, cutoff) {
  const k = ratings[0].length;
  const first = ratings.map((row, i) => row.map((v) => credit(algorithm[i], v, kind, cutoff)));
  const second = ratings.map((row) => row.map((x) => row.map((y) => credit(x, y, kind, cutoff))));
  const without = (skip) => ratings.map((_, i) => {
    let a = 0;
    let na = 0;
    let b = 0;
    let nb = 0;
    for (let p = 0; p < k; p += 1) {
      if (p !== skip) {
        if (has(first[i][p])) { a += first[i][p]; na += 1; }
        for (let q = 0; q < k; q += 1) {
          if (q !== p && q !== skip && has(second[i][p][q])) { b += second[i][p][q]; nb += 1; }
        }
      }
    }
    return na && nb ? Float64Array.from([1, a / na, b / nb]) : new Float64Array(3);
  });
  return { sums: without(-1), without };
}

export function oneMoreReader(ratings, algorithm, { kind = "exact", cutoff = null, margin = 0.05,
  resampler = null, reps = 1000, seed = 1, level = 0.95 } = {}) {
  const k = ratings[0].length;
  if (k < 2) throw new Error("At least two readers are needed.");
  const sampler = resampler ?? new Resampler(ratings.map((_, i) => i), reps, seed, level);
  const { sums, without } = creditSums(ratings, algorithm, kind, cutoff);
  const all = addRows(sums);
  const nClusters = new Set(sampler.clusters.filter((_, i) => sums[i][0] > 0)).size;
  if (all[0] < 2) throw new Error("Too few cases were scored by the algorithm and by two readers.");
  const index = indexOf(all);
  const replicates = sampler.replicate(sums, indexOf).filter(Number.isFinite).sort((x, y) => x - y);
  const tail = (1 - sampler.level) / 2;
  const varCases = variance(replicates);
  const perCase = sums.filter((s) => s[0] > 0).map((s) => s[1] - s[2]);
  const out = {
    kind, cutoff, margin, n: all[0], n_clusters: nClusters, n_readers: k, algorithm_reader: all[1] / all[0],
    reader_reader: all[2] / all[0], index,
    ci_cases: [quantile(replicates, tail), quantile(replicates, 1 - tail)],
    se_cases: Math.sqrt(varCases), sd_per_case: Math.sqrt(variance(perCase)),
    se_readers: null, df: null, ci_readers: null,
  };
  if (k >= 3) {
    const left = ratings[0].map((_, j) => indexOf(addRows(without(j)))).filter(Number.isFinite);
    const m = left.length;
    const mean = average(left);
    const varReaders = ((m - 1) / m) * total(left.map((v) => (v - mean) ** 2));
    const share = varCases / (varCases + varReaders);
    const df = varCases + varReaders < 1e-20 || nClusters < 2 ? 1
      : 1 / (share ** 2 / (nClusters - 1) + (1 - share) ** 2 / (m - 1));
    const half = tQuantile(1 - tail, df) * Math.sqrt(varCases + varReaders);
    Object.assign(out, {
      se_readers: Math.sqrt(varReaders), df, ci_readers: [index - half, index + half],
    });
  }
  out.verdict = verdict(out, margin);
  return out;
}

/** Plain result of the test, from the wider interval, or the reason why there is none. */
export function verdict(result, margin) {
  if (result.index === null) return "too little overlap";
  if (!result.ci_readers) return "too few readers";
  if (result.n_clusters < 10) return "too few cases";
  if (result.se_cases < 1e-10) return "no variation";
  const [low, high] = result.ci_readers;
  if (low > -margin) return "within margin";
  return high < -margin ? "worse than margin" : "not settled";
}

/** The same test, but a candidate who shares too few cases with the others gets an empty row. */
export function tryOneMoreReader(ratings, algorithm, options) {
  try {
    return oneMoreReader(ratings, algorithm, options);
  } catch {
    const { kind, cutoff, margin } = options;
    return {
      kind, cutoff, margin, index: null, ci_cases: null, ci_readers: null, verdict: "too little overlap",
    };
  }
}

/** Two numbers for the planner: the part that shrinks with more cases, and the part that does not.
 *  See planning_values in one_more_reader.py. */
export function planningValues(ratings, algorithm, { kind, cutoff, resampler }) {
  const k = ratings[0].length;
  const { sums, without } = creditSums(ratings, algorithm, kind, cutoff);
  const jackknife = (s) => {
    const left = Array.from({ length: k }, (_, j) => (s[3 * j + 1] - s[3 * j + 2]) / s[3 * j]);
    const mean = average(left);
    return ((k - 1) / k) * total(left.map((v) => (v - mean) ** 2));
  };
  const parts = ratings[0].map((_, j) => without(j));
  const rows = ratings.map((_, i) => Float64Array.from(parts.flatMap((p) => [...p[i]])));
  const seen = jackknife(addRows(rows));
  const again = resampler.replicate(rows, jackknife).filter(has);
  const noise = Math.min(seen, Math.max(0, average(again) - seen));
  const perCase = sums.filter((s) => s[0] > 0).map((s) => s[1] - s[2]);
  return {
    sd_per_case: Math.sqrt(variance(perCase) + noise * perCase.length),
    se_readers: Math.sqrt(seen - noise),
  };
}

export const everyReaderAsCandidate = (ratings, options) => ratings[0].map((_, j) => tryOneMoreReader(
  ratings.map((row) => row.filter((__, q) => q !== j)), ratings.map((row) => row[j]), options));

// ---------- the full report ----------

const withCi = (sampler, rows, statistic) => ({
  value: statistic(addRows(rows)), ci: sampler.interval(rows, statistic),
});

export function scoreValues(table) {
  const seen = new Set();
  table.ratings.forEach((row) => row.forEach((v) => { if (has(v)) seen.add(v); }));
  (table.algorithm ?? []).forEach((v) => { if (has(v)) seen.add(v); });
  return [...seen].sort((a, b) => a - b);
}

/** The categories. For whole numbers, steps that nobody used are kept: 0, 1, 3 means 0 to 3. */
export function scaleOf(table) {
  if (table.labels) return table.labels.map((_, i) => i);
  const values = scoreValues(table);
  const [low, high] = [values[0], values[values.length - 1]];
  return values.every(Number.isInteger) && high - low < 12
    ? Array.from({ length: high - low + 1 }, (_, i) => low + i) : values;
}

export function guessKind(table) {
  const values = scoreValues(table);
  return table.labels || (values.every(Number.isInteger) && values.length <= 7)
    ? "categories" : "numbers";
}

function categorySection(ratings, values, sampler) {
  const k = values.length;
  const readers = ratings[0].length;
  const counts = countsPerCase(ratings, values);
  const sums = multiReaderSums(counts);
  const { pairs, cells } = pairCells(ratings, values);
  const meanKappa = (kind) => {
    const w = weightMatrix(k, kind);
    return (s) => {
      const each = pairs.map((_, p) => kappaAt(s, p * k * k, k, w)).filter(has);
      return each.length ? average(each) : NO;
    };
  };
  const quadratic = weightMatrix(k, "quadratic");
  const summed = addRows(cells);
  const full = counts.filter((row) => total(row) === readers);
  return {
    percent_agreement: withCi(sampler, sums, percentAgreement),
    fleiss_kappa: withCi(sampler, sums, fleissKappa),
    gwet_ac1: withCi(sampler, sums, gwetAc1),
    mean_pairwise_kappa: withCi(sampler, cells, meanKappa("none")),
    mean_pairwise_weighted_kappa: withCi(sampler, cells, meanKappa("quadratic")),
    pairwise_weighted_kappa: pairs.map((pair, p) => (
      { pair, kappa: kappaAt(summed, p * k * k, k, quadratic) })),
    all_agree: full.length ? average(full.map((r) => (Math.max(...r) === readers ? 1 : 0))) : null,
    unanimity_curve: full.length ? unanimityCurve(counts) : [],
    category_share: values.map((v) => ratings[0].map((_, j) => {
      const known = ratings.map((row) => row[j]).filter(has);
      return average(known.map((x) => (x === v ? 1 : 0)));
    })),
  };
}

function cutoffSection(ratings, cutoff, sampler) {
  const positive = ratings.map((row) => row.map((v) => (has(v) ? (v >= cutoff ? 1 : 0) : NO)));
  const sums = multiReaderSums(countsPerCase(positive, [0, 1]));
  const specific = specificSums(positive);
  return {
    cutoff,
    positive_share: average(positive.flat().filter(has)),
    positive_share_per_reader: positive[0].map((_, j) => average(
      positive.map((row) => row[j]).filter(has))),
    percent_agreement: withCi(sampler, sums, percentAgreement),
    fleiss_kappa: withCi(sampler, sums, fleissKappa),
    gwet_ac1: withCi(sampler, sums, gwetAc1),
    positive_agreement: withCi(sampler, specific, (s) => s[0] / s[1]),
    negative_agreement: withCi(sampler, specific, (s) => s[2] / s[3]),
  };
}

export function relabel(labels) {
  const place = new Map([...new Set(labels)].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0))
    .map((v, i) => [v, i]));
  return labels.map((v) => place.get(v));
}

function numberSection(ratings, clusters, reps, seed, level) {
  const complete = ratings.map((row, i) => i).filter((i) => ratings[i].every(has));
  if (complete.length < 3) return null;
  const full = complete.map((i) => ratings[i]);
  const groups = relabel(complete.map((i) => clusters[i]));
  const rows = anovaSums(full);
  const sampler = new Resampler(groups, reps, seed, level);
  const forms = icc(full, level);
  for (const name of ICC_FORMS) {
    forms[name].ci_resampled = sampler.interval(rows, (s) => iccValues(s)[name]);
  }
  return {
    n: full.length,
    clustered: sampler.nClusters < full.length,
    icc: forms,
    reader_gap: withCi(sampler, rows, readerGap),
    variance: varianceParts(addRows(rows)),
    reader_means: full[0].map((_, j) => average(full.map((row) => row[j]))),
  };
}

function algorithmSection(table, kind, values, sampler) {
  return table.readers.map((reader, j) => {
    const a = table.algorithm;
    const b = table.ratings.map((row) => row[j]);
    const sums = twoWaySums(a, b);
    const row = { reader, n: addRows(sums)[0] };
    if (row.n < 3) return row;
    row.pearson = withCi(sampler, sums, pearson);
    row.concordance = withCi(sampler, sums, concordance);
    row.limits = blandAltman(a, b);
    if (kind === "categories") {
      const counts = crossTable(a, b, values);
      const same = total(counts.map((r, i) => r[i]));
      row.agreement = { value: same / row.n, ci: wilson(same, row.n) };
      row.weighted_kappa = cohenKappa(counts, "quadratic");
    }
    return row;
  });
}

/** Correlation, concordance and mean difference with one reader, without intervals. */
export function singleReader(table) {
  const b = table.ratings.map((row) => row[0]);
  const sums = addRows(twoWaySums(table.algorithm, b));
  return {
    pearson: pearson(sums), concordance: concordance(sums), bias: (sums[1] - sums[2]) / sums[0],
  };
}

export function analyze(table, options = {}) {
  const { cutoff = null, reps = 1000, seed = 1, level = 0.95 } = options;
  const kind = options.kind ?? guessKind(table);
  const { ratings } = table;
  let values = scoreValues(table);
  if (kind === "numbers" && table.labels) {
    throw new Error("Some scores are words, so they cannot be treated as numbers.");
  }
  if (kind === "categories" && values.length > 12) {
    throw new Error(`${values.length} categories are too many. Treat the scores as numbers.`);
  }
  if (values.length < 2) throw new Error("Every score is the same, so agreement cannot be studied.");
  if (table.clusters.every((c) => c === table.clusters[0])) {
    throw new Error("All cases belong to one slide or patient, so no interval can be computed.");
  }
  if (kind === "categories") values = scaleOf(table);
  const sampler = new Resampler(table.clusters, reps, seed, level);
  const known = ratings.flat().filter(has);
  const out = {
    kind, n_cases: ratings.length, n_clusters: sampler.nClusters, n_readers: table.readers.length,
    readers: table.readers, labels: table.labels ?? values.map(String),
    missing: ratings.flat().length - known.length,
    numbers: numberSection(ratings, table.clusters, reps, seed, level),
  };
  if (kind === "categories") out.categories = categorySection(ratings, values, sampler);
  if (cutoff !== null) out.cutoff = cutoffSection(ratings, cutoff, sampler);
  const agreement = cutoff !== null ? "cutoff" : kind === "categories" ? "exact" : "gap";
  let { margin = null } = options;
  if (margin === null) {
    const m = average(known);
    margin = agreement === "gap"
      ? 0.1 * Math.sqrt(average(known.map((v) => (v - m) ** 2))) : 0.05;
  }
  const settings = { kind: agreement, cutoff, margin, resampler: sampler };
  if (table.readers.length >= 3) {
    out.readers_as_candidates = everyReaderAsCandidate(ratings, settings);
  }
  if (table.algorithm) {
    const seat = tryOneMoreReader(ratings, table.algorithm, settings);
    if (seat.ci_readers) seat.planning = planningValues(ratings, table.algorithm, settings);
    out.one_more_reader = seat;
    out.algorithm_vs_each_reader = algorithmSection(table, kind, values, sampler);
  }
  return out;
}

// ---------- planner ----------

const zOf = (level) => normalQuantile((1 + level) / 2);

function smallest(fits, start = 2) {
  let high = start;
  while (!fits(high)) {
    high *= 2;
    if (high > 1e8) throw new Error("No reasonable number of cases is enough.");
  }
  let low = Math.floor(high / 2);
  while (high - low > 1) {
    const middle = Math.floor((low + high) / 2);
    if (fits(middle)) high = middle; else low = middle;
  }
  return high;
}

export function casesForProportion(p, halfWidth, level = 0.95) {
  if (!(p >= 0 && p <= 1 && halfWidth > 0 && halfWidth < 0.5)) {
    throw new Error("p lies in 0 to 1 and the half width in 0 to 0.5");
  }
  return smallest((n) => {
    const [low, high] = wilson(p * n, n, level);
    return (high - low) / 2 <= halfWidth;
  });
}

export function kappaModel(kappa, positive) {
  const p = positive;
  const q = 1 - p;
  const off = p * q * (1 - kappa);
  const table = [[q * q + kappa * p * q, off], [off, p * p + kappa * p * q]];
  if (table.flat().some((v) => v < -1e-12)) {
    throw new Error("That kappa is impossible at this share of positives.");
  }
  return table.map((row) => row.map((v) => Math.max(v, 0)));
}

export function casesForKappa(kappa, positive, halfWidth, level = 0.95) {
  const p = kappaModel(kappa, positive);
  const row = p.map(total);
  const expected = row[0] ** 2 + row[1] ** 2;
  let spread = -((kappa - expected * (1 - kappa)) ** 2);
  for (const i of [0, 1]) {
    for (const j of [0, 1]) {
      spread += p[i][j] * ((i === j ? 1 : 0) - (row[i] + row[j]) * (1 - kappa)) ** 2;
    }
  }
  const unit = Math.sqrt(Math.max(spread, 0)) / (1 - expected);
  return Math.max(2, Math.ceil(((zOf(level) * unit) / halfWidth) ** 2 - 1e-9));
}

export function casesForIcc(rho, readers, halfWidth, level = 0.95) {
  if (readers < 2) throw new Error("At least two readers are needed.");
  let n = (8 * zOf(level) ** 2 * (1 - rho) ** 2 * (1 + (readers - 1) * rho) ** 2)
    / (readers * (readers - 1) * (2 * halfWidth) ** 2) + 1;
  if (readers === 2 && rho >= 0.7) n += 5 * rho;
  return Math.max(3, Math.ceil(n - 1e-9));
}

export const casesForLimits = (halfWidthInSd, level = 0.95) => smallest(
  (n) => zOf(level) * Math.sqrt(1 / n + 1.96 ** 2 / (2 * (n - 1))) <= halfWidthInSd, 3);

export function casesForOneMoreReader({ sdPerCase, margin, trueIndex = 0, power = 0.8,
  level = 0.95, seReaders = 0 }) {
  const room = margin + trueIndex;
  if (room <= 0) return null;
  const left = (room / (zOf(level) + normalQuantile(power))) ** 2 - seReaders ** 2;
  return left > 0 ? Math.max(2, Math.ceil(sdPerCase ** 2 / left - 1e-9)) : null;
}

export const designEffect = (casesPerSlide, similarity) => 1 + (casesPerSlide - 1) * similarity;

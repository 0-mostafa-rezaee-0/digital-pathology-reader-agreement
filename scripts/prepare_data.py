"""Make the example tables in web/examples from the original downloads.

    python scripts/prepare_data.py --her2 HER2_scores_data.xlsx --htt pilotHTT_RST.csv

Where the two files come from, and their licenses, is written in DATA_LICENSES.md. The checksums
make sure that the same files are used. The third table, voices, is simulated here.
"""

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parents[1] / "web" / "examples"
MD5 = {
    "her2": "437e3aa1162f5b20e3c77ce7c97d4c1f",
    "htt": "209b25c8cca88da45da8aa669dc9f1c8",
}
CROWD = ["pathologist3254", "pathologist5857", "resident4237", "unknown1105", "unknown6492"]
EXPERTS = ["expert2240", "expert3854", "expert5857", "expert6200", "expert7608", "expert8744"]


def check(path, name):
    found = hashlib.md5(Path(path).read_bytes()).hexdigest()
    if found != MD5[name]:
        raise SystemExit(f"{path} is not the expected file (md5 {found}).")


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(name, len(rows), "rows")


def her2(path):
    """Scores only. Age and sex are left out, because nothing here needs them."""
    from openpyxl import load_workbook

    rows = list(load_workbook(path, read_only=True).active.iter_rows(values_only=True))
    names = [str(c) for c in rows[0]]
    keep = [i for i, c in enumerate(names) if c.startswith("Pathologist")]
    body = [[r[0], *(r[i] for i in keep)] for r in rows[1:] if r[0] is not None]
    write("her2_gastric.csv", ["case", *(names[i] for i in keep)], body)


def tils(path, platform, readers, name):
    """A region keeps the same number in both tables, so that the two groups can be compared."""
    scores, slide = defaultdict(dict), {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            slide[r["caseID"]] = r["WSI"].removesuffix(".ndpi")
            if r["modalityID"] == platform and r["readerID"] in readers and r["densityTILs"] not in ("", "NA"):
                scores[r["caseID"]][r["readerID"]] = r["densityTILs"]
    body = [
        [f"region {i}", slide[c], *(scores[c].get(k, "") for k in readers)]
        for i, c in enumerate(sorted(slide), 1)
        if len(scores[c]) >= 2
    ]
    write(name, ["case", "slide", *readers], body)


def voices():
    """Simulated. 60 voices, 8 listeners and a program that rate breathiness from 0 to 100."""
    rng = np.random.default_rng(1993)
    true = rng.beta(0.9, 0.9, 60) * 100
    middle = 1 - np.abs(true - 50) / 50  # listeners differ most in the middle of the scale
    shift = rng.normal(0, 6, 8)
    heard = true[:, None] + (shift + rng.normal(0, 11, (60, 8))) * (0.35 + 0.9 * middle[:, None])
    # The program ranks voices very well, but uses only part of the scale.
    program = 28 + 0.5 * true + rng.normal(0, 3, 60)
    table = np.clip(np.round(np.column_stack([heard, program])), 0, 100).astype(int)
    header = ["case", *(f"listener {j}" for j in range(1, 9)), "algorithm"]
    body = [[f"voice {i}", *(int(v) for v in row)] for i, row in enumerate(table, 1)]
    write("voices_simulated.csv", header, body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--her2", required=True)
    parser.add_argument("--htt", required=True)
    args = parser.parse_args()
    check(args.her2, "her2")
    check(args.htt, "htt")
    OUT.mkdir(parents=True, exist_ok=True)
    her2(args.her2)
    tils(args.htt, "camic", CROWD, "til_readers.csv")
    tils(args.htt, "camic-expert", EXPERTS, "til_experts.csv")
    voices()


if __name__ == "__main__":
    main()

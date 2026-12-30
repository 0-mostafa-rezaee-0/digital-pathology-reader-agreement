"""Make the tables of the cat study, the one with a real algorithm, from three original files.

    python scripts/prepare_cat_data.py --marks layerData.json --model predictionsAll.rds --grades WSI_validationData.rds

The files come from BioImage Archive S-BIAD1129; see DATA_LICENSES.md for the paths and the license.
Reading .rds files needs the package rdata. The slides are from cats, not from people.

Written: two tables of counts for the web page (one region per slide, how many lymphocytes each
pathologist and the algorithm marked), all marks with their positions, and the grades of whole slides.
"""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MD5 = {
    "marks": "3940cad076f2b66cacbfdeb516afb0dc",
    "model": "541bc65f831699edd2da664244d03d74",
    "grades": "abbaacaf62c27fdf0b791751051f69e6",
}
# Trial marks by two of the authors. Their own script removes these two accounts as well.
TRIAL = {"8652e03f-2b2a-469d-be85-bce56ea8a998", "2a597651-95e0-45c1-b7b4-9ccd623de1b7"}
PLACES = {"intraepithelial_lymphocytes": "epithelium", "lamina_propria_lymphocytes": "lamina propria"}
DIAMETER = 80.0  # of each region, in micrometers
READERS = [f"p{i:02d}" for i in range(1, 12)]


def slide(name):
    """A spreadsheet once turned the slide 96e4 into a number."""
    return "96e4" if name == "9.60E+05" else str(name)


def human_marks(path):
    """Marks in micrometers from the center of the region."""
    layer = json.loads(Path(path).read_text())["layers"][0]
    frame = {}
    for region in layer["regions"]:
        points = np.array([[p["x"], p["y"]] for p in region["Coordinates"]])
        low, high = points.min(0), points.max(0)
        frame[slide(region["slideName"])] = ((low + high) / 2, DIAMETER / (high - low).mean())
    people = sorted({a["ownerId"] for a in layer["annotations"]} - TRIAL)
    name = dict(zip(people, READERS, strict=True))  # the authors number them in the same order
    marks = []
    for a in layer["annotations"]:
        if a["ownerId"] in name:
            center, scale = frame[slide(a["slideName"])]
            x, y = (np.array([a["ellipse"]["x"], a["ellipse"]["y"]]) - center) * scale
            marks.append((slide(a["slideName"]), name[a["ownerId"]], PLACES[a["classLabel"]], x, y))
    marks = list(dict.fromkeys(marks))  # five marks are double clicks on the same spot
    microns = {s: (center * scale) for s, (center, scale) in frame.items()}
    return marks, microns


def model_marks(path, centers):
    import rdata

    table = rdata.read_rds(path)
    marks = []
    for s, place, point in zip(table.slideName, table.classLabel, table.geometry, strict=True):
        x, y = np.asarray(point, float) - centers[slide(s)]
        marks.append((slide(s), "algorithm", PLACES[place], x, y))
    return marks


def write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    print(path.relative_to(ROOT), len(rows), "rows")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in MD5:
        parser.add_argument(f"--{name}", required=True)
    args = vars(parser.parse_args())
    for name, path in args.items():
        found = hashlib.md5(Path(path).read_bytes()).hexdigest()
        if found != MD5[name]:
            raise SystemExit(f"{path} is not the expected file (md5 {found}).")

    marks, centers = human_marks(args["marks"])
    marks += model_marks(args["model"], centers)
    order = [*READERS, "algorithm"]
    marks.sort(key=lambda m: (m[0], m[2], order.index(m[1]), m[3], m[4]))
    write(
        ROOT / "data" / "cat_marks.csv",
        ["slide", "rater", "place", "x_um", "y_um"],
        [[s, who, place, f"{x:.2f}", f"{y:.2f}"] for s, who, place, x, y in marks],
    )
    count = Counter((s, place, who) for s, who, place, _, _ in marks)
    for place in PLACES.values():
        write(
            ROOT / "web" / "examples" / f"cat_{place.replace(' ', '_')}.csv",
            ["case", *order],
            [[f"slide {s}", *(count[s, place, who] for who in order)] for s in sorted(centers)],
        )

    import rdata

    grades = defaultdict(list)
    table = rdata.read_rds(args["grades"])
    for r in table.to_dict("records"):
        place = "epithelium" if r["class_label"].startswith("Intra") else "lamina propria"
        row = [slide(r["slide_name"]), *(int(r[p]) for p in READERS), f"{r['density_1000um2_median']:.4f}"]
        grades[place].append(row)
    rows = [[place, *row] for place in PLACES.values() for row in sorted(grades[place])]
    write(ROOT / "data" / "cat_grades.csv", ["place", "slide", *READERS, "cells_per_1000um2"], rows)


if __name__ == "__main__":
    main()

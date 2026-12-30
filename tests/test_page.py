"""Uses the web page like a visitor, in jsdom. Needs `npm install jsdom` (see tests/README.md)."""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JSDOM = Path(os.environ.get("JSDOM_PATH", ROOT / "node_modules" / "jsdom"))


def test_page_loads_only_its_own_files():
    html = (ROOT / "web" / "index.html").read_text()
    assert not re.search(r'(?:src|href)="(?:https?:)?//(?!doi\.org)', html)
    assert "style=" not in html  # the security policy blocks inline styles
    assert "Not a medical device and not a" in html
    code = "".join(p.read_text() for p in (ROOT / "web").glob("*.mjs"))
    assert "innerHTML" not in code and "http" not in code.replace("http://www.w3.org/2000/svg", "")


@pytest.mark.skipif(not (JSDOM.exists() and shutil.which("node")), reason="jsdom not installed")
@pytest.mark.parametrize("width", ["", "300"])
def test_a_visit(width):
    run = subprocess.run(
        ["node", str(ROOT / "tests" / "page.mjs"), str(JSDOM)],
        text=True, capture_output=True, check=True, timeout=120,
        env=os.environ | ({"WIDTH": width} if width else {}),
    )  # fmt: skip
    out = json.loads(run.stdout)
    for name, view in out.items():
        if isinstance(view, dict) and "bad" in view:
            assert view["bad"] == [] and view["badShapes"] == 0, name
    assert out["start"]["table"] == "460 cases, 14 readers."
    assert "not settled" in out["start"]["seat"] and "9 would pass" in out["start"]["seat"]
    assert "0.35 to 0.86" in out["start"]["single"]
    assert "same score 59%" in out["fullScale"]["readers"]
    assert out["nobody"]["seat"].startswith("Nobody sits")
    assert "passes." in out["other"]["seat"] and out["strict"]["margin"] == "1 percentage point"
    assert out["saved"] == [0.2, "not settled"] or out["saved"] == [0.2, "within margin"]
    assert out["noSlides"]["table"].startswith("564 cases, 4 readers")
    assert "3 readers" in out["fewer"]["table"] and "Not used: unknown1105" in out["fewer"]["table"]
    assert "too large" in out["large"]["problem"]
    assert "does not pass" in out["tils"]["seat"] and "15.9 points higher" in out["tils"]["limits"]
    for key in ("cats", "catsSurface"):
        assert out[key]["table"].startswith("105 cases, 11 readers") and "not settled" in out[key]["seat"]
    assert "correlation is 0.94" in out["voices"]["limits"]
    assert out["names"]["seat"].startswith("No result for AI") and out["markup"] == 0
    assert "header row" in out["empty"]["problem"] and not out["empty"]["answers"]
    assert "Row 2" in out["short"]["problem"] and "same" in out["constant"]["problem"]
    assert out["back"] == out["start"]
    assert "of 101 panels" in out["panels"]
    assert all(re.search(r"cases|^That kappa", a) for a in sum(out["plans"].values(), []))

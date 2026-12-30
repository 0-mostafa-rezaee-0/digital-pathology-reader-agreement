import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "web" / "examples"


@pytest.fixture(scope="session")
def browser():
    """Run functions of the browser code in Node. Takes (name, arguments) pairs."""

    def run(*jobs):
        text = json.dumps([dict(call=name, args=list(args)) for name, args in jobs])
        done = subprocess.run(
            ["node", str(ROOT / "tests" / "run_web.mjs")],
            input=text, capture_output=True, text=True, check=True,
        )  # fmt: skip
        return json.loads(done.stdout)

    return run

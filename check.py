"""Run without Blender or external packages."""

import csv
import hashlib
from pathlib import Path

root = Path(__file__).resolve().parent


def load(name):
    with (root / "data" / (name + ".csv")).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


shots = load("shots")
cams = load("camera")
primary = [c for c in cams if c["Layer"] == "main"]
extra = [c for c in cams if c["Layer"] == "reverse"]
assert len(shots) == 78 and sum(s["No"].isdigit() for s in shots) == 72
assert [int(c["Frame"]) for c in primary] == list(range(5344))
assert [int(c["Frame"]) for c in extra] == list(range(4588, 4618))
assert sum(int(c["Hold"]) for c in primary) == 666
assert len({int(c["Exposure"]) for c in primary}) == 4678
for shot in shots:
    a, b = int(shot["First"]), int(shot["Last"]) + 1
    rows = primary[a:b]
    assert all(int(c["First frame"]) == a and c["Shot"] == shot["Shot"] for c in rows)
    assert len(rows) == int(shot["Frames"])
    assert len({r["Exposure"] for r in rows}) == int(shot["Distinct exposures"])
assert (
    hashlib.sha256((root / "scene/Central.blend").read_bytes()).hexdigest()
    == "aef8f1bf9aeed1342b444eeb5e78cbc2ac85b2ab61bee8ade69a6a2c190747f5"
)
print(
    "Verified Central.blend, 72 picture shots, 5,344 presentation frames and 30 reverse views."
)

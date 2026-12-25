"""Run unchanged M24c validator. Pass the directory with FBaseInput.py and tax_policy.py."""
import csv
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import FBaseInput

candidate = root / "Diagnostics" / "M24c_EDU_Upper_Bound.csv"
with candidate.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    assert tuple(reader.fieldnames) == FBaseInput.COLS
    rows = list(reader)

os.environ.pop("SPE_F_BASE_ALLOW_BOUND", None)
try:
    FBaseInput.load(candidate)
except ValueError as exc:
    assert "SPE_F_BASE_ALLOW_BOUND=ON" in str(exc)
    print("PASS original adapter rejects diagnostic by default")
else:
    raise AssertionError("default validation accepted diagnostic")

os.environ["SPE_F_BASE_ALLOW_BOUND"] = "ON"
result = FBaseInput.load(candidate)
assert result.status_label() == "UPPER_BOUND_DIAGNOSTIC"
assert abs(result.t[rows[0]["category"]]["share"] - 7.0073 / 276.7896) < 1e-15
print("PASS original adapter accepts explicit diagnostic opt-in")
try:
    FBaseInput.validate([{**rows[0], "status": "OBSERVED_BASE"}])
except ValueError as exc:
    assert "overlap_removed" in str(exc)
    print("PASS original adapter rejects relabelled unseparated observation")
else:
    raise AssertionError("diagnostic was accepted as OBSERVED_BASE")

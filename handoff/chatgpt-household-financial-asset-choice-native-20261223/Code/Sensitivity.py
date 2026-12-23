"""Requote demand under one common risk perturbation on committed SQ budgets."""
import sys
from pathlib import Path

import pandas as pd

import hhasset
from NativeHHAsset import MU, SIGMA, WEIGHTS


def main():
    source, out = map(Path, sys.argv[1:])
    base = pd.read_csv(source)
    base = base[base.case == "HH_SQ"]
    high_risk = hhasset.target_weights(hhasset.asset_scores(
        MU, {key: 1.5 * value for key, value in SIGMA.items()}, .005, 2.))
    rows = []
    for r in base.itertuples():
        for name, weights in (("BASE", WEIGHTS), ("RISK_X1_5", high_risk)):
            demand = hhasset.desired_purchases(r.investable, weights, .05)
            rows.extend(dict(year=r.year, sensitivity=name, asset=asset, demand=value,
                             status="ARTIFICIAL_FIXED_BUDGET_DEMAND_ONLY") for asset, value in demand.items())
    pd.DataFrame(rows).to_csv(out, index=False)


if __name__ == "__main__":
    main()

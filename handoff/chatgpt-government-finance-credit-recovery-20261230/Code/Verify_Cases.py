"""Compare accepted outputs across horizon and solver; retain numeric differences."""
from pathlib import Path
import sys

import pandas as pd

root = Path(sys.argv[1])
annual = pd.read_csv(root / "Annual.csv")
frames = {name: data.set_index("year").sort_index() for name, data in annual.groupby("case")}
checks = pd.read_csv(root / "Checks.csv").set_index("case")
records = []
detail = []
for policy in ("SQ", "F", "N3"):
    for label, earlier, later in (
        ("horizon", "GFCR_JOIN55", "GFCR_JOIN75"),
        ("guard_horizon", "GFCR_SAFE55", "GFCR_SAFE75"),
        ("guard_and_hh_bid", "GFCR_JOIN75", "GFCR_SAFE75"),
        ("off_vs_work", "WORK", "GFCR_BASE75"),
        ("claude_replay", "CLAUDE", "GFCR_CLAUDE75"),
        ("anderson_5_15", "GFCR_JOIN55", "GFCR_A15"),
    ):
        before = frames.get(earlier + "_" + policy)
        after = frames.get(later + "_" + policy)
        if before is None or after is None:
            continue
        years = before.index.intersection(after.index)
        pairs = before.select_dtypes("number").columns.intersection(after.select_dtypes("number").columns)
        a, b = before.loc[years, pairs], after.loc[years, pairs]
        deltas = (b - a).abs()
        covered = deltas.notna().any()
        gaps = a.notna().ne(b.notna())
        ranked = deltas.loc[:, covered].max().sort_values(ascending=False)
        for metric in pairs:
            detail.append(dict(compare=label, policy=policy, metric=metric,
                               common_values=int(deltas[metric].count()),
                               availability_differences=int(gaps[metric].sum()),
                               max_abs=deltas[metric].max()))
        left_check = earlier + "_" + policy
        right_check = later + "_" + policy
        records.append(dict(compare=label, policy=policy, common_years=len(years),
                            last_common_year=max(years), numeric_columns=int(covered.sum()),
                            maximum=ranked.iloc[0] if not ranked.empty else None,
                            max_metric=ranked.index[0] if not ranked.empty else None,
                            left_max_evaluations=checks.at[left_check, "c13y_max"] if left_check in checks.index else None,
                            right_max_evaluations=checks.at[right_check, "c13y_max"] if right_check in checks.index else None))
pd.DataFrame(records).to_csv(root / "Compatibility.csv", index=False)
pd.DataFrame(detail).to_csv(root / "Compatibility_Metrics.csv", index=False)

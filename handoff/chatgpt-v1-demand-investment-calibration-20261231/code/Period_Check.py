"""Compare raw annual outputs from the independent 30- and 50-year research runs."""
import argparse
from pathlib import Path

import pandas as pd


FILES = ("Kernel_ON_Annual.csv", "Volume_Measure_Annual.csv",
         "Credit_Annual.csv", "External_Finance_Annual.csv",
         "Price_Volume_Annual.csv", "Government_Market.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    for policy in ("SQ", "F", "N3"):
        short = args.runtime / "runs" / f"X_NEW30_{policy}"
        long = args.runtime / "runs" / f"X_NEW50_{policy}"
        for name in FILES:
            if not (short / name).is_file() or not (long / name).is_file():
                rows.append({"policy": policy, "table": name, "status": "MISSING"})
                continue
            a = pd.read_csv(short / name)
            b = pd.read_csv(long / name)
            b = b.loc[b.year.le(2056)].reset_index(drop=True)
            same_axes = a.columns.equals(b.columns) and a.year.equals(b.year) and a.year.max() == 2056
            row = {"policy": policy, "table": name, "rows": len(a), "same_axes": same_axes}
            if same_axes:
                numbers = a.select_dtypes("number").columns
                delta = (a[numbers] - b[numbers]).abs()
                text_equal = a.drop(columns=numbers).equals(b.drop(columns=numbers))
                na_mask_equal = a.isna().equals(b.isna())
                numeric_equal = delta.fillna(0).eq(0).all().all()
                dtype_equal = a.dtypes.equals(b.dtypes)
                values_equal = numeric_equal and na_mask_equal and text_equal
                row.update(numeric_cells=int(delta.notna().sum().sum()),
                           max_absolute_difference=delta.max().max(),
                           na_mask_equal=na_mask_equal, text_equal=text_equal, dtype_equal=dtype_equal,
                           status="MATCH_VALUES" if values_equal else "DIFFERENT")
            else:
                row["status"] = "DIFFERENT"
            rows.append(row)
    pd.DataFrame(rows).to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

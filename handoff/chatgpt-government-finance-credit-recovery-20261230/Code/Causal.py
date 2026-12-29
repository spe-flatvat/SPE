"""Write event-window evidence from annual accepted values."""
from pathlib import Path
import sys

import pandas as pd

root = Path(sys.argv[1])
annual = pd.read_csv(root / "Annual.csv").set_index(["case", "year"])
print("# 信用停止と決済の年次因果表\n")
print("需要が正で承認がゼロとなる年を停止とした。部分承認、資本保全後の残高、現金支払を別に確認する。金額は兆円。\n")
fmt = lambda v: "—" if pd.isna(v) else f"{v:,.2f}"
for policy in ("SQ", "F", "N3"):
    print(f"## {policy}\n")
    for arm in ("WORK", "CLAUDE", "GFCR_JOIN75", "GFCR_SAFE75"):
        case = f"{arm}_{policy}"
        if case not in annual.index.levels[0]:
            continue
        frame = annual.loc[case]
        stop = frame.loc[frame.nfc_credit_demand.gt(1e-8) & frame.nfc_credit_approval.le(1e-8)]
        fx = frame.loc[frame.row_fx_cash_close.le(1e-8)]
        years = {2055, 2065, 2075}
        for events in (stop, fx):
            if not events.empty:
                year = events.index[0]
                years.update((year-1, year, year+1))
        print(f"**{case}**\n")
        print("| 年 | 企業営業現金 | 政府未払 | 政府から企業への当期支払 | 輸出未収 | 企業借入余地 | 信用需要 | 信用承認 | 銀行資本余力 | ROW外貨枠残 | 審査理由 |")
        print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        keys = ("nfc_cash_operating", "government_unpaid", "government_paid_to_nfc",
                "export_claim_close", "nfc_borrower_room", "nfc_credit_demand",
                "nfc_credit_approval", "bank_capital_room", "row_fx_cash_close")
        for year in sorted(years.intersection(frame.index)):
            row = frame.loc[year]
            reason = row.nfc_bank_screen_reason if pd.notna(row.nfc_bank_screen_reason) else "—"
            print("| " + " | ".join([str(year), *(fmt(row.get(k)) for k in keys), reason]) + " |")
        print()

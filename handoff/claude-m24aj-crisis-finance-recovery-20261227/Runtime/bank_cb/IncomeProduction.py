"""Government compensation and own-account housing contracts for the SQ job."""
import pandas as pd

REVENUE_ITEMS = (
    ("government_dividends_unidentified_payer", 67),
    ("government_quasicorporate_income_unidentified_payer", 68),
    ("government_investment_income_unidentified_payer", 69),
    ("government_land_rent_unidentified_payer", 70),
    ("government_sales_unidentified_payer", 72),
    ("government_fines_unidentified_payer", 77),
    ("government_other_transfer_unidentified_payer", 78),
    ("government_insurance_unidentified_payer", 81),
)


def observed_cells(statistics):
    def read(table, sheet, cell):
        t = pd.read_csv(statistics / f"{table}.csv")
        r = t[t.cell.eq(cell) & t.sheet.eq(sheet) & t.period_basis.eq("FY")]
        if len(r) != 1:
            raise ValueError((table,sheet,cell,len(r)))
        return float(r.iloc[0].value) / 1000
    os_total = read("2024i5_jp", "年度（１）", "AF22")
    os_own = read("2024i5_jp", "年度（１）", "AF23")
    gross_own = read("2024i5_jp", "年度（１）", "AF26")
    cfc_total = read("2024i5_jp", "年度（１）", "AF18")
    rent = read("2024ffm1n_jp", "実数", "AF15")
    gdp = read("2024a1_jp", "年度", "AF15")
    return {"owner_os_share": os_own/os_total, "owner_cfc_share": (gross_own-os_own)/cfc_total,
            "owner_service_ratio": rent/gdp}


def payroll_split(total, aggregate, actual, imputed):
    if not 0 <= total <= aggregate or actual < 0 or imputed < 0 or actual+imputed > aggregate:
        raise ValueError("Government payroll exceeds model compensation or contribution base")
    share = total/aggregate if aggregate else 0.0
    employer, attributed = share*actual, share*imputed
    return total-employer-attributed, employer, attributed


def revenue_shares(raw):
    from io import BytesIO
    from openpyxl import load_workbook

    wb = load_workbook(BytesIO(raw), read_only=True, data_only=True)
    sheet = wb.worksheets[0]
    denominator = sheet["EZ64"].value - sheet["EZ66"].value
    components = {name: sheet[f"EZ{row}"].value for name,row in REVENUE_ITEMS}
    wb.close()
    observed_total = sum(components.values())
    if denominator <= 0 or observed_total - denominator > 0.5:
        raise ValueError("Other revenue components exceed the GFS aggregate beyond source rounding")
    return {item: amount/max(denominator, observed_total) for item,amount in components.items()}

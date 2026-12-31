"""Generate the observed-target table, opening account audit and import price response."""

import argparse
import math
from pathlib import Path

import pandas as pd


ESRI = "https://www.esri.cao.go.jp/jp/esri/archive/e_rnote/e_rnote080/e_rnote072.pdf"
SNA = "https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/gaiyou/pdf/point_20261208.pdf"
QE = "https://www.esri.cao.go.jp/jp/sna/data/data_list/sokuhou/files/2026/qe263_2/pdf/jikei_1.pdf"
YEARBOOK = "https://www.stat.go.jp/data/nenkan/76nenkan/pdf/03.pdf"
BOJ = "https://www.stat-search.boj.or.jp/ssi/mtshtml/ff_q_1.html"


def import_response():
    # Isolated permanent 10% relative price increase. GDP and domestic demand are held fixed.
    shock = math.log1p(0.10)
    fuels = ("mineral_fuel", 0.171986, -0.002409, (0.172695, -0.175121, 0.116953, -0.036201))
    other = ("nonfuel_goods_services", 0.000380, 0.196224, (0.0, -0.109475))
    rows = []
    for product, speed, long_run, direct in [fuels, other]:
        quantity = 0.0
        for quarter in range(1, 21):
            short = direct[quarter - 1] if quarter <= len(direct) else 0.0
            quantity += -speed * (quantity - long_run * shock) + short * shock
            rows.append((product, quarter, 10.0, 100 * math.expm1(quantity),
                         100 * math.expm1(long_run * shock), ESRI))
    return pd.DataFrame(rows, columns=["scope", "quarter", "relative_price_change_pct",
                                       "quantity_change_pct", "equilibrium_change_pct", "source"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verified_sq_run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True)
    ledger = pd.read_csv(args.verified_sq_run / "Opening_BS_Native.csv")
    totals = ledger.groupby(["stage", "instrument"], as_index=False)[
        ["model_asset", "model_liability", "attributed_liability", "observation_added"]
    ].sum(min_count=1)
    totals["asset_less_attributed_liability"] = totals.model_asset - totals.attributed_liability
    totals["status"] = "COUNTERPART_SCOPE"
    totals.loc[totals.instrument.eq("OTHER"), "status"] = "OTHER_COMPOSITE_UNMAPPED"
    totals.to_csv(args.output / "Opening_Accounts.csv", index=False)
    stock_columns = ["model_asset", "model_liability", "attributed_liability"]
    snapshots = ledger.set_index(["stage", "sector", "instrument"])[stock_columns]
    base_close = snapshots.loc["2026_CLOSE_SETTLED"].sort_index()
    next_open = snapshots.loc["2027_OPENING_COMMITTED"].sort_index()
    pd.testing.assert_frame_equal(base_close, next_open, check_exact=True)
    (next_open - base_close).reset_index().to_csv(
        args.output / "Anchor_Roll_Residuals.csv", index=False
    )

    kernel = pd.read_csv(args.verified_sq_run / "Kernel_ON_Annual.csv").set_index("year")
    a = kernel.loc[2026]
    scopes = {
        "HH": "households incl. unincorporated enterprises; verify SNA split",
        "NFC": "nonfinancial corporations; verify intra-sector consolidation",
        "FIN": "financial corporations; map BOJ banks, insurers and other finance",
        "GOV": "government model scope; remove intragovernmental items when consolidating",
        "SS": "social security funds; sub-sector of SNA general government",
        "NPISH": "nonprofit institutions serving households",
        "ROW": "rest of world; reverse perspective for resident external accounts",
        "UNID": "model balancing scope; no SNA institutional-sector equivalent",
        "CLR": "model clearing scope; no SNA institutional-sector equivalent",
    }
    sector_rows = [
        (sector, scope, a[f"NL_{sector}"], a[f"NW_{sector}"], a[f"DEP_{sector}"])
        for sector, scope in scopes.items()
    ]
    pd.DataFrame(sector_rows, columns=[
        "sector", "statistical_mapping_limit", "anchor_net_lending",
        "anchor_net_worth", "anchor_close_deposits"
    ]).to_csv(args.output / "Anchor_Sector_Flows.csv", index=False)
    source = "https://www.esri.cao.go.jp/jp/sna/menu.html"
    stock = ("https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/"
             "2024/sankou/pdf/point_stock20260120.pdf")
    real_q2, real_q3 = 605.5555, 604.3830
    nominal_q2, nominal_q3 = 697.0943, 698.8748
    rows = [
        ("real_gdp", "FY2026 illustration", (real_q2 + 3 * real_q3) / 4, "chain 2020",
         a.real_gdp, "Q4 and next Q1 held at Q3 SAAR", QE),
        ("nominal_gdp", "FY2026 illustration", (nominal_q2 + 3 * nominal_q3) / 4, "nominal",
         a.gdp_nominal, "Q4 and next Q1 held at Q3 SAAR", QE),
        ("potential_gdp", "2026Q2 illustration", real_q2 / 1.0055, "chain 2020 annualised",
         None, "BOJ Q2 gap estimate expressed as a ratio; comparison only", QE),
        ("nominal_gdp", "FY2025", 679.4595, "nominal", a.gdp_nominal, "FY2026 model anchor", SNA),
        ("real_gdp", "FY2025", 599.7398, "chain 2020", a.real_gdp, "FY2026 model anchor", SNA),
        ("nominal_gdp", "2026Q3", 698.9, "seasonally adjusted annual rate", None, "quarterly reference", source),
        ("real_gdp", "2026Q3", 604.4, "chain 2020 seasonally adjusted annual rate", None, "quarterly reference", source),
        ("household_consumption", "FY2025", 299.9884, "chain 2020", None, "anchor consumption is nominal", SNA),
        ("private_residential_investment", "FY2025", 22.8275, "chain 2020", None, "anchor has no modeled formation", SNA),
        ("private_nonresidential_investment", "FY2025", 110.049, "chain 2020", None, "anchor has no modeled formation", SNA),
        ("government_consumption", "FY2025", 122.6682, "chain 2020", None, "anchor outlays require reclassification", SNA),
        ("public_investment", "FY2025", 28.8695, "chain 2020", None, "anchor has no modeled formation", SNA),
        ("exports", "FY2025", 107.4081, "chain 2020", None, "no anchor realized exports series", SNA),
        ("imports", "FY2025", 101.7399, "chain 2020", None, "no anchor realized imports series", SNA),
        ("net_fixed_assets", "CY2024 end", 2065.6, "chain 2020", a.capital_open, "model stock scope differs", stock),
        ("net_fixed_assets", "CY2024 end", 2397.3, "nominal", None, "market valuation", stock),
        ("household_financial_assets", "2026Q1 end", 2406.3427, "nominal", None, "counterpart mapping required", BOJ),
        ("household_financial_assets", "2026Q3 end", 2522.1927, "nominal", None, "after anchor opening", BOJ),
    ]
    pd.DataFrame(rows, columns=["item", "observed_period", "observed_trillion_yen",
                                "valuation", "model_value", "comparison_limit", "source"]).to_csv(
        args.output / "Anchor_Targets.csv", index=False
    )
    capital_open, capital_close = 2316.6, 2397.3
    investment, depreciation = 176.4012, 172.9005
    asset_bridge = {
        "nominal_open": capital_open,
        "nominal_close": capital_close,
        "gross_formation": investment,
        "consumption_of_fixed_capital": depreciation,
        "net_formation": investment - depreciation,
        "holding_other_volume_and_rounding_combined": (
            capital_close - capital_open - investment + depreciation
        ),
        "depreciation_over_opening_pct": 100 * depreciation / capital_open,
        "depreciation_over_average_pct": 200 * depreciation / (capital_open + capital_close),
        "model_2027_first_depreciation_over_opening_pct": (
            100 * kernel.loc[2027, "depreciation_real"] / kernel.loc[2027, "capital_open"]
        ),
        "stock_source": stock,
        "flow_source": YEARBOOK,
    }
    pd.DataFrame([asset_bridge]).to_csv(args.output / "Capital_Bridge.csv", index=False)
    import_response().to_csv(args.output / "Import_Price_Response.csv", index=False)


if __name__ == "__main__":
    main()

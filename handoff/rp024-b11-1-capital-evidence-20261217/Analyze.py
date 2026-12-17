"""Extract public Japanese capital statistics and compare fixed B10 outputs."""
import csv
import json
import math
import re
import sys
import statistics as stats
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "raw"
B10 = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "b10"
YEARS = range(1994, 2025)


def tables(name):
    book = load_workbook(RAW / (name + ".xlsx"), read_only=True, data_only=True)
    result = [[tuple(row) for row in sheet.values] for sheet in book]
    book.close()
    return result


def cell(table, row, column):
    return float(table[row - 1][column - 1]) / 1000


def save(name, rows):
    with (ROOT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for x in rows for k in x)))
        writer.writeheader()
        writer.writerows(rows)


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


gdp, real_gdp = tables("fcm1n")[0], tables("fcm1rn")[0]
flow, sectors, wear = tables("a3")[2], tables("s15")[1], tables("s16")[1]
stocks, real_stocks = tables("ss1"), tables("ss4rn")
matrix_n, matrix_i = tables("ss4n"), tables("s22n")
for t in [gdp, real_gdp, flow, sectors, wear]:
    assert tuple(t[6][1:32]) == tuple(YEARS)
annual, assets, departments = [], [], []
asset_rows = {
    "all": (11, 25), "dwellings": (12, 9), "nonresidential_buildings": (14, 11),
    "structures": (15, 12), "land_improvements": (16, 13), "machinery": (17, 14),
    "ict_equipment": (19, 16), "defence": (21, 18), "cultivated": (22, 19),
    "intellectual_property": (23, 20), "rd": (24, 21), "software": (26, 23),
}
for ix, year in enumerate(YEARS):
    j = ix + 2
    sn, sr = stocks[ix], real_stocks[ix]
    assert str(year) in str(sn[3][1]) and str(year) in str(sr[4][0])
    y, yr = cell(gdp, 48, j), cell(real_gdp, 48, j)
    inv, cfc = cell(flow, 8, j), cell(flow, 9, j)
    k0, nfc, ov, hg, k1 = (cell(sn, 11, k) for k in (2, 3, 5, 6, 9))
    kr = cell(sr, 25, 2)
    prev_kr = None if not ix else cell(real_stocks[ix - 1], 25, 2)
    assert abs(inv - cell(gdp, 23, j)) < .00015
    assert abs(cfc - cell(wear, 21, j)) < .00015
    assert abs(k1 - cell(matrix_n[ix], 25, 2)) < .00015
    assert abs(nfc - inv + cfc) < .00015
    assert abs(k1 - k0 - nfc - ov - hg) < .00025
    if ix:
        assert abs(k0 - annual[-1]["stock_close_trn"]) < .00015
    annual.append(dict(year=year, gdp_nominal_trn=y, gdp_real_2020_chain_trn=yr,
        gfcf_nominal_trn=inv, gfcf_real_2020_chain_trn=cell(real_gdp, 23, j),
        cfc_nominal_trn=cfc, net_formation_nominal_trn=nfc, stock_open_trn=k0,
        stock_close_trn=k1, stock_close_real_2020_chain_trn=kr,
        real_stock_change_trn=kr-prev_kr if ix else None,
        real_stock_growth_pct=100*(kr/prev_kr-1) if ix else None,
        nominal_stock_change_trn=k1-k0, other_volume_trn=ov, nominal_holding_gains_trn=hg,
        gfcf_gdp=inv/y, cfc_gdp=cfc/y, net_formation_gdp=nfc/y,
        stock_close_gdp=k1/y, stock_open_gdp=k0/y, cfc_open_stock_cross_price=cfc/k0,
        formation_cfc=inv/cfc, real_close_stock_gdp_reference=kr/yr))
    for name, (rs, rm) in asset_rows.items():
        i = cell(matrix_i[ix], rm, 2)
        n = cell(sn, rs, 3)
        start = cell(sn, rs, 2)
        ar = cell(sr, rm, 2)
        prev = cell(real_stocks[ix - 1], rm, 2) if ix else None
        assets.append(dict(year=year, asset=name, stock_open_trn=start,
            stock_close_trn=cell(sn, rs, 9), real_stock_close_2020_chain_trn=ar,
            real_stock_growth_pct=100*(ar/prev-1) if prev else None,
            formation_nominal_trn=i, net_formation_nominal_trn=n,
            implied_cfc_nominal_trn=i-n, cfc_open_stock_cross_price=(i-n)/start if start else None,
            other_volume_trn=cell(sn,rs,5), nominal_holding_gains_trn=cell(sn,rs,6)))
    for name, c, ri, rd in [("private", 42, 9, 8), ("public", 43, 16, 15),
                           ("general_government", 9, 20, 19)]:
        i, d = cell(sectors, ri, j), cell(wear, rd, j)
        departments.append(dict(year=year, sector=name, formation_trn=i, cfc_trn=d,
            net_formation_trn=i-d, formation_cfc=i/d, formation_gdp=i/y, cfc_gdp=d/y,
            nominal_stock_close_trn=cell(matrix_n[ix], 25, c),
            real_stock_close_2020_chain_trn=cell(sr, 25, c)))

save("Annual_Statistics.csv",annual)
save("Asset_Statistics.csv",assets)
save("Sector_Statistics.csv",departments)

social = []
for sheet in tables("stock_cy"):
    for row in sheet[4:]:
        if not isinstance(row[0], int) or row[0] < 1994:
            continue
        vals = [v/1e6 if isinstance(v, (int,float)) else None for v in row[2:12]]
        social.append(dict(zip(("year","category","new_and_improvement_nominal_trn",
            "restoration_nominal_trn","earthquake_recovery_nominal_trn","deflator_2015",
            "new_and_improvement_real_trn","restoration_real_trn","earthquake_recovery_real_trn",
            "gross_real_trn","net_real_trn","productive_real_trn"),
            [row[0], sheet[0][0], *vals[:3], row[5], *vals[4:]])))
assert len([r for r in social if r["category"]=="17部門計"]) == 27
save("Social_Capital.csv",social)

stats_fields = ["gfcf_gdp","cfc_gdp","net_formation_gdp","stock_close_gdp",
                "stock_open_gdp","cfc_open_stock_cross_price","formation_cfc"]
summary = []
for start, end in [(1994,1999),(2000,2009),(2010,2019),(2020,2024),(2015,2024),(2024,2024)]:
    selected = [r for r in annual if start <= r["year"] <= end]
    summary.append(dict(start=start,end=end,n=len(selected),
        net_formation_negative_years=sum(r["net_formation_gdp"]<0 for r in selected),
        **{key:stats.mean(r[key] for r in selected) for key in stats_fields}))
save("Period_Statistics.csv",summary)

path_summary = []
for path in ("A_NEGATIVE_M05","C_NEGATIVE_M05","C_BASE_1PCT"):
    flows = read(B10 / f"Capital_{path}_OFF.csv")
    accounts = {(r["policy"],r["year"],r["risk_case"]):r for r in read(B10 / f"Annual_{path}_OFF.csv")}
    assert len(flows) == len(accounts) == 360
    for policy in ("SQ","F","N3"):
        seq = sorted([r for r in flows if r["risk_case"]=="BACKGROUND" and r["policy"]==policy],
                     key=lambda r:int(r["year"]))
        assert [int(r["year"]) for r in seq]==list(range(2026,2056))
        k0=float(seq[0]["capital_open"])
        assert k0==1740 and float(seq[0]["depreciation"])==float(seq[0]["formation"])==0
        ratio, gdp_share, fund_share = [], [], []
        for prev,r in zip(seq,seq[1:]):
            k0r,k1r,i,d,rep,damage = (float(r[k]) for k in
                ("capital_open","capital_close","formation","depreciation","repair","damage"))
            assert math.isclose(k1r,k0r+i-d+rep-damage,abs_tol=1e-8)
            assert math.isclose(d/k0r,.05,abs_tol=1e-10)
            assert math.isclose(k0r,float(prev["capital_close"]),abs_tol=1e-8)
            actual_gdp=float(accounts[policy,r["year"],"BACKGROUND"]["real_gdp_trn"])
            prior_gdp=float(accounts[policy,prev["year"],"BACKGROUND"]["real_gdp_trn"])
            ratio.append(i/d)
            gdp_share.append(i/actual_gdp)
            fund_share.append(float(r["ordinary_funding_cap"])/prior_gdp)
        final=seq[-1]
        y=accounts[policy,"2055","BACKGROUND"]
        c=float(final["capacity"])
        desired=float(final["desired"])
        path_summary.append(dict(path=path,policy=policy,
            mean_formation_cfc_2027_2055=stats.mean(ratio),
            realized_formation_current_gdp_mean=stats.mean(gdp_share),
            actual_funding_cap_prior_gdp_mean=stats.mean(fund_share),
            capital_retained_2055=float(final["capital_close"])/k0,
            capital_close_2055=float(final["capital_close"]),
            desired_2055=desired,capacity_2055=c,real_gdp_2055=float(y["real_gdp_trn"]),
            binding_2055="supply" if c<desired-1e-7 else "demand" if desired<c-1e-7 else "tie"))
save("B10_Peacetime.csv",path_summary)

# SNA-based effective-capital bridge. Current-price opening K and CFC are a
# diagnostic proxy. Multiplying the per-K rate by K/Y recovers CFC/Y.
indexed={(r["year"],r["asset"]):r for r in assets}
bridge=[]
for r in annual:
    year=r["year"]
    for scope in ("all","nonhousing"):
        home=indexed[year,"dwellings"]
        k0=r["stock_open_trn"]-(home["stock_open_trn"] if scope=="nonhousing" else 0)
        inv=r["gfcf_nominal_trn"]-(home["formation_nominal_trn"] if scope=="nonhousing" else 0)
        wear=r["cfc_nominal_trn"]-(home["implied_cfc_nominal_trn"] if scope=="nonhousing" else 0)
        k1=r["stock_close_trn"]-(home["stock_close_trn"] if scope=="nonhousing" else 0)
        y=r["gdp_nominal_trn"]
        bridge.append(dict(year=year,scope=scope,open_k_gdp=k0/y,close_k_gdp=k1/y,
            normal_loss_per_open_k_proxy=wear/k0,formation_gdp=inv/y,
            cfc_gdp=wear/y,net_formation_gdp=(inv-wear)/y,formation_cfc=inv/wear))
save("SNA_Bridge.csv",bridge)

def case(name,k,delta,cap,neutral,rate,basis,interpretation):
    gdp0=580
    return dict(case=name,k0_gdp=k,delta=delta,ordinary_funding_cap_prior_gdp=cap,
        neutral_wanted_to_cap=neutral,formation_to_gdp_for_arithmetic=rate,
        initial_k_trn=gdp0*k,loss_trn=gdp0*k*delta,
        neutral_wanted_trn=gdp0*cap*neutral if cap is not None else None,formation_trn=gdp0*rate,
        net_formation_trn=gdp0*(rate-k*delta),formation_loss_ratio=rate/(k*delta),
        basis=basis,interpretation=interpretation)

candidates=[
    case("B10_control",3,.05,.15,.90,.135,"fixed B10","Neutral fully delivered; synthetic pre-anchor arithmetic"),
    case("neutral_utilization_100",3,.05,.15,1,.15,"B10 prior; upper envelope hypothesis",
        "Separate neutral preference diagnostic; full placement and delivery assumed"),
]
comp=[]
for scope in ("nonhousing","all"):
    for first,last in [(2024,2024),(2020,2024),(2015,2024)]:
        group=[r for r in bridge if r["scope"]==scope and first<=r["year"]<=last]
        k=stats.mean(r["open_k_gdp"] for r in group)
        cfc_gdp=stats.mean(r["cfc_gdp"] for r in group)
        delta=cfc_gdp/k
        formation=stats.mean(r["formation_gdp"] for r in group)
        comp.append(dict(scope=scope,first=first,last=last,k0_gdp=k,delta=delta,
            formation_gdp=formation,cfc_gdp=cfc_gdp,net_gdp=formation-cfc_gdp,
            formation_cfc=formation/cfc_gdp))
        candidates.append(case(f"{scope}_{first}_{last}_envelope90",k,delta,formation/.9,.9,formation,
            f"SNA {scope} {first}-{last}; cap and preference jointly assumed",
            "Macro-ratio stress. Assumes equal lag/current GDP, unconstrained margin, 100% delivery; verify model scope first"))
        if scope=="nonhousing" and first==2020:
            candidates.append(case("nonhousing_retention_normalized_K3",3,delta,.15,.90,.135,
                "SNA nonhousing 2020-2024 loss proxy at fixed B10 K/Y; other settings held",
                "Isolated loss sensitivity; requires explicit separate funding cap input"))
            candidates.append(case("initial_scope_only_nh",k,.05,.15,.90,.135,
                "SNA nonhousing K/Y; B10 other settings held",
                "Requires separate envelope and fixed legacy exposure in future sensitivity"))
            candidates.append(case("linked_envelope_at_nh_scale",k,delta,k*delta,.90,.90*k*delta,
                "SNA nonhousing K/Y and loss proxy; B10 cap linkage retained",
                "Coupled control: neutral shortfall of 10% of loss is imposed algebraically"))
            candidates.append(case("nonhousing_2020_2024_observed_only",k,delta,None,None,formation,
                "SNA excluding dwellings; does not identify envelope or desired orders",
                "Observational target only; unavailable values remain null"))
save("B10_Comparison.csv",[dict(scope="B10_neutral",first=2026,last=2026,k0_gdp=3,delta=.05,
    formation_gdp=.135,cfc_gdp=.15,net_gdp=-.015,formation_cfc=.9),*comp])
save("Calibration_Candidates.csv",candidates)
(ROOT/"Calibration_Candidates.json").write_text(json.dumps({
    "status":"sensitivity_candidates_only","anchor_real_gdp_trn":580,"anchor_nominal_gdp_trn":600,
    "unchanged_for_future_diagnostic":["legacy disaster exposure","reconstruction input","price references",
      "policy rules","2026 fixed anchor","supply elasticity","B10 weakness and expansion responses initially"],
    "not_identified":["ex ante funding cap","neutral wanted-to-cap ratio","delivery rate",
      "weakness and expansion coefficients","production services elasticity","independent disaster exposure"],
    "required_inputs":["independent cap when varying K or depreciation","consistent asset scope",
      "lag/current GDP basis","budget decision and execution data","orders and delivery by asset",
      "gross investment net of already embedded recovery where applicable"],
    "cases":candidates},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")

print("SNA calendar-year 1994–2024: 31 years; identity, vintage and cross-table checks PASS")
print("Assets", len(assets),"sectors",len(departments),"social",len(social))
print("B10 fixed OFF rows",1080,"peacetime summaries",len(path_summary),"stock-flow checks PASS")
print("Candidates",len(candidates),"synthetic arithmetic only")

# The later expenditure release uses its own vintage. Keep both vintages visible.
qe = {}
for name, gross_col in (("m",24),("j",27)):
    with (RAW/f"gaku-{name}cy2632.csv").open(encoding="cp932",newline="") as f:
        table=list(csv.reader(f))
    assert "Gross Fixed" in table[5][gross_col]
    for row in table:
        if row and re.fullmatch(r"20(2[0-5])/1-12\.",row[0]):
            year=int(row[0][:4])
            qe.setdefault(year,{})[name]=tuple(float(row[i].replace(",",""))/1000 for i in (1,gross_col))
vintage=[]
for year,v in sorted(qe.items()):
    n,i=v["m"]
    r,ri=v["j"]
    old=annual[year-1994] if year<=2024 else {}
    vintage.append(dict(year=year,gdp_nominal_trn=n,gfcf_nominal_trn=i,gfcf_gdp=i/n,
        gdp_real_chain_trn=r,gfcf_real_chain_trn=ri,
        old_vintage_gdp_nominal_trn=old.get("gdp_nominal_trn"),
        old_vintage_gfcf_nominal_trn=old.get("gfcf_nominal_trn"),
        old_vintage_cfc_nominal_trn=old.get("cfc_nominal_trn")))
assert len(vintage)==6
save("Expenditure_2026-12-08.csv",vintage)
print("Separate expenditure vintage: 2020–2025, 6 rows; no mixed-vintage ratios")

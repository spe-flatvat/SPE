"""Peacetime (no reconstruction) issuance-constraint frames on the fixed C4.2 / C4.3 central conditional account.
Usage: python3 -I Peacetime_Frames.py REPO PIN_DIR OUT_DIR
  REPO = git checkout containing commit ceb73d8a (C4.3) ; reads fixed GFS_FIXED_{A,C}.csv (C4.2 control series) and GFS_{A,C}.csv (C4.3 combined).
Accounting overlay only (no macro/GDP/tax feedback), same semantics as Work fiscal dynamics A_DEFICIT_ONLY (commit 656fe2b9 / Claude overlay baff8cfa):
  B_t = fixed conditional balance - (r'*D_open - r*Dfix_open) + (y*A_open - y*Afix_open)      (dynamic interest on the overlay's own OPENING stocks)
  need_t = max(0,-B_t);  issue_t = min(need_t, cap_t);  uncovered_t = need_t - issue_t;  surplus (B>0) is left unallocated (current OFF behaviour)
  D_close = D_open + issue ;  A_close = A_open (no asset flows)
Frames differ ONLY in cap_t (nominal trn yen, applied to CENTRAL net new financing):
  FIXED     29.584 every year (current common cap; control, must equal Work A_DEFICIT_ONLY byte-for-byte on the shared columns)
  GDP_LINK  k0 * nominal_GDP_t , k0 = 29.584/600 (equal to FIXED in 2026, then scales with nominal GDP)
  REF_FY19  6.570% of nominal GDP_t   (observed FY2019 settled new bonds / SNA nominal GDP)   normal-time reference ratio
  REF_FY21  10.391% of nominal GDP_t  (observed FY2021 settled)                               second pandemic year reference ratio
  REF_FY20  20.146% of nominal GDP_t  (observed FY2020 settled)                               demand-collapse peak reference ratio
  CAPOFF    no cap: diagnostic of REQUIRED financing (never a prediction that the market would supply it)
Rate sensitivity: borrowing rate +1pp / +2pp (assets yield unchanged), same as the fixed Work/Claude convention (exogenous shift)."""
import csv
import io
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from Fiscal_Overlay import VARIANTS, load_unit_rows, simulate  # noqa: E402  (byte-identical copy of the Claude audit overlay)

REPO, OUT = Path(sys.argv[1]), Path(sys.argv[3])
C43 = "ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714"
H43 = "handoff/chatgpt-c4-3-household-correction-20261209/"
REPS = (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05"))
YEARS = list(range(2026, 2056))
REF = {r["label"]: float(r["ratio_pct_gdp"]) for r in csv.DictReader(open(OUT / "Reference_Ratios.csv", encoding="utf-8"))}
K0 = 29.584 / 600.0
FRAMES = {"FIXED": lambda g: 29.584, "GDP_LINK": lambda g: K0 * g, "REF_FY19": lambda g: REF["OBS_FY2019_ACTUAL"] / 100 * g,
          "REF_FY21": lambda g: REF["OBS_FY2021_ACTUAL"] / 100 * g, "REF_FY20": lambda g: REF["OBS_FY2020_ACTUAL"] / 100 * g, "CAPOFF": lambda g: float("inf")}
SHIFTED = ("FIXED", "GDP_LINK", "CAPOFF")


def blob(path):
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"{C43}:{H43}{path}"]).decode("utf-8-sig")


def simulate_cap(d, caps, shift):
    """Deficit-only overlay with a per-year cap list (cap_t). Mirrors Fiscal_Overlay.simulate for variant A_DEFICIT_ONLY (s=None)."""
    r, y = d["r"], d["y"]
    D, A, out = d["dopen"][0], d["aopen"][0], []
    for i, yr in enumerate(d["years"]):
        ip_delta = (r + shift) * D - r * d["dopen"][i]
        ir_delta = y * A - y * d["aopen"][i]
        B = d["b"][i] - ip_delta + ir_delta
        need = max(0.0, -B)
        issue = min(need, caps[i])
        Dc = D + issue
        out.append(dict(year=yr, balance=B, need=need, net_issuance=issue, uncovered=need - issue, undisposed_surplus=max(0.0, B), debt_open=D, debt_close=Dc,
                        assets_close=A, net_interest=d["pb"][i] - B, cap=caps[i]))
        D = Dc
    return out


rows, groups = [], defaultdict(list)
for label, suffix in (("C42_FIXED", "_FIXED"), ("C43_COMBINED", "")):
    for cond in "AC":
        for r in csv.DictReader(io.StringIO(blob(f"GFS{suffix}_{cond}.csv"))):
            if r["scope"] == "CENTRAL" and (cond, r["path"]) in REPS:
                groups[label, cond, r["path"], r["policy"]].append(r)
control = {}
for (label, cond, path, pol), rs in sorted(groups.items()):
    d = load_unit_rows({"CENTRAL": rs})["CENTRAL"]
    assert d["years"] == YEARS and abs(d["cap"] - 29.584) < 1e-12
    # control: constant list must equal the shared overlay
    ref = simulate(YEARS, d["b"], d["dopen"], d["aopen"], d["dclose"], d["dopen"][0], d["aopen"][0], d["r"], d["y"], d["cap"], VARIANTS["A_DEFICIT_ONLY"])
    mine = simulate_cap(d, [29.584] * 30, 0.0)
    control[label, cond, path, pol] = max(abs(a[k] - b[k2]) for a, b in zip(ref, mine) for k, k2 in (("debt_close", "debt_close"), ("net_issuance", "net_issuance"), ("balance", "balance")))
    assert control[label, cond, path, pol] < 1e-9
    gdp = d["gdp"]
    for frame, fn in FRAMES.items():
        for shift in ((0.0, 0.01, 0.02) if frame in SHIFTED else (0.0,)):
            caps = [fn(g) for g in gdp]
            sim = simulate_cap(d, caps, shift)
            cum_unc = 0.0
            for i, s in enumerate(sim):
                cum_unc += s["uncovered"]
                rows.append(dict(series=label, condition=cond, path=path, policy=pol, frame=frame, shift_pp=100 * shift, year=s["year"], nominal_gdp=gdp[i],
                                 cap_nominal=("" if caps[i] == float("inf") else caps[i]), cap_pct_gdp=("" if caps[i] == float("inf") else 100 * caps[i] / gdp[i]),
                                 balance=s["balance"], need=s["need"], net_issuance=s["net_issuance"], uncovered=s["uncovered"], cumulative_uncovered=cum_unc,
                                 undisposed_surplus=s["undisposed_surplus"], debt_open=s["debt_open"], debt_close=s["debt_close"], assets_close=s["assets_close"],
                                 net_interest=s["net_interest"], need_pct_gdp=100 * s["need"] / gdp[i], issuance_pct_gdp=100 * s["net_issuance"] / gdp[i],
                                 debt_close_pct_gdp=100 * s["debt_close"] / gdp[i], net_interest_pct_gdp=100 * s["net_interest"] / gdp[i]))


def dump(path, rs):
    fields = list(dict.fromkeys(k for r in rs for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows({k: (round(v, 9) if isinstance(v, float) else v) for k, v in r.items()} for r in rs)


dump(OUT / "Peacetime_Frames_Annual.csv", rows)
# summary per case x frame x shift
by = defaultdict(list)
for r in rows:
    by[r["series"], r["condition"], r["path"], r["policy"], r["frame"], r["shift_pp"]].append(r)
summ = []
for k, rs in sorted(by.items()):
    rs.sort(key=lambda r: r["year"])
    unc = [r for r in rs if r["uncovered"] > 1e-9]
    pk = max(rs, key=lambda r: r["need"])
    last = rs[-1]
    summ.append(dict(series=k[0], condition=k[1], path=k[2], policy=k[3], frame=k[4], shift_pp=k[5], uncovered_years=len(unc),
                     first_uncovered_year=(unc[0]["year"] if unc else "none"), cumulative_uncovered=last["cumulative_uncovered"],
                     peak_need=pk["need"], peak_need_year=pk["year"], peak_need_pct_gdp=max(r["need_pct_gdp"] for r in rs),
                     cumulative_issuance=sum(r["net_issuance"] for r in rs), debt_2055=last["debt_close"], debt_2055_pct_gdp=last["debt_close_pct_gdp"],
                     net_interest_2055=last["net_interest"], net_interest_2055_pct_gdp=last["net_interest_pct_gdp"],
                     years_with_surplus_unallocated=sum(1 for r in rs if r["undisposed_surplus"] > 1e-9),
                     rate_headroom_pp_2026=("" if rs[0]["cap_nominal"] == "" else 100 * (float(rs[0]["cap_nominal"]) - rs[0]["need"]) / rs[0]["debt_open"]),
                     min_rate_headroom_pp=("" if rs[0]["cap_nominal"] == "" else min(100 * (float(r["cap_nominal"]) - r["need"]) / r["debt_open"] for r in rs))))
dump(OUT / "Peacetime_Frames_Summary.csv", summ)
json.dump(dict(control_max_abs_diff_vs_shared_overlay=max(control.values()), cases=len(control)), open(OUT / "Peacetime_Control.json", "w"), indent=1)
print("rows", len(rows), "summary", len(summ), "control max diff", max(control.values()))

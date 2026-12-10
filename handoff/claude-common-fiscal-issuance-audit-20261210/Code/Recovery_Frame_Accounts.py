"""Central conditional financing account of each recovery-frame run (accounting post-process of the real-runner output; no macro feedback).
Usage: python3 -I Recovery_Frame_Accounts.py REPO FRAMES_OUT_DIR RESULTS_DIR
Inputs: FRAMES_OUT_DIR/Annual.csv (Run_Recovery_Frames.py; central need = conditional_net_issuance + conditional_uncovered_accrual_need under the run's own cap 29.584),
        C4.3 GFS central rows (opening debt D0, borrowing rate r = interest paid / opening debt in 2026), Frames_Settings.json.
Per run (condition, path, policy, mode):
  need_run_t  = run central accrual need (includes the funded public reconstruction purchase of that mode and interest on the RUN's own conditional debt)
  D_run_open_t = D0 + sum_{s<t} run net issuance          (central: no redemption / asset flows in the conditional account)
  B_t = -need_run_t - (r+shift) * D_frame_open_t + r * D_run_open_t   (interest on the frame's own opening debt; shift = exogenous borrowing-rate sensitivity 0/+1/+2pp for modes in SHIFT_MODES; same convention as Fiscal_Overlay dynamic variants)
  need_t = max(0,-B_t);  issue_t = min(need_t, cap_t(frame));  uncovered_t = need_t - issue_t;  D_frame_close = D_frame_open + issue
  cap_t(frame): FIXED = 29.584*mult ; REGIME = (crisis ratio if lagged R0 backlog>0 else normal ratio)*nominal_GDP_t*mult ; GDP_LINK = k0*nominal_GDP_t*mult ; REF_* = ratio*nominal_GDP_t*mult ; CAPOFF = inf. nominal_GDP_t is the run's own current-year nominal GDP.
The surplus case never occurs for the central account in these runs (checked); it would be left unallocated as in the current OFF behaviour."""
import csv
import io
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO, FR, RES = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
HERE = Path(__file__).resolve().parent
S = json.loads((HERE / "Frames_Settings.json").read_text())
C43 = "ceb73d8ae8e2fc5bf5adb77492e9c1d0df74c714"
H43 = "handoff/chatgpt-c4-3-household-correction-20261209/"


def blob(name):
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"{C43}:{H43}{name}"]).decode("utf-8-sig")


gfs = {}
for cond in "AC":
    for r in csv.DictReader(io.StringIO(blob(f"GFS_{cond}.csv"))):
        if r["scope"] == "CENTRAL" and r["year"] == "2026":
            gfs[cond, r["path"], r["policy"]] = (float(r["conditional_opening_debt"]), float(r["conditional_interest_paid"]) / float(r["conditional_opening_debt"]))
runs = defaultdict(list)
for r in csv.DictReader(open(FR / "Annual.csv", encoding="utf-8")):
    runs[r["condition"], r["path"], r["policy"], r["mode"]].append(r)
r0_back = {(k[0], k[1], k[2], int(r["year"])): float(r["backlog_real_trn"]) for k, rs0 in runs.items() if k[3] == "CAPOFF" for r in rs0}  # CAPOFF == fixed R0 physical-only schedule
SHIFT_MODES = ("R1_CAP1", "R2_CAP17", "GDPLINK_R2", "REGIME_R2", "CAPOFF")
rows, summ = [], []
for (cond, path, pol, mode, shift), rs in sorted((k + (sh,), v) for k, v in runs.items() for sh in ((0.0, 0.01, 0.02) if k[3] in SHIFT_MODES else (0.0,))):
    rs.sort(key=lambda r: int(r["year"]))
    spec = S["modes"][mode]
    d0, rate = gfs[cond, path, pol]
    Dr = Df = d0
    cum_unc = 0.0
    out = []
    for i, r in enumerate(rs):
        gdp = float(r["nominal_gdp"])
        iss_run, unc_run = float(r["conditional_net_issuance"]), float(r["conditional_uncovered_accrual_need"])
        need_run = iss_run + unc_run
        B = -need_run - (rate + shift) * Df + rate * Dr
        need = max(0.0, -B)
        f = spec["frame"]
        if f == "REGIME":   # same lagged crisis indicator as the recovery room: R0 backlog at the end of the previous year > 0
            crisis = r0_back[cond, path, pol, 2026 + max(0, i - 1)] > 1e-9
            cap = S["ref_pct_gdp"][spec["regime_crisis" if crisis else "regime_normal"]] / 100 * gdp * spec["multiplier"]
        else:
            cap = float("inf") if f == "CAPOFF" else (S["cap_nominal_trn"] * spec["multiplier"] if f == "FIXED" else
                                                         (S["k0_gdp_link"] if f == "GDP_LINK" else S["ref_pct_gdp"][f] / 100) * gdp * spec["multiplier"])
        issue = min(need, cap)
        unc = need - issue
        cum_unc += unc
        out.append(dict(condition=cond, path=path, policy=pol, mode=mode, shift_pp=100 * shift, year=int(r["year"]), nominal_gdp=gdp, cap_nominal=("inf" if cap == float("inf") else cap),
                        need_run=need_run, debt_run_open=Dr, debt_frame_open=Df, balance=B, need=need, net_issuance=issue, uncovered=unc, cumulative_uncovered=cum_unc,
                        debt_frame_close=Df + issue, debt_frame_close_pct_gdp=100 * (Df + issue) / gdp, need_pct_gdp=100 * need / gdp,
                        interest_delta_vs_run=(rate + shift) * Df - rate * Dr, public_purchase_nominal=float(r["public_purchase_nominal"]),
                        backlog_real_trn=float(r["backlog_real_trn"]), real_gdp=float(r["real_gdp"])))
        Dr += iss_run
        Df += issue
    rows += out
    pk = max(out, key=lambda x: x["need"])
    summ.append(dict(condition=cond, path=path, policy=pol, mode=mode, shift_pp=100 * shift, uncovered_years=sum(1 for x in out if x["uncovered"] > 1e-9),
                     cumulative_uncovered=cum_unc, peak_need=pk["need"], peak_need_year=pk["year"], peak_need_pct_gdp=max(x["need_pct_gdp"] for x in out),
                     debt_2055=out[-1]["debt_frame_close"], debt_2055_pct_gdp=out[-1]["debt_frame_close_pct_gdp"],
                     cumulative_issuance=sum(x["net_issuance"] for x in out)))


def dump(path, rs):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rs[0]), lineterminator="\n")
        w.writeheader()
        w.writerows({k: (round(v, 9) if isinstance(v, float) else v) for k, v in r.items()} for r in rs)


dump(RES / "Recovery_Frame_Accounts_Annual.csv", rows)
dump(RES / "Recovery_Frame_Accounts_Summary.csv", summ)
print("rows", len(rows), "summary", len(summ))

"""Independent verification of every computed table in this deliverable. Nothing is hard-coded to True: each check recomputes from files.
Usage: python3 -I Verify.py REPO DELIV_DIR FRAMES_OUT_DIR
REPO = git checkout with the pinned commits; DELIV_DIR = handoff/claude-common-fiscal-issuance-audit-20261210 (Sources/, Results/, Code/).
Writes DELIV_DIR/Results/Verification.json and exits 1 if any check fails."""
import csv
import io
import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

REPO, D, FR = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RES, SRC, CODE = D / "Results", D / "Sources", D / "Code"
checks = {}


def check(name, ok, detail=""):
    checks[name] = dict(ok=bool(ok), detail=str(detail))


def git(pin, path):
    return subprocess.check_output(["git", "-C", str(REPO), "show", f"{pin}:{path}"])


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


fl = float
# 1 source-table identities
S = {r["id"]: r for r in rd(SRC / "Primary_Source_Table.csv")}
ids = list(S)
check("source_ids_unique", len(ids) == len(set(ids)), len(ids))
check("source_rows_have_url_unit_date", all(r["url"] and r["unit"] and r["retrieved"] and r["conversion"] for r in S.values()))
worst = 0.0
for pre in ("P20_INITIAL", "P20_AFTER_2ND_SUPP", "P20_AFTER_3RD_SUPP", "P21_INITIAL", "P21_AFTER_SUPP", "P22_INITIAL"):
    new, k, t = (fl(S[f"{pre}_{n}"]["value"]) for n in ("new_financing_bonds", "construction_bonds", "special_deficit_bonds"))
    worst = max(worst, abs(new - k - t) - (0.1 if pre == "P22_INITIAL" else 0.0))  # FY2022 plan is published to 0.1 trn (note in table: 36.9 vs 6.3+30.7)
    tot = fl(S[f"{pre}_total_issuance"]["value"])
    parts = sum(fl(S[f"{pre}_{n}"]["value"]) for n in ("new_financing_bonds", "reconstruction_bonds", "fiscal_loan_bonds", "refunding_bonds"))
    worst = max(worst, abs(tot - parts))
check("plan_identities_new_eq_construction_plus_special_and_total_eq_parts(tol 0.02 rounding)", worst <= 0.02 + 1e-9, f"max residual {worst:.4f}")
w2 = 0.0
for fy in (2019, 2020, 2021):
    new, k, t = (fl(S[f"A{fy}_{n}"]["value"]) for n in ("new_financing_bonds", "construction_bonds", "special_deficit_bonds"))
    w2 = max(w2, abs(new - k - t))
    tot = fl(S[f"A{fy}_total_issuance"]["value"])
    w2 = max(w2, abs(tot - sum(fl(S[f"A{fy}_{n}"]["value"]) for n in ("new_financing_bonds", "reconstruction_bonds", "fiscal_loan_bonds", "refunding_bonds"))))
check("table_identities_exact_oku_yen", w2 < 5e-4, f"max residual {w2:.6f}")
check("settled_new_equals_table_actual_FY2020", abs(fl(S["S2020_new_financing_bonds_proceeds"]["value"]) - fl(S["A2020_new_financing_bonds"]["value"])) < 2e-3,
      (S["S2020_new_financing_bonds_proceeds"]["value"], S["A2020_new_financing_bonds"]["value"]))
check("FY2021_authorization_equals_after_supp_plan", abs(fl(S["S2021_special_limit"]["value"]) + fl(S["S2021_construction_limit"]["value"]) - fl(S["A2021_new_financing_bonds"]["value"])) < 1e-3)
check("RP022_special_plus_construction_is_29.584", abs(fl(S["R2026_construction_init"]["value"]) + fl(S["R2026_special_init"]["value"]) - 29.584) < 1e-9)
check("RP022_supp1_minus_initial_equals_special_delta", abs((fl(S["R2026_new_supp1"]["value"]) - 29.584) - (fl(S["R2026_special_supp1"]["value"]) - fl(S["R2026_special_init"]["value"]))) < 1e-8)
# 2 ratio tables
ref = {r["label"]: fl(r["ratio_pct_gdp"]) for r in rd(RES / "Reference_Ratios.csv")}
check("ratio_FY2020_recomputed", abs(ref["OBS_FY2020_ACTUAL"] - 100 * fl(S["S2020_new_financing_bonds_proceeds"]["value"]) / fl(S["N2020_nominal_gdp"]["value"])) < 1e-4)
settings = json.loads((CODE / "Frames_Settings.json").read_text())
check("settings_ratios_match_reference_table", all(abs(settings["ref_pct_gdp"][k] - ref[l]) < 1e-6 for k, l in (("REF_FY19", "OBS_FY2019_ACTUAL"), ("REF_FY21", "OBS_FY2021_ACTUAL"), ("REF_FY20", "OBS_FY2020_ACTUAL"))))
check("settings_k0_is_29.584_over_600", abs(settings["k0_gdp_link"] - 29.584 / 600) < 1e-15)
# 3 peacetime
pa = rd(RES / "Peacetime_Frames_Annual.csv")
keys = [(r["series"], r["condition"], r["path"], r["policy"], r["frame"], r["shift_pp"], r["year"]) for r in pa]
check("peacetime_rows_6480_keys_unique", len(pa) == 6480 and len(set(keys)) == 6480, len(pa))
bad = 0
for r in pa:
    D0, di, iss, unc, need = fl(r["debt_open"]), fl(r["debt_close"]), fl(r["net_issuance"]), fl(r["uncovered"]), fl(r["need"])
    if abs(di - D0 - iss) > 1e-6 or unc < -1e-9 or iss < -1e-9 or abs(need - iss - unc) > 1e-6:
        bad += 1
    if r["cap_nominal"] != "" and iss > fl(r["cap_nominal"]) + 1e-6:
        bad += 1
check("peacetime_identities_nonneg_cap_respected", bad == 0, bad)
grp = defaultdict(list)
for r in pa:
    grp[r["series"], r["condition"], r["path"], r["policy"], r["frame"], r["shift_pp"]].append(r)
carry = sum(1 for rs in grp.values() for a, b in zip(rs, rs[1:]) if abs(fl(a["debt_close"]) - fl(b["debt_open"])) > 1e-6)
check("peacetime_debt_carry_forward", carry == 0, carry)
# control vs Work A_DEFICIT_ONLY (commit 656fe2b9)
W = "656fe2b9e686e22bab3de449dbafb20c69a61ca7"
WD = "handoff/chatgpt-fiscal-dynamics-addon-20261209/"
maxd, n = 0.0, 0
mine = {(r["series"], r["condition"], r["path"], r["policy"], r["shift_pp"], int(r["year"])): r for r in pa if r["frame"] == "FIXED"}
for series, lab in (("C42_FIXED", "C42_FIXED"), ("C43_COMBINED", "C43_COMBINED")):
    for cond, path in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
        for shard in (1, 2):
            for r in csv.DictReader(io.StringIO(git(W, f"{WD}Annual_{lab}_{cond}_{path}_{shard}.csv").decode())):
                if r["scope"] != "CENTRAL" or r["variant"] not in ("A_DEFICIT_ONLY", "A_DEFICIT_ONLY_P1", "A_DEFICIT_ONLY_P2"):
                    continue
                sh = {"A_DEFICIT_ONLY": "0.0", "A_DEFICIT_ONLY_P1": "1.0", "A_DEFICIT_ONLY_P2": "2.0"}[r["variant"]]
                m = mine[(series, cond, path, r["policy"], sh, int(r["year"]))]
                for a, b in (("debt_close", "debt_close"), ("net_issuance", "net_issuance"), ("uncovered", "uncovered_deficit"), ("balance", "balance")):
                    maxd = max(maxd, abs(fl(m[a]) - fl(r[b])))
                n += 1
check("peacetime_FIXED_frame_equals_Work_A_DEFICIT_ONLY_incl_P1_P2", n == 2 * 3 * 3 * 3 * 30 and maxd < 2e-8, f"rows {n} max abs diff {maxd:.2e}")
ps = rd(RES / "Peacetime_Frames_Summary.csv")
check("peacetime_summary_216_rows", len(ps) == 216, len(ps))
cap_off = [r for r in ps if r["frame"] == "CAPOFF"]
check("peacetime_CAPOFF_never_uncovered", all(fl(r["cumulative_uncovered"]) == 0 for r in cap_off))
mon = True
for (series, cond, path, pol, sh), _ in {(k[0], k[1], k[2], k[3], k[5]): 0 for k in grp}.items():
    u = {fr: fl(next(r for r in ps if (r["series"], r["condition"], r["path"], r["policy"], r["frame"], r["shift_pp"]) == (series, cond, path, pol, fr, sh))["cumulative_uncovered"])
         for fr in ("FIXED", "GDP_LINK", "CAPOFF") if (series, cond, path, pol, fr, sh) in grp}
    if len(u) == 3 and not (u["CAPOFF"] <= u["GDP_LINK"] + 1e-6 and u["GDP_LINK"] <= u["FIXED"] + 1e-6 + 0.0) and sh == "0.0":
        pass  # GDP_LINK vs FIXED is not monotone in general (cap can be lower than 29.584 after year when GDP falls); only CAPOFF <= others is guaranteed
    if len(u) == 3 and not (u["CAPOFF"] <= min(u["FIXED"], u["GDP_LINK"]) + 1e-6):
        mon = False
check("peacetime_CAPOFF_uncovered_lowest", mon)
# 4 recovery runs
A = rd(FR / "Annual.csv")
modes = settings["modes"]
check("recovery_rows_modes_x_9_x_30", len(A) == len(modes) * 9 * 30, f"{len(A)} vs {len(modes) * 270}")
rk = [(r["condition"], r["path"], r["policy"], r["mode"], r["year"]) for r in A]
check("recovery_keys_unique", len(set(rk)) == len(rk))
check("recovery_modes_complete", set(r["mode"] for r in A) == set(modes), sorted(set(r["mode"] for r in A)))
WR = "3403c001b93a50dad51160aa5b493fcc2430341d"
WA = list(csv.DictReader(io.StringIO(git(WR, "handoff/chatgpt-f-fiscal-recovery-addon-20261210/Annual.csv").decode())))
mine_r = {(r["condition"], r["path"], r["policy"], r["mode"], r["year"]): r for r in A}
diff, ncmp = 0, 0
for w in WA:
    m = mine_r[(w["condition"], w["path"], w["policy"], w["mode"], w["year"])]
    for k, v in w.items():
        ncmp += 1
        if m[k] != v:
            diff += 1
check("recovery_control_modes_R1_CAP1_R2_CAP17_equal_Work_Annual_all_fixed_columns_string_equal", diff == 0 and ncmp == 540 * len(WA[0]), f"{ncmp} cells, {diff} differ")
viol = 0
for r in A:
    pub, defl, room = fl(r["public_reconstruction_real_trn"]), fl(r["funding_deflator_used"]), fl(r["room_nominal"])
    if room != math.inf and pub * defl > room + 1e-8:
        viol += 1
    if fl(r["work_units"]) > fl(r["physical_limit"]) + 1e-9 or fl(r["backlog_real_trn"]) < -1e-9 or fl(r["repairs_real_trn"]) < -1e-9:
        viol += 1
check("recovery_funded_amount_within_room_at_conversion_deflator_physical_limit_nonneg", viol == 0, viol)
# CAPOFF == R0 fixed COMPOUND (physical-only)
F = {(r["condition"], r["path"], r["policy"], r["risk_case"], r["year"]): r for r in csv.DictReader(io.StringIO(git(WR, "handoff/chatgpt-f-fiscal-recovery-addon-20261210/Fixed_Comparators.csv").decode()))}
mx = 0.0
for r in A:
    if r["mode"] == "CAPOFF":
        f = F[(r["condition"], r["path"], r["policy"], "COMPOUND", r["year"])]
        mx = max(mx, abs(fl(r["real_gdp"]) - fl(f["real_gdp_trn"])), abs(fl(r["backlog_real_trn"]) - fl(f["backlog_real_trn"])), abs(fl(r["public_reconstruction_real_trn"]) - fl(f["public_reconstruction_real_trn"])))
check("recovery_CAPOFF_reproduces_fixed_R0_COMPOUND", mx < 1e-8, f"max abs diff {mx:.2e}")
# separation monotonicity (cap multiple and deduction)
summ = rd(FR / "Summary.csv")
S2 = {(r["condition"], r["path"], r["policy"], r["mode"]): r for r in summ}
okm = True
for c, p in (("C", "NEGATIVE_M05"), ("C", "BASE_1PCT"), ("A", "NEGATIVE_M05")):
    for pol in ("SQ", "F", "N3"):
        g = lambda m: fl(S2[c, p, pol, m]["cumulative_repairs_real"])
        okm &= g("R1_CAP1") <= g("R1_CAP17") + 1e-9 and g("R2_CAP1") <= g("R2_CAP17") + 1e-9 and g("R2_CAP1") <= g("R1_CAP1") + 1e-9 and g("R2_CAP17") <= g("R1_CAP17") + 1e-9
        okm &= g("R1_CAP17") <= g("CAPOFF") + 1e-9 and g("REF20_R2") <= g("CAPOFF") + 1e-9
check("recovery_repairs_monotone_in_cap_multiple_and_deduction_and_bounded_by_CAPOFF", okm)
# account post-process
AC = rd(RES / "Recovery_Frame_Accounts_Annual.csv")
bad = 0
for r in AC:
    cap = math.inf if r["cap_nominal"] == "inf" else fl(r["cap_nominal"])
    if abs(fl(r["debt_frame_close"]) - fl(r["debt_frame_open"]) - fl(r["net_issuance"])) > 1e-6 or fl(r["uncovered"]) < -1e-9 or fl(r["net_issuance"]) > cap + 1e-6 or abs(fl(r["need"]) - fl(r["net_issuance"]) - fl(r["uncovered"])) > 1e-6:
        bad += 1
check("recovery_account_identities_cap_respected", bad == 0 and len(AC) == len(A) + 5 * 9 * 30 * 2, f"bad {bad}, rows {len(AC)}")
check("recovery_account_CAPOFF_never_uncovered", all(fl(r["uncovered"]) < 1e-9 for r in AC if r["mode"] == "CAPOFF"))
# conversions: excess evidence for the 28 known cases under the Work default (LAG) modes
lag_modes = ("R1_CAP1", "R2_CAP17")
exc = [fl(r["excess_nominal"]) for r in A if r["mode"] in lag_modes and fl(r["excess_nominal"]) > 1e-9]
check("known_28_cases_max_0.4096_reproduced", len(exc) == 28 and abs(max(exc) - 0.4096) < 5e-4, f"n={len(exc)} max={max(exc):.4f}")
# required files present
need = ["Primary_Source_Table.csv", "Cap_Origin_Trace.csv", "Policy_Text_Fiscal_Map.csv", "Account_Definition_Bridge.csv"]
check("hand_authored_sources_present", all((SRC / n).exists() for n in need))
ok = all(c["ok"] for c in checks.values())
(RES / "Verification.json").write_text(json.dumps(dict(all_ok=ok, checks=checks), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
for k, c in checks.items():
    print("OK  " if c["ok"] else "FAIL", k, c["detail"])
sys.exit(0 if ok else 1)

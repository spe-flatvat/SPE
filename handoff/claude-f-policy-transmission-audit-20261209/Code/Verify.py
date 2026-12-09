"""Verification of this deliverable's results. Usage: python3 -I Verify.py RESULTS_DIR -> Verification.json (exit 1 on failure)"""
import csv, json, sys
from pathlib import Path
RES = Path(sys.argv[1]); fl = float; chk = {}
rd = lambda n: list(csv.DictReader(open(RES / n, encoding="utf-8")))
A = rd("F_Transmission_Annual.csv"); chk["transmission_rows_90"] = len(A) == 90
chk["vat_bridge_H1_max_abs_resid_trn"] = max(abs(fl(r["vat_bridge_residual_H1"])) for r in A)
chk["traced_le_total_business"] = all(fl(r["business_benefit_traced_to_demand"]) <= fl(r["vat_business_fixed_volume_benefit"]) + 1e-9 for r in A)
chk["unmet_nonneg"] = all(fl(r["unmet_demand_real"]) >= -1e-9 for r in A)
Rp = json.load(open(RES / "Recovery_Funding_Reproduction.json")); chk["capital_schedule_repro_max_abs"] = max(Rp["repro_vs_Capital_schedule_max_abs"], Rp["repro_vs_fixed_Capital_Annual_max_abs"])
C = rd("Recovery_Funding_Counterfactual_Annual.csv"); chk["counterfactual_rows_1350"] = len(C) == 1350
chk["repairs_le_physical"] = all(fl(r["work_units"]) <= fl(r["physical_limit"]) + 1e-9 for r in C)
chk["funded_limit_respected"] = all(fl(r["funding_limit_work"]) < 0 or fl(r["work_units"]) <= fl(r["funding_limit_work"]) + 1e-9 for r in C)
S = rd("Recovery_Funding_Counterfactual_Summary.csv"); chk["summary_rows_45"] = len(S) == 45
# R0 identical across policies (policy-independent schedule)
r0 = {(r["condition"], r["path"], r["policy"]): fl(r["capital_close_2055"]) for r in S if r["rule"] == "R0_EXISTING"}
chk["R0_policy_independent"] = all(abs(r0[(c, p, "SQ")] - r0[(c, p, "F")]) < 1e-9 and abs(r0[(c, p, "SQ")] - r0[(c, p, "N3")]) < 1e-9 for c, p in {(k[0], k[1]) for k in r0})
# monotonic: larger room never worsens backlog (R1>=R2 room; cap1.7>=cap1.0)
bk = {(r["condition"], r["path"], r["policy"], r["rule"]): fl(r["backlog_2055"]) for r in S}
chk["monotone_room"] = all(bk[(c, p, o, "R1_CAP1.7")] <= bk[(c, p, o, "R1_CAP1.0")] + 1e-9 and bk[(c, p, o, "R1_CAP1.0")] <= bk[(c, p, o, "R2_CAP1.0")] + 1e-9 for c, p, o, r in bk if r == "R0_EXISTING")
chk["audit_rows_18"] = len(rd("F_Connection_Audit.csv")) == 18
ok = all(v is True for v in chk.values() if isinstance(v, bool)) and chk["vat_bridge_H1_max_abs_resid_trn"] < 5 and chk["capital_schedule_repro_max_abs"] < 1e-9
chk["ALL_PASS"] = ok; json.dump(chk, open(RES / "Verification.json", "w"), indent=1, ensure_ascii=False); print(chk); sys.exit(0 if ok else 1)

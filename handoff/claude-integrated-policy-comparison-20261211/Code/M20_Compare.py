"""Compare integrated BACKGROUND (candidate settings) with the M20 formal baseline file (commit 8641866a, Replayed_Main_Annual.csv, GENERAL_GOVERNMENT).
Usage: python3 -I M20_Compare.py REPO STAGE_B_RESULTS_DIR OUT_RESULTS_DIR
M20 conditions A, C/P2, D/P2 are NOT the integrated paths (C NEGATIVE_M05, C BASE_1PCT, A NEGATIVE_M05): only the 2026 initial state is same-key identical.
Everything after 2026 is therefore reported as PATH+MODEL mixed difference, never as a pure policy or model effect."""
import io
import subprocess
import sys
from pathlib import Path
import numpy as np
import pandas as pd

REPO, SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
raw = subprocess.check_output(["git", "-C", str(REPO), "show", "8641866a9012ed76ba093542a41b0cc4a2e6009c:handoff/chatgpt-m20-formal-baseline-adoption-20261202/Candidate/engine/baselines/f-sq-n3-20261130/evidence/Replayed_Main_Annual.csv"])
m20 = pd.read_csv(io.BytesIO(raw))
m20["m20_key"] = m20.price_risk_condition
A = pd.read_csv(SRC / "Annual_candidate.csv")
A = A[A.risk_case == "BACKGROUND"]
REP = [2026, 2030, 2035, 2040, 2045, 2050, 2055]
rows = []
for mc, md in m20.groupby("m20_key"):
    for (c, p), d in A.groupby(["condition", "path"]):
        for metric in ("real_gdp_trn", "nominal_gdp_trn", "pb"):
            for pol in ("SQ", "F", "N3"):
                for y in REP:
                    mv = md[(md.policy == pol) & (md.year == y)][metric].iloc[0]
                    iv = d[(d.policy == pol) & (d.year == y)][metric].iloc[0]
                    rows.append(dict(m20_condition=mc, integrated_condition=c, integrated_path=p, metric=metric, policy=pol, year=y, m20_formal=mv, integrated_background=iv, difference=iv - mv,
                                     comparability="SAME_INITIAL_STATE" if y == 2026 else "DIFFERENT_PATH_AND_MODEL_VERSION"))
T = pd.DataFrame(rows)
T.to_csv(OUT / "M20_Comparison_Levels.csv", index=False, float_format="%.10g")
# policy-relative differences (same condition/path, same year): robust to a common path shift
def rel(frame, keycols, valcol):
    out = []
    for key, g in frame.groupby(keycols):
        for metric in ("real_gdp_trn", "pb", "nominal_gdp_trn"):
            for y in (2035, 2045, 2055):
                v = {pol: g[(g.policy == pol) & (g.year == y)][metric].iloc[0] for pol in ("SQ", "F", "N3")}
                out.append(dict(source=valcol, key="/".join(map(str, key if isinstance(key, tuple) else (key,))), metric=metric, year=y, SQ=v["SQ"], F_minus_SQ=v["F"] - v["SQ"], N3_minus_SQ=v["N3"] - v["SQ"],
                                F_minus_SQ_pct_of_SQ=(v["F"] / v["SQ"] - 1) * 100 if metric != "pb" else np.nan, N3_minus_SQ_pct_of_SQ=(v["N3"] / v["SQ"] - 1) * 100 if metric != "pb" else np.nan,
                                order_by_value="".join(sorted(v, key=lambda k: -v[k]))))
    return out
R = pd.DataFrame(rel(m20, ["m20_key"], "M20_formal") + rel(A, ["condition", "path"], "integrated_BACKGROUND_candidate"))
R.to_csv(OUT / "M20_Comparison_PolicyDifferences.csv", index=False, float_format="%.10g")
B = pd.DataFrame([
    dict(item="real_gdp_trn / nominal_gdp_trn", m20_field="real_gdp_trn, nominal_gdp_trn (GG rows)", integrated_field="real_gdp_trn, nominal_gdp_trn", same_definition="YES (trillion yen, real / nominal)", year2026_equal="YES", after_2026="DIFFERENT PATHS: M20 conditions A, C/P2, D/P2 vs integrated C/NEGATIVE_M05, C/BASE_1PCT, A/NEGATIVE_M05; level differences mix path and model version", usable_as="levels: no; policy differences and ordering: yes, with the path caveat"),
    dict(item="pb", m20_field="pb (GG)", integrated_field="pb", same_definition="YES (primary balance, GG, nominal trillion yen)", year2026_equal="YES", after_2026="DIFFERENT PATHS and different fiscal assembly (C4.3 household cash, VAT25% investment routing, recovery spending)", usable_as="ordering and signs; not levels"),
    dict(item="debt", m20_field="conditional_debt (M20 conditional, NON_ADOPTED / CONDITIONAL_ONLY)", integrated_field="central_debt / gg_conditional_debt", same_definition="NO (2026: M20 1257.64 vs integrated GG 1320.96 vs central 1160.88)", year2026_equal="NO", after_2026="not comparable", usable_as="N/A (no bridge available from the delivered files)"),
    dict(item="funding state", m20_field="funding_state=CONDITIONAL_ONLY", integrated_field="central conditional account with cap frame", same_definition="NO", year2026_equal="N/A", after_2026="M20 shows an unconstrained conditional account; integrated shows frame-capped issuance and an uncovered-need column", usable_as="N/A"),
    dict(item="household/C5/recovery", m20_field="not in the M20 formal annual file", integrated_field="Cells, C5, backlog, public reconstruction", same_definition="N/A", year2026_equal="N/A", after_2026="no M20 counterpart", usable_as="N/A (C4 OFF and other post-M20 results are not substituted for M20)"),
])
B.to_csv(OUT / "M20_Comparison_Bridge.csv", index=False)
print(len(T), len(R), len(B))

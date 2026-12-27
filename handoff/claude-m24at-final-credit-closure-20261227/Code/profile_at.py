"""M24at final candidate profile and switch list, derived from Config/Jobs.txt (no model run).
usage (in the delivery directory): python -I -B Code/profile_ar.py"""
import csv, json

J = {l.split()[0]: l.split()[1:] for l in open("Config/Jobs.txt", encoding="utf-8") if l.strip()}
env = lambda t: dict(x.split("=", 1) for x in J[t][1:])
P = {p: env(f"GM_PZ_P_{p}") for p in ("SQ", "F", "N3")}
common = {k: v for k, v in P["SQ"].items() if all(P[p].get(k) == v for p in P) and k != "SPE_AC_GROWTH"}
growth = {"GM": {"SPE_AC_GROWTH": P["SQ"]["SPE_AC_GROWTH"]}, "G0": {"SPE_AC_GROWTH": env("G0_PZ_P_SQ")["SPE_AC_GROWTH"]}}
scen = {c: {k: v for k, v in env(f"GM_{c}_P_SQ").items() if k.startswith("SPE_RISK")} for c in ("PZ", "TW", "NA", "CP")}
profile = {"profile_id": "M24AT_FINAL_CANDIDATE_P", "status": "candidate only; not adopted, not approved for publication",
           "entrypoint": "Repro_Code/repro.sh PKG_DIR ROOT JOBS_FILE Config",
           "package": "handoff/chatgpt-m22-integrated-runtime-20261224 (last changed 9a96881749a195dc739e938c9da17b8ba026c015)",
           "runtime_overlay": "Runtime/bank_cb replaces ROOT/stages/bank_cb",
           "inputs": ["Config/Common_Base_Input_IO2020_M24ao.csv", "Config/Export_Path_M24j_SQ.csv",
                      "Config/Common_Base_Input_IO2020_M24e.csv (regression runs GM_PZ_M_* only)"],
           "years": {"initial": 2026, "annual": [2027, 2055]}, "common": common,
           "policy": {p: {k: v for k, v in P[p].items() if k not in common and k != "SPE_AC_GROWTH"} for p in P},
           "growth": growth, "scenario": scen,
           "comparison_targets": [f"{g}_{c}_P_{p}" for g in ("GM", "G0") for c in ("PZ", "CP", "TW", "NA") for p in P]}
json.dump(profile, open("Config/Public_Candidate_Profile.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NOTE = {"SPE_CREDIT_BASE": "M24at：企業の借入上限（6倍）を前年の確定現金収益で審査。未指定は当年の試行値（M24ar）",
        "SPE_SS_COPAY": "N3本線 N50＝窓口50%をそのまま負担率とする上限側の近似。感度 N50CAP＝現行限度額据置き（約20.4%）。55%の限度額算出基準は未接続",
        "SPE_WEDGE_SOLVER": "M24ar：探索の下端が同じ許容差を満たすときはそこで確定（方程式・許容差・上限は不変）"}
with open("Data/Switches.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["switch", "SQ", "F", "N3", "note"])
    for k in sorted(set().union(*P.values())):
        w.writerow([k] + [P[p].get(k, "") for p in ("SQ", "F", "N3")] + [NOTE.get(k, "")])
print(len(common), {p: len(v) for p, v in profile["policy"].items()}, scen)

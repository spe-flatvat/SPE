"""M24aq public-candidate profile and switch list, derived from Config/Jobs.txt (no model run).
usage (in the delivery directory): python -I -B Code/profile_aq.py"""
import csv, json

J = {l.split()[0]: l.split()[1:] for l in open("Config/Jobs.txt", encoding="utf-8") if l.strip()}
env = {p: dict(x.split("=", 1) for x in J[f"GM_PZ_P_{p}"][1:]) for p in ("SQ", "F", "N3")}
common = {k: v for k, v in env["SQ"].items() if all(env[p].get(k) == v for p in env)}
growth = {"GM": env["SQ"]["SPE_AC_GROWTH"], "G0": dict(x.split("=", 1) for x in J["G0_PZ_P_SQ"][1:])["SPE_AC_GROWTH"]}
scen = {}
for code in ("PZ", "TW", "NA", "CP"):
    d = dict(x.split("=", 1) for x in J[f"GM_{code}_P_SQ"][1:])
    scen[code] = {k: v for k, v in d.items() if k.startswith("SPE_RISK")}
common.pop("SPE_AC_GROWTH")
profile = {"profile_id": "M24AQ_PUBLIC_CANDIDATE_P", "status": "candidate only; not adopted, not approved for publication",
           "entrypoint": "Repro_Code/repro.sh PKG_DIR ROOT JOBS_FILE Config", "package": "handoff/chatgpt-m22-integrated-runtime-20261224 (work/chatgpt-handoff)",
           "runtime_overlay": "Runtime/bank_cb replaces ROOT/stages/bank_cb", "inputs": ["Config/Common_Base_Input_IO2020_M24ao.csv", "Config/Export_Path_M24j_SQ.csv"],
           "years": [2026, 2055], "common": common, "policy": {p: {k: v for k, v in env[p].items() if k not in common and k != "SPE_AC_GROWTH"} for p in env},
           "growth": {k: {"SPE_AC_GROWTH": v} for k, v in growth.items()}, "scenario": scen,
           "comparison_targets": [f"{g}_{c}_P_{p}" for g, c in (("GM", "PZ"), ("G0", "PZ"), ("GM", "TW"), ("GM", "NA"), ("GM", "CP")) for p in env]}
json.dump(profile, open("Config/Public_Candidate_Profile.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
NEW = {"SPE_FIN_CASH": "金融部門の現金制約（裁定07：比較本線候補）", "SPE_NFC_ORDER": "当年の請求を先に払い、残りから企業の元本を返す",
       "SPE_PRINCIPAL_BOOKING": "元本の記帳を当年の受取と清算の後にする（M24aq新設）", "SPE_COPAY_EXEMPT": "医療の自己負担を非課税にする（M24aq新設、SQの税額は不変）",
       "SPE_CARE_INPUT_SHARE": "介護の仕入割合（F広基化の控除計算）", "SPE_F_CARE_INKIND": "F：介護保険の現物給付を課税対象にする（裁定02）",
       "SPE_F_BROADEN_COMMON": "F：教育・住宅賃貸・介護を広基化の対象にする"}
with open("Data/Switches.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["switch", "SQ", "F", "N3", "note"])
    for k in sorted(set().union(*env.values())):
        w.writerow([k] + [env[p].get(k, "") for p in ("SQ", "F", "N3")] + [NEW.get(k, "")])
print(len(common), {p: len(v) for p, v in profile["policy"].items()}, scen)

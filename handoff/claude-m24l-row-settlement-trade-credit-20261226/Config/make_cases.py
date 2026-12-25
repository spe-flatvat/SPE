"""Writes Config/Cases.csv, Config/Reused_Cases.csv and Logs/jobs.txt.  make_cases.py M24K_JOBS_FILE EXPORT_PATH_CSV  (from the delivery root)."""
import csv, sys
jobs = {l.split()[0]: l.split()[1:] for l in open(sys.argv[1]) if l.strip()}
PATH_CSV = sys.argv[2]
P = dict(Q="SQ", F="F", N="N3")
MAIN = ["SPE_EXPORT_DEMAND=PATH", "SPE_EXPORT_PATH_CSV=" + PATH_CSV, "SPE_EXPORT_SUPPLY=SHARED", "SPE_NPISH_INV=VOLUME", "SPE_RECOVERY=PRO_RATA"]
CLR, WAI, CUR = "SPE_ROW_CLR_LINEAGE_DIAG=ON", "SPE_EXT_HURDLE_WAIVER_DIAG=ON", "SPE_ROW_ALLOC=CURRENT_FIRST"
T1, T3 = "SPE_EXPORT_CREDIT_YEARS=1", "SPE_EXPORT_CREDIT_YEARS=3"
BOND = ["ROWMODE=CASH", "SPE_ROW_FUNDING_START=2027"]
cols = ["case", "policy", "profile", "label", "base_run", "eps", "growth", "export_demand", "clr_lineage", "hurdle_waiver", "row_allocation", "credit_years", "row_bond", "reference"]
rows, out = [], []
def add(tag, k, profile, label, env, base, ref=""):
    pol = env[0]; e = env[1:]
    last = dict(x.split("=", 1) for x in e)
    out.append(" ".join([tag, pol] + [f"{a}={b}" for a, b in last.items()]))
    rows.append([tag, P[k], profile, f"{P[k]} {label}", base, {"PARTIAL_05": "0.5", "NOMINAL_BUDGET": "1"}.get(last.get("SPE_HH_PRICE_RULE"), "0"),
                 float(last.get("SPE_AC_GROWTH", "0")), last.get("SPE_EXPORT_DEMAND", "NOMINAL_GDP"), int("SPE_ROW_CLR_LINEAGE_DIAG" in last),
                 int("SPE_EXT_HURDLE_WAIVER_DIAG" in last), last.get("SPE_ROW_ALLOC", "OLD_FIRST"), last.get("SPE_EXPORT_CREDIT_YEARS", "NONE"), last.get("ROWMODE", "NONE"), ref])
def main(k, src="MKP"): return jobs[src + k] + MAIN
# representative runs first
for tag, label, extra in (("MLB", "主候補（共通外需経路＋比例供給＋NPISH固定＋比例回収）", []), ("MLT", "主候補＋輸出信用上限1年", [T1]), ("MLA", "主候補＋当年分優先", [CUR]),
                          ("MLC", "主候補＋CLR系譜", [CLR]), ("MLW", "主候補＋引受ハードル免除", [WAI]), ("MLF", "主候補＋ROW債の現金引受（2027開始）", BOND)):
    add(tag + "Q", "Q", tag, label, main("Q") + extra, "MKPQ")
for tag, label, extra in (("MLB", "主候補（共通外需経路＋比例供給＋NPISH固定＋比例回収）", []), ("MLT", "主候補＋輸出信用上限1年", [T1]), ("MLA", "主候補＋当年分優先", [CUR]),
                          ("MLC", "主候補＋CLR系譜", [CLR]), ("MLW", "主候補＋引受ハードル免除", [WAI]), ("MLF", "主候補＋ROW債の現金引受（2027開始）", BOND)):
    for k in "FN": add(tag + k, k, tag, label, main(k) + extra, "MKP" + k)
for k in "QFN":
    add("MLS" + k, k, "MLS", "主候補＋輸出信用上限3年", main(k) + [T3], "MKP" + k)
    add("MLX" + k, k, "MLX", "主候補＋CLR系譜＋ハードル免除", main(k) + [CLR, WAI], "MKP" + k)
    add("MLY" + k, k, "MLY", "主候補＋CLR系譜＋輸出信用上限1年", main(k) + [CLR, T1], "MKP" + k)
    add("MLH" + k, k, "BEHAVIOUR", "主候補｜中間0.5", main(k) + ["SPE_HH_PRICE_RULE=PARTIAL_05"], "MKP" + k)
    add("MLU" + k, k, "BEHAVIOUR", "主候補｜名目固定", main(k) + ["SPE_HH_PRICE_RULE=NOMINAL_BUDGET"], "MKP" + k)
    add("MLV" + k, k, "VOLUME", "主候補の外需を数量固定に（限定感度）", jobs["MKP" + k] + ["SPE_EXPORT_DEMAND=VOLUME", "SPE_EXPORT_SUPPLY=SHARED", "SPE_NPISH_INV=VOLUME", "SPE_RECOVERY=PRO_RATA"], "MKP" + k)
    add("MLM" + k, k, "M05", "−0.5% 主候補", main(k) + ["SPE_AC_GROWTH=-0.005"], "MKP" + k)
    add("MLR" + k, k, "REGRESSION", "既定OFF回帰", jobs["MKR" + k], "MKR" + k, ref="H24R" + k)
    add("MLP" + k, k, "PRESERVE", "M24j整合版の保持（新スイッチOFF）", jobs["MKP" + k], "MKP" + k, ref="K24C" + k)
for k in "QFN":
    e = jobs["MKP" + k] + ["SPE_EXPORT_DEMAND=VOLUME", "SPE_EXPORT_SUPPLY=SHARED", "SPE_NPISH_INV=VOLUME"]
    add("MLQ" + k, k, "PRESERVE", "M24k統合候補の保持（新スイッチOFF）", e, "MKI" + k, ref="MKI" + k)
add("MLZT", "Q", "REPEAT", "信用上限1年の再現", main("Q") + [T1], "MKPQ", ref="MLTQ")
add("MLZB", "Q", "REPEAT", "主候補の再現（最終コード）", main("Q"), "MKPQ", ref="MLBQ")
w = csv.writer(open("Config/Cases.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(rows)
old = [["K24C" + k, p, "REUSE", f"{p} M24j整合版（名目GDP比例：履歴対照）", "", "0", 0.0, "NOMINAL_GDP", 0, 0, "OLD_FIRST", "NONE", "NONE", ""] for k, p in P.items()]
old += [["MKEP" + k, p, "REUSE", f"{p} M24k SQ共通外需経路のみ", "", "0", 0.0, "PATH", 0, 0, "OLD_FIRST", "NONE", "NONE", ""] for k, p in P.items()]
old += [["MKI" + k, p, "REUSE", f"{p} M24k統合（数量固定）", "", "0", 0.0, "VOLUME", 0, 0, "OLD_FIRST", "NONE", "NONE", ""] for k, p in P.items()]
w = csv.writer(open("Config/Reused_Cases.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(old)
open("Logs/jobs.txt", "w").write("\n".join(out) + "\n")
print(len(rows), "new,", len(old), "reused")

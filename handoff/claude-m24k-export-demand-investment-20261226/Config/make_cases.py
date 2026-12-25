"""Writes Config/Cases.csv, Config/Reused_Cases.csv and Logs/jobs.txt.  make_cases.py M24J_JOBS_FILE  (from the delivery root)."""
import csv, sys
from pathlib import Path
jobs = {l.split()[0]: l.split()[1:] for l in open(sys.argv[1]) if l.strip()}
here = Path.cwd()
PATH_CSV = str(here / "Config/Export_Path_M24j_SQ.csv")
FLAG = dict(EV=["SPE_EXPORT_DEMAND=VOLUME"], EP=["SPE_EXPORT_DEMAND=PATH", "SPE_EXPORT_PATH_CSV=" + PATH_CSV],
            SH=["SPE_EXPORT_SUPPLY=SHARED"], SN=["SPE_SHIFT=NONE"], NI=["SPE_NPISH_INV=VOLUME"], G1=["SPE_EXPORT_GROWTH=0.01"])
cols = ["case", "policy", "profile", "label", "base_run", "eps", "growth", "export_demand", "export_growth", "export_supply", "shift", "npish_investment", "rebate", "reference"]
rows, out = [], []
P = dict(Q="SQ", F="F", N="N3")
def add(tag, k, profile, label, base, flags=(), extra=(), ref=""):
    env = jobs[base]
    f = [x for name in flags for x in FLAG[name]] + list(extra)
    out.append(" ".join([tag, env[0]] + env[1:] + f))
    eps = "0.5" if "SPE_HH_PRICE_RULE=PARTIAL_05" in f else "1" if "SPE_HH_PRICE_RULE=NOMINAL_BUDGET" in f else "0"
    g = next((x.split("=")[1] for x in env if x.startswith("SPE_AC_GROWTH=")), "0")
    rows.append([tag, P[k], profile, f"{P[k]} {label}", base, eps, float(g),
                 "VOLUME" if "EV" in flags else "PATH" if "EP" in flags else "NOMINAL_GDP", 0.01 if "G1" in flags else 0.0,
                 "SHARED" if "SH" in flags else "EXPORTS_FIRST", "NONE" if "SN" in flags else "CURRENT",
                 "VOLUME" if "NI" in flags else "NOMINAL_GDP", int("SPE_F_REBATE=ON" in env), ref])
# representative run first (convergence and ledger check before the batch)
INT = ("EV", "SH", "NI")
for k in "QFN": add("MKI" + k, k, "INTEGRATED", "外需数量固定＋供給共有＋NPISH投資固定", "K24C" + k, INT)
for k in "QFN": add("MKR" + k, k, "REGRESSION", "既定OFF回帰", "K24R" + k, ref="H24R" + k)
for k in "QFN": add("MKP" + k, k, "PRESERVE", "M24j整合版の保持（新スイッチOFF）", "K24C" + k, ref="K24C" + k)
for code, flags, label in (("EV", ("EV",), "外需数量固定のみ"), ("EP", ("EP",), "外需SQ共通経路のみ"), ("ES", ("EV", "SH"), "外需数量固定＋供給共有"),
                           ("SN", ("SN",), "振替なしのみ"), ("NI", ("NI",), "NPISH投資固定のみ"), ("IS", INT + ("SN",), "統合＋振替なし")):
    for k in "QFN": add("MK" + code + k, k, code, label, "K24C" + k, flags)
for code, base, label in (("H", "K24D", "統合｜中間0.5"), ("U", "K24E", "統合｜名目固定")):
    for k in "QFN": add("MK" + code + k, k, "INTEGRATED_BEHAVIOUR", label, base + k, INT)
for k in "QFN": add("MKG" + k, k, "EXPORT_GROWTH", "統合｜外需成長+1%（診断）", "K24C" + k, INT + ("G1",))
for k in "QF": add("MKM" + k, k, "M05", "−0.5% 統合", "K24M" + k, INT)
add("MKBF", "F", "REBATE", "F 統合（接続なし）・広基化＋還元", "K24RB", INT)
add("MKZF", "F", "REPEAT", "F 統合 再現", "K24CF", INT, ref="MKIF")
w = csv.writer(open("Config/Cases.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(rows)
old = []
for k, p in P.items():
    for c, label, eps, g in ((f"K24C{k}", "M24j整合版｜数量固定", "0", 0.0), (f"K24D{k}", "M24j整合版｜中間0.5", "0.5", 0.0), (f"K24E{k}", "M24j整合版｜名目固定", "1", 0.0)):
        old.append([c, p, "REUSE", f"{p} {label}", "", eps, g, "NOMINAL_GDP", 0.0, "EXPORTS_FIRST", "CURRENT", "NOMINAL_GDP", 0, ""])
for k in "QF": old.append([f"K24M{k}", P[k], "REUSE", f"{P[k]} −0.5% M24j整合版", "", "0", -0.005, "NOMINAL_GDP", 0.0, "EXPORTS_FIRST", "CURRENT", "NOMINAL_GDP", 0, ""])
old.append(["K24RB", "F", "REUSE", "F M24j整合版・広基化＋還元", "", "0", 0.0, "NOMINAL_GDP", 0.0, "EXPORTS_FIRST", "CURRENT", "NOMINAL_GDP", 1, ""])
w = csv.writer(open("Config/Reused_Cases.csv", "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(old)
Path("Logs/jobs.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print(len(rows), "new", len(old), "reused")

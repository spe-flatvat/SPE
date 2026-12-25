"""Writes Config/Cases.csv (new M24i runs) and Config/Reused_Cases.csv.  Run from the delivery root."""
import csv
cols = ["case", "policy", "profile", "label", "base", "broaden", "growth", "eps", "imports", "feedback", "recovery", "reference"]
N = dict(Q="SQ", F="F", N="N3"); BOTH = "N3_INCOME,FIRM_DEMAND"
def c(t, p, prof, lab, base="NONE", br="", g=0.0, eps=0.0, imp=0, fb="", rec="", ref=""): return [t, p, prof, lab, base, br, g, eps, imp, fb, rec, ref]
EN = {0.0: "数量固定", 0.5: "中間0.5", 1.0: "名目固定"}
new, old = [], []
for k, p in N.items(): new.append(c("I24R" + k, p, "REGRESSION", f"{p} 既定OFF回帰", ref="H24R" + k))
for tag, e in (("I", 0.0), ("J", 0.5), ("K", 1.0)):
    for k, p in N.items(): new.append(c("I24" + tag + k, p, "IMPORT", f"{p} 輸入分離｜{EN[e]}", eps=e, imp=1))
for k, p in N.items(): new.append(c("I24B" + k, p, "FEEDBACK", f"{p} 内部接続のみ｜数量固定", fb=BOTH))
new.append(c("I24BN3", "N3", "FEEDBACK_N3", "N3 所得判定の接続のみ", fb="N3_INCOME")); new.append(c("I24BNF", "N3", "FEEDBACK_FIRM", "N3 企業需要の接続のみ", fb="FIRM_DEMAND"))
for tag, e in (("C", 0.0), ("D", 0.5), ("E", 1.0)):
    for k, p in N.items(): new.append(c("I24" + tag + k, p, "IMPORT_FEEDBACK", f"{p} 輸入分離＋内部接続｜{EN[e]}", eps=e, imp=1, fb=BOTH))
new.append(c("I24CN3", "N3", "IMPORT_FEEDBACK_N3", "N3 輸入分離＋所得判定", imp=1, fb="N3_INCOME")); new.append(c("I24CNF", "N3", "IMPORT_FEEDBACK_FIRM", "N3 輸入分離＋企業需要", imp=1, fb="FIRM_DEMAND"))
for k, p in N.items(): new.append(c("I24A" + k, p, "IMPORT_PRORATA", f"{p} 輸入分離＋比例回収", imp=1, rec="PRO_RATA"))
for k, p in N.items(): new.append(c("I24AB" + k, p, "ALL", f"{p} 輸入分離＋内部接続＋比例回収", imp=1, fb=BOTH, rec="PRO_RATA"))
for k, p in N.items(): new.append(c("I24H" + k, p, "IMPORT_HOLD", f"{p} 輸入分離・共通分離（税収維持）", base="HOLD", imp=1))
for k, p in N.items(): new.append(c("I24HB" + k, p, "IMPORT_FEEDBACK_HOLD", f"{p} 輸入分離＋内部接続・共通分離", base="HOLD", imp=1, fb=BOTH))
for k in "QF":
    new.append(c("I24N0" + k, N[k], "M05_CURRENT", f"{N[k]} −0.5% 現行", g=-0.005)); new.append(c("I24M" + k, N[k], "M05_ALL", f"{N[k]} −0.5% 輸入分離＋内部接続", g=-0.005, imp=1, fb=BOTH))
new.append(c("I24RB", "F", "IMPORT_REBATE", "F 輸入分離・広基化＋還元", base="HOLD", br="EDU,RENT", imp=1))
new.append(c("I24RP", "F", "REPEAT", "F 輸入分離＋内部接続 再現", imp=1, fb=BOTH, ref="I24CF"))
for k, p in N.items():
    old += [c("G24S" + k, p, "REUSE", f"{p} 現行｜数量固定"), c("H24P" + k, p, "REUSE", f"{p} 現行｜中間0.5", eps=0.5), c("G24B" + k, p, "REUSE", f"{p} 現行｜名目固定", eps=1.0),
            c("H24GH" + k, p, "REUSE", f"{p} 現行・共通分離", base="HOLD"), c("H24A" + k, p, "REUSE", f"{p} 現行・比例回収", rec="PRO_RATA")]
old.append(c("H24GRB", "F", "REUSE", "F 現行・広基化＋還元", base="HOLD", br="EDU,RENT"))
for name, rows in (("Config/Cases.csv", new), ("Config/Reused_Cases.csv", old)):
    w = csv.writer(open(name, "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(rows)
print(len(new), "new", len(old), "reused")

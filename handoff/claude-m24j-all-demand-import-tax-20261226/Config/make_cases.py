"""Writes Config/Cases.csv (new M24j runs) and Config/Reused_Cases.csv.  Run from the delivery root."""
import csv
cols = ["case", "policy", "profile", "label", "base", "broaden", "growth", "eps", "imports", "npish", "routes", "feedback", "recovery", "reference"]
N = dict(Q="SQ", F="F", N="N3"); BOTH = "N3_INCOME,FIRM_DEMAND"; EN = {0.0: "数量固定", 0.5: "中間0.5", 1.0: "名目固定"}
def c(t, p, prof, lab, base="NONE", br="", g=0.0, eps=0.0, imp=0, np_=0, rt="", fb="", rec="", ref=""): return [t, p, prof, lab, base, br, g, eps, imp, np_, rt, fb, rec, ref]
new, old = [], []
for k, p in N.items(): new.append(c("J24R" + k, p, "REGRESSION", f"{p} 既定OFF回帰", ref="H24R" + k))
new.append(c("J24PIF", "F", "PRESERVE", "F M24i家計限定の保持", imp=1, ref="I24IF")); new.append(c("J24PCF", "F", "PRESERVE", "F M24i分離＋接続の保持", imp=1, fb=BOTH, ref="I24CF"))
new.append(c("J24PABN", "N3", "PRESERVE", "N3 M24i分離＋接続＋比例の保持", imp=1, fb=BOTH, rec="PRO_RATA", ref="I24ABN"))
for k, p in N.items(): new.append(c("J24I" + k, p, "NPISH", f"{p} 輸入分離（家計＋NPISH）", imp=1, np_=1))
for tag, e in (("C", 0.0), ("D", 0.5), ("E", 1.0)):
    for k, p in N.items(): new.append(c("J24" + tag + k, p, "INTEGRATED", f"{p} 家計＋NPISH分離＋内部接続｜{EN[e]}", eps=e, imp=1, np_=1, fb=BOTH))
for k, p in N.items(): new.append(c("J24AB" + k, p, "INTEGRATED_PRORATA", f"{p} 家計＋NPISH分離＋接続＋比例回収", imp=1, np_=1, fb=BOTH, rec="PRO_RATA"))
for k, p in N.items(): new.append(c("J24T" + k, p, "ROUTES_TEST", f"{p} 部門別の輸入税・控除（上限試験値）", imp=1, np_=1, rt="TEST_UPPER_BOUND"))
for k, p in N.items(): new.append(c("J24TA" + k, p, "ROUTES_TEST_INTEGRATED", f"{p} 同上＋接続＋比例回収", imp=1, np_=1, rt="TEST_UPPER_BOUND", fb=BOTH, rec="PRO_RATA"))
new.append(c("J24ZF", "F", "ROUTES_STOP", "F 経路表（割合未識別・全STOP）", imp=1, np_=1, rt="STOP", ref="J24IF"))
for k, p in N.items(): new.append(c("J24H" + k, p, "INTEGRATED_HOLD", f"{p} 家計＋NPISH分離＋接続・共通分離", base="HOLD", imp=1, np_=1, fb=BOTH))
for k in "QF": new.append(c("J24M" + k, N[k], "M05", f"{N[k]} −0.5% 家計＋NPISH分離＋接続", g=-0.005, imp=1, np_=1, fb=BOTH))
new.append(c("J24RB", "F", "REBATE", "F 家計＋NPISH分離・広基化＋還元", base="HOLD", br="EDU,RENT", imp=1, np_=1))
new.append(c("J24RP", "F", "REPEAT", "F 家計＋NPISH分離＋接続 再現", imp=1, np_=1, fb=BOTH, ref="J24CF"))
def o(t, p, lab, **kw): return c(t, p, "REUSE", lab, **kw)
for k, p in N.items():
    old += [o("G24S" + k, p, f"{p} 現行｜数量固定"), o("H24P" + k, p, f"{p} 現行｜中間0.5", eps=0.5), o("G24B" + k, p, f"{p} 現行｜名目固定", eps=1.0), o("H24A" + k, p, f"{p} 現行・比例回収", rec="PRO_RATA"),
            o("H24GH" + k, p, f"{p} 現行・共通分離", base="HOLD")]
    for tag, e in (("I", 0.0), ("J", 0.5), ("K", 1.0)): old.append(o("I24" + tag + k, p, f"{p} M24i輸入分離｜{EN[e]}", eps=e, imp=1))
    for tag, e in (("C", 0.0), ("D", 0.5), ("E", 1.0)): old.append(o("I24" + tag + k, p, f"{p} M24i分離＋接続｜{EN[e]}", eps=e, imp=1, fb=BOTH))
    old += [o("I24B" + k, p, f"{p} M24i接続のみ", fb=BOTH), o("I24AB" + k, p, f"{p} M24i分離＋接続＋比例", imp=1, fb=BOTH, rec="PRO_RATA"), o("I24HB" + k, p, f"{p} M24i分離＋接続・共通分離", base="HOLD", imp=1, fb=BOTH)]
for k in "QF": old += [o("I24N0" + k, N[k], f"{N[k]} −0.5% 現行", g=-0.005), o("I24M" + k, N[k], f"{N[k]} −0.5% M24i分離＋接続", g=-0.005, imp=1, fb=BOTH)]
old += [o("H24GRB", "F", "F 現行・広基化＋還元", base="HOLD", br="EDU,RENT"), o("I24RB", "F", "F M24i分離・広基化＋還元", base="HOLD", br="EDU,RENT", imp=1)]
# ---- correction round (SPE_IMPORT_M_CONSISTENT=ON): final new runs, controls, superseded first-pass runs
cols.append("m_consistent")
final, sup = [], []
for r in new:
    t = r[0][3:]
    if r[2] in ("REGRESSION", "PRESERVE"): final.append(["K24" + t] + r[1:] + [0])
    else:
        x = ["K24" + t] + r[1:] + [1]; x[13] = x[13].replace("J24", "K24"); final.append(x); sup.append(["J24" + t] + r[1:] + [0])
keep = []
for r in old:
    if r[8] == 1:
        v = ["V24" + r[0][3:]] + r[1:] + [1]; v[2] = "M24I_CORRECTED"; v[3] = v[3].replace("M24i", "M24i(M整合)"); final.append(v); sup.append(r + [0])
    else: keep.append(r + [0])
new, old = final, keep
for name, rows in (("Config/Cases.csv", new), ("Config/Reused_Cases.csv", old), ("Config/Superseded_Cases.csv", sup)):
    w = csv.writer(open(name, "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(rows)
print(len(new), "new", len(old), "reused", len(sup), "superseded")

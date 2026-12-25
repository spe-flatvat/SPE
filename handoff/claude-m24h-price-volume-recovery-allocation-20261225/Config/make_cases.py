"""Writes Config/Cases.csv (new M24h runs) and Config/Reused_Cases.csv (fixed M24g/M24f runs reused).  Run from the delivery root."""
import csv
cols = ["case", "policy", "profile", "label", "law", "base", "broaden", "growth", "eps", "recovery", "reference"]
N = dict(Q="SQ", F="F", N="N3")
def c(t, p, prof, lab, base="NONE", br="", g=0.0, eps=0.0, rec="", ref=""): return [t, p, prof, lab, 1, base, br, g, eps, rec, ref]
new, old = [], []
for k, p in N.items(): new.append(c("H24R" + k, p, "REGRESSION", f"{p} 既定OFF回帰", ref="G24R" + k))
for k, p in N.items(): new.append(c("H24M" + k, p, "MEASURE_ONLY", f"{p} 測定のみ（数量固定・現行回収）", ref="G24S" + k))
for k, p in N.items(): new.append(c("H24P" + k, p, "EPS05", f"{p} 中間反応0.5", eps=0.5))
for k, p in N.items(): new.append(c("H24E" + k, p, "EPS05_HOLD", f"{p} 中間0.5・分離（税収維持）", base="HOLD", eps=0.5))
for k, p in N.items(): new.append(c("H24K" + k, p, "EPS05_TRUE", f"{p} 中間0.5・分離（減収直接）", base="TRUE", eps=0.5))
for k, p in N.items(): new.append(c("H24A" + k, p, "PRORATA", f"{p} 数量固定・比例回収", rec="PRO_RATA"))
for k, p in N.items(): new.append(c("H24V" + k, p, "NAMEREV", f"{p} 数量固定・名称順反転（診断）", rec="NAME_REVERSED"))
for k, p in N.items(): new.append(c("H24J" + k, p, "EPS05_PRORATA", f"{p} 中間0.5・比例回収", eps=0.5, rec="PRO_RATA"))
for k, p in N.items(): new.append(c("H24L" + k, p, "EPS1_PRORATA", f"{p} 名目予算固定・比例回収", eps=1.0, rec="PRO_RATA"))
new.append(c("H24HC", "F", "EPS05_BROAD", "F 中間0.5・分離＋広基化", base="HOLD", br="EDU,RENT", eps=0.5))
new.append(c("H24RB", "F", "EPS05_REBATE", "F 中間0.5・分離＋広基化＋還元", base="HOLD", br="EDU,RENT", eps=0.5))
new.append(c("H24MB", "F", "EPS05_M05", "F −0.5% 中間0.5", g=-0.005, eps=0.5))
new.append(c("H24MH", "F", "EPS05_M05_HOLD", "F −0.5% 中間0.5・分離", base="HOLD", g=-0.005, eps=0.5))
new.append(c("H24RP", "F", "REPEAT", "F 中間0.5 広基化 再現", base="HOLD", br="EDU,RENT", eps=0.5, ref="H24HC"))
for k, p in N.items():
    old += [c("G24S" + k, p, "REUSE_EPS0", f"{p} 数量固定（現行）", eps=0.0), c("G24B" + k, p, "REUSE_EPS1", f"{p} 名目予算固定", eps=1.0),
            c("F24H" + k, p, "REUSE_EPS0_HOLD", f"{p} 数量固定・分離（税収維持）", base="HOLD"), c("G24H" + k, p, "REUSE_EPS1_HOLD", f"{p} 名目予算固定・分離（税収維持）", base="HOLD", eps=1.0),
            c("F24T" + k, p, "REUSE_EPS0_TRUE", f"{p} 数量固定・分離（減収直接）", base="TRUE"), c("G24T" + k, p, "REUSE_EPS1_TRUE", f"{p} 名目予算固定・分離（減収直接）", base="TRUE", eps=1.0)]
old += [c("F24HC", "F", "REUSE_EPS0_BROAD", "F 数量固定・分離＋広基化", base="HOLD", br="EDU,RENT"), c("G24HC", "F", "REUSE_EPS1_BROAD", "F 名目予算固定・分離＋広基化", base="HOLD", br="EDU,RENT", eps=1.0),
        c("F24RB", "F", "REUSE_EPS0_REBATE", "F 数量固定・還元", base="HOLD", br="EDU,RENT"), c("G24RB", "F", "REUSE_EPS1_REBATE", "F 名目予算固定・還元", base="HOLD", br="EDU,RENT", eps=1.0),
        c("F24RQ", "SQ", "REUSE_REG", "参照"), ][:-1]
for k, p in N.items():
    new.append(c("H24GH" + k, p, "EPS0_HOLD", f"{p} 数量固定・分離（税収維持）", base="HOLD", ref="F24H" + k)); new.append(c("H24GT" + k, p, "EPS0_TRUE", f"{p} 数量固定・分離（減収直接）", base="TRUE", ref="F24T" + k))
new.append(c("H24GHC", "F", "EPS0_BROAD", "F 数量固定・分離＋広基化", base="HOLD", br="EDU,RENT", ref="F24HC"))
new.append(c("H24GRB", "F", "EPS0_REBATE", "F 数量固定・分離＋広基化＋還元", base="HOLD", br="EDU,RENT", ref="F24RB"))
old = [r for r in old if not r[0].startswith("F24")]
for name, rows in (("Config/Cases.csv", new), ("Config/Reused_Cases.csv", old)):
    w = csv.writer(open(name, "w", newline="", encoding="utf-8"), lineterminator="\n"); w.writerow(cols); w.writerows(rows)
print(len(new), "new", len(old), "reused")

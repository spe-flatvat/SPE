import sys, pandas as pd
pub = pd.read_csv(sys.argv[1]).set_index(["case", "year"]).real_gdp
rows = []
for c in sorted(pub.index.get_level_values(0).unique()):
    if "_P_" not in c: continue
    sq = c.rsplit("_", 1)[0] + "_SQ"
    y = pub[c].pct_change(fill_method=None) * 100
    s = pub[sq].pct_change(fill_method=None) * 100
    for t in pub[c].index:
        rows.append(dict(case=c, year=t, real_gdp=pub[c][t], yoy_pct=y[t], yoy_change_pt=y.diff()[t],
                         level_gap_vs_sq=pub[c][t] - pub[sq][t], yoy_gap_vs_sq_pt=y[t] - s[t]))
d = pd.DataFrame(rows); d.to_csv(sys.argv[2], index=False); print(d.case.nunique(), len(d))

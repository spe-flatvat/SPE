"""Scheme(function)-level SS evidence from MHLW R06-syukei2 (FY2024, JPY_MILLION) and R06-14 / MHLW_001618016.
Function groups: PEN(pension) MED(medical incl. elderly) LTC(long-term care) OTH(employment, family, workers comp, welfare etc.)
Rule: external receipts of each scheme-sector are allocated to functions pro rata to that sector's own benefits (assumption, flagged);
inter-scheme transfers are kept as a separate row and added to the receiving function as 'levy_net' (statutory, observed).
Usage: python3 -I build_ss_scheme_evidence.py <Extracted dir> <out_dir>"""
import sys, pandas as pd, numpy as np
src, out = sys.argv[1], sys.argv[2]
d = pd.read_csv(f"{src}/R06-syukei2.csv")
d["itemc"] = d["item"].str.replace("\n", "", regex=False)
def v(g, sub, strict_end=False):
    m = g[g.itemc.str.endswith(sub)] if strict_end else g[g.itemc.str.contains(sub, regex=False)]
    if len(m) == 0 or pd.isna(m.iloc[0].value): return 0.0, ""
    return float(m.iloc[0].value) / 1e6, f"R06-syukei2.csv:{m.iloc[0].cell}"
rows = []; ev = []
sectors = [s for s in d.sector.unique() if s not in ("総\u3000\u3000計", "他の社会保障制度", "地方単独事業（再掲）")]
for sec in sectors:
    g = d[d.sector == sec]
    R = {}
    for k, sub in [("c_ins","Contributions | Insured persons"),("c_emp","事業主 | Employers"),("state","State participation"),
                   ("oth_pub","Other public authorities"),("cap_inc","Income from capital"),("oth_rec","Other receipts"),
                   ("tr_in","Transfer from other schemes"),
                   ("med","Sickness & Childbirth | Medical care"),("med_wa","Work-related accidents | Medical care"),
                   ("pen","年　　金 | Pensions"),("unemp","Unemployment/Labor market measures"),("fam","Family benefits"),
                   ("ltc","Long-term care | Benefits in kind"),("admin","Administrative"),("tr_out","Transfer to other schemes")]:
        R[k], c = v(g, sub); ev.append((sec, k, R[k], c))
    R["ben_total"], c = v(g, "計 | Total", True); ev.append((sec, "ben_total", R["ben_total"], c))
    R["sector"] = sec; rows.append(R)
S = pd.DataFrame(rows).set_index("sector")
S["med"] = S.med + S.med_wa
S["ben_oth"] = (S.ben_total - S.med - S.pen - S.ltc).clip(lower=0)
S["ben_oth_cashpool"] = S.unemp + S.fam            # cash-type 'other' used for cash-benefit split
fun = ["PEN", "MED", "LTC", "OTH"]
ben = pd.DataFrame({"PEN": S.pen, "MED": S.med, "LTC": S.ltc, "OTH": S.ben_oth})
w = ben.div(ben.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
# sectors with no benefits -> OTH
w.loc[ben.sum(axis=1) == 0, "OTH"] = 1.0
rec_cols = ["c_ins", "c_emp", "state", "oth_pub", "cap_inc", "oth_rec"]
F = pd.DataFrame(0.0, index=fun, columns=rec_cols + ["levy_net", "pen", "med", "ltc", "ben_oth", "admin", "unemp_fam"])
for f in fun:
    for c in rec_cols: F.loc[f, c] = (S[c] * w[f]).sum()
    F.loc[f, "levy_net"] = ((S.tr_in - S.tr_out) * w[f]).sum()
F["pen"] = [S.pen.sum(), 0, 0, 0]; F["med"] = [0, S.med.sum(), 0, 0]; F["ltc"] = [0, 0, S.ltc.sum(), 0]
F["ben_oth"] = [0, 0, 0, S.ben_oth.sum()]
F["admin"] = [(S.admin * w[f]).sum() for f in fun]
F["unemp_fam"] = [0, 0, 0, (S.unemp + S.fam).sum()]
F["contrib"] = F.c_ins + F.c_emp + F.levy_net
F["public"] = F.state + F.oth_pub
F["benefits"] = F.pen + F.med + F.ltc + F.ben_oth
F["balance_ext"] = F.contrib + F.public + F.cap_inc + F.oth_rec - F.benefits - F.admin
F.to_csv(f"{out}/SS_Scheme_Function_FY2024_trn.csv", float_format="%.6f")
sh = pd.DataFrame({
  "contrib_share": F.contrib / F.contrib.sum(), "public_share": F.public / F.public.sum(), "capital_share": F.cap_inc / F.cap_inc.sum()})
cash_pool = pd.Series({"PEN": S.pen.sum(), "OTH": S.unemp.sum() + S.fam.sum(), "MED": 0.0, "LTC": 0.0})
kind_pool = pd.Series({"MED": S.med.sum(), "LTC": S.ltc.sum(), "PEN": 0.0, "OTH": 0.0})
sh["cash_benefit_share"] = cash_pool / cash_pool.sum(); sh["inkind_market_share"] = kind_pool / kind_pool.sum()
sh["inkind_nonmarket_share"] = pd.Series({"PEN": 0.0, "MED": 0.0, "LTC": 0.0, "OTH": 1.0})
sh.to_csv(f"{out}/SS_Scheme_Allocation_Shares.csv", float_format="%.8f")
pd.DataFrame(ev, columns=["sector", "field", "value_trn", "cell"]).to_csv(f"{out}/SS_Scheme_Evidence_Cells.csv", index=False, float_format="%.8f")
print(F.round(3).T.to_string()); print(sh.round(4).to_string())

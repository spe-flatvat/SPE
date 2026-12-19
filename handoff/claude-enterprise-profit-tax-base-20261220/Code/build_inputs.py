"""Derive fixed annual corporate-sector (NFC+FIN) inputs from the fixed prior ON (Work 79bda945 Results) and SNA FY2024 cells.
usage: python3 -I -B build_inputs.py <work_results_dir> <sna_extracted_dir> <out_dir>"""
import sys, pandas as pd, numpy as np
R, S, O = sys.argv[1:4]
t = pd.read_csv(R + "/Transactions.csv"); k = pd.read_csv(R + "/Kernel_ON_Annual.csv").set_index("year")
u = pd.read_csv(R + "/unpaid_lines.csv")
C = {"NFC", "FIN"}
ext = t[(t.payee.isin(C) ^ t.payer.isin(C))].copy(); ext["s"] = np.where(ext.payee.isin(C), 1, -1) * ext.amount_nominal_trn
PROP_IN = {"property_income_received", "direct_loan_interest", "gg_interest_paid", "property_income_from_abroad"}
PROP_OUT = {"property_income_paid", "direct_deposit_interest", "gg_interest_received", "property_income_to_abroad"}
# dividend share of paid property income, SNA FY2024 (i2 AF11+AF12 / AF8 ; i3 AF11+AF12 / AF8)
def cell(f, c, sec):
    d = pd.read_csv(f"{S}/{f}"); x = d[(d.period == 2024) & (d.period_basis == "FY") & (d.cell == c) & (d.sheet.str.contains("（１）"))]
    assert len(x) == 1, (f, c, len(x)); return float(x.value.iloc[0]) / 1000.0
sna = {}
for sec, f in (("NFC", "2024i2_jp.csv"), ("FIN", "2024i3_jp.csv")):
    sna[sec] = dict(prop_paid=cell(f, "AF8", sec), div=cell(f, "AF11", sec), withdraw=cell(f, "AF12", sec), fdi_re_paid=cell(f, "AF13", sec),
                    balance_net=cell(f, "AF15" if sec == "NFC" else "AF19", sec), os_net=cell(f, "AF21" if sec == "NFC" else "AF25", sec),
                    os_gross=cell(f, "AF22" if sec == "NFC" else "AF26", sec), cfc=cell(f, "AF23" if sec == "NFC" else "AF27", sec),
                    prop_rec=cell(f, "AF24" if sec == "NFC" else "AF28", sec), fdi_re_rec=cell(f, "AF29" if sec == "NFC" else "AF33", sec))
def cell2(f, c):
    d = pd.read_csv(f"{S}/{f}"); x = d[(d.period == 2024) & (d.period_basis == "FY") & (d.cell == c) & (d.sheet.str.contains("（２）"))]
    assert len(x) == 1, (f, c, len(x)); return float(x.value.iloc[0]) / 1000.0
sna["NFC"].update(tax_all=cell2("2024i2_jp.csv", "AF8"), tax_income=cell2("2024i2_jp.csv", "AF9"), saving_net=cell("2024i2_jp.csv", "AF8", "NFC") * 0 + float(pd.read_csv(f"{S}/2024i2_jp.csv").query("period==2024 and period_basis=='FY' and cell=='AF8' and sheet.str.contains('（３）')", engine="python").value.iloc[0]) / 1000.0)
sna["FIN"].update(tax_all=cell2("2024i3_jp.csv", "AF8"), tax_income=cell2("2024i3_jp.csv", "AF9"), saving_net=float(pd.read_csv(f"{S}/2024i3_jp.csv").query("period==2024 and period_basis=='FY' and cell=='AF9' and sheet.str.contains('（３）')", engine="python").value.iloc[0]) / 1000.0)
rows = []
for sec, d in sna.items():
    for kk, v in d.items(): rows.append(dict(sector=sec, item=kk, value_trn=v, source=("2024i2_jp" if sec == "NFC" else "2024i3_jp") + ".csv FY2024"))
pd.DataFrame(rows).to_csv(O + "/SNA_FY2024_Corporate.csv", index=False)
div_share = {s: (sna[s]["div"] + sna[s]["withdraw"]) / sna[s]["prop_paid"] for s in sna}
out = []
for y in range(2026, 2056):
    g = ext[ext.year == y]
    def f(m): return g[m].s.sum()
    # per-sector property paid for dividend share (property_income_paid only is the distributed-income channel)
    pp = {s: -g[(g.payer == s) & (g.item == "property_income_paid")].s.sum() for s in C}
    div_exist = sum(div_share[s] * pp[s] for s in C)
    prop_in = f(g.item.isin(PROP_IN)); prop_out = -f(g.item.isin(PROP_OUT))
    tr = f(g.item.str.startswith("other_current_transfers"))
    tax = -f(g.item == "corporate_tax")
    capex_i = k.NFC_capex[y] + (0 if y == 2026 else 0)
    nl = k.NL_NFC[y] + k.NL_FIN[y]
    ucorp = u[(u.year == y) & (u.item == "corporate_tax") & (u.payer.isin(C))]
    out.append(dict(year=y, gdp_nominal=k.gdp_nominal[y], real_gdp=k.real_gdp[y], os_nfc=k.os_nfc[y], os_fin=k.os_fin[y], os_net=k.os_nfc[y] + k.os_fin[y],
                    os_basis="gross_anchor" if y == 2026 else "net_of_cfc", cfc_model_nominal=k.cfc_model_nominal[y], cfc_cash=k.NFC_CFC_cash[y] if y > 2026 else np.nan,
                    deflator=k.defl[y], capital_open=k.capital_open[y], comp_total=k.comp_total[y],
                    prop_rec=prop_in, prop_paid=prop_out, prop_paid_nondiv=prop_out - div_exist, div_existing=div_exist,
                    transfers_net=tr, tax_existing=tax, tax_unpaid_new=ucorp.unpaid.sum(), capex=(k.I_firm[y] if y > 2026 else np.nan), NL_corp=nl,
                    noncash_in=0.0, noncash_out=0.0))
d = pd.DataFrame(out)
d["residual"] = d.NL_corp - (d.os_net + d.prop_rec - d.prop_paid + d.transfers_net - d.tax_existing + d.cfc_cash - d.capex)
d.to_csv(O + "/Fixed_Annual_Corporate_Inputs.csv", index=False)
print(d[["year", "os_net", "prop_rec", "prop_paid", "div_existing", "tax_existing", "cfc_cash", "capex", "NL_corp", "residual"]].round(2).iloc[[0, 1, 2, 10, 20, 29]].to_string())
print({s: round(v, 4) for s, v in div_share.items()})

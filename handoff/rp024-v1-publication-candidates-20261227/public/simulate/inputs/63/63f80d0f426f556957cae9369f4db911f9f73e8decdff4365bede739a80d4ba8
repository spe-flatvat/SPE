"""Load fixed M21 agent-ON claims, derive financing flows (funding = opening deposit + financing flow), build opening state."""
import collections, pandas as pd, numpy as np

def load_work(on_dir):
    t = pd.read_csv(f"{on_dir}/Transactions.csv"); b = pd.read_csv(f"{on_dir}/Balance_Sheets.csv")
    a = pd.read_csv(f"{on_dir}/Bilateral_Arrears.csv")
    cy = collections.defaultdict(list)
    for r in t.itertuples():
        if r.payer != r.payee: cy[r.year].append((r.payer, r.payee, r.item, float(r.amount_nominal_trn)))
    dep = b[b.instrument == "DEP"].set_index(["year", "sector"])
    years = sorted(cy)
    fin = {}; derived_funding = {}
    for y in years:
        net = collections.defaultdict(float)
        for p, q, i, am in cy[y]: net[p] -= am; net[q] += am
        ay = a[a.year == y]; ao = ay.groupby("debtor").unpaid.sum(); ai = ay.groupby("creditor").unpaid.sum()
        f = {}; dfun = {}
        for s in dep.loc[y].index:
            if s == "FIN": continue
            d = dep.loc[(y, s)]
            fw = d.close_asset - net[s] - ao.get(s, 0.0) + ai.get(s, 0.0)
            dfun[s] = fw; f[s] = fw - d.open_asset
        fin[y] = {s: v for s, v in f.items() if abs(v) > 1e-13}; derived_funding[y] = dfun
    opening = {s: float(dep.loc[(years[0], s), "open_asset"]) for s in dep.loc[years[0]].index if s != "FIN"}
    return dict(cy=dict(cy), fin=fin, opening=opening, years=years, work_arrears=a, dep=dep, tx=t, bs=b, derived_funding=derived_funding)

def unid_ident_factory(gdp_by_year, gdp_2024, assistance_2024_trn, abroad_2024_trn):
    """Evidence-based partial identification of GOV->UNID payments (scaled with nominal GDP, uncalibrated); remainder stays UNID."""
    def fn(y, amount):
        g = gdp_by_year[y] / gdp_2024
        parts = []
        a1 = min(assistance_2024_trn * g, amount); parts.append(("HH", "gov_social_assistance_cash_identified", a1))
        a2 = min(abroad_2024_trn * g, amount - a1); parts.append(("ROW", "gov_current_transfer_abroad_identified", a2))
        return [p for p in parts if p[2] > 0]
    return fn

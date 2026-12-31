"""Income formation / redistribution run on the fixed B12-12 SQ C-0.5 peacetime path (partial re-derivation; not native convergence).
Hypothesis H1 (tested, not assumed): the old core's 'wage bill' b5_wage_bill (=0.6 x GDP in 2026) corresponds to household net primary income, not to wages.
Modes: OLD (foundation flows) vs INC (this module). Policy-specific rates are NOT embedded: taxes/contributions/benefits are the fixed GFS items; adapters add transfers."""
import sys, os, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
from spe_agents.ledger import Ledger, SECTORS
from spe_agents.model import load, K0, ALPHA, LAB_EXP, DELTA, Y0
import income_model as M

CLASS = lambda item: item.split(":")[0]

class IncRun:
    def __init__(self, src, opening_csv, P, par=None, adapter=None, label="INC"):
        self.P, self.par, self.adapter, self.label = P, dict(h1_wage_is_primary=True, imputed_ok=True, ss_cash_share=None, interest_incremental=True, prop_on=True, oth_on=True, ss_reserve_drawdown=False, r_dep=0.0056, r_loan=0.0061), adapter, label
        self.par.update(par or {})
        self.A, self.I, self.N, self.F = load(src); self.led = Ledger(); self.rows = []; self.sec = []; self.nw_prev = None
        import csv
        for r in csv.DictReader(open(opening_csv, encoding="utf-8")):
            (self.led.A if r["side"] == "A" else self.led.L)[r["sector"]][r["instrument"]] += float(r["value_trn"])
        self.led.fin_sync(); L = self.led
        fa, fl = sum(L.A["FIN"].values()), sum(L.L["FIN"].values()); L.A["FIN"]["OTHER"] += fl - fa
        self.open_dep = {s: L.A[s]["DEP"] for s in SECTORS}; self.open_loan = {s: L.L[s]["LOAN"] for s in SECTORS}
        self.K = float(self.I.loc[2026, "capital_open"]); self.nw_prev = {s: self._nw(s) for s in SECTORS}
        P = self.P; self.gdpO = P["gdp_gdp"]; self.primO = P["HH_prim_net"]
        gg_cash, gg_ink = P["GG_cash_ben"], P["GG_inkind_paid"]
        self.cash_share = self.par["ss_cash_share"] if self.par["ss_cash_share"] is not None else gg_cash / (gg_cash + gg_ink)
        self.mk_share = 0.0 if gg_ink == 0 else (P["HH_inkind_mk"] / (P["HH_inkind_mk"] + P["GG_inkind_paid"] - P["HH_inkind_mk"]))  # market purchases / GG in-kind (GG pays all market purchases; NPISH non-market sits in HH_inkind_nm)
        self.mk_share = P["HH_inkind_mk"] / gg_ink
    def _nw(self, s): return sum(self.led.A[s].values()) - sum(self.led.L[s].values())
    def run(self, years=range(2026, 2056)):
        for t in years: self.year(t)
        return self
    def trial(self, t):
        """Trial year: compute on a deep copy of the state and discard it (no mutation of the committed ledger / rows)."""
        import copy
        snap = (copy.deepcopy(self.led), len(self.rows), dict(self.nw_prev)); n0 = len(self.rows)
        self.year(t); res = dict(self.rows[-1]); trial_ledger = self.led
        self.led, _, self.nw_prev = snap; del self.rows[n0:]
        return res
    def year(self, t):
        L, P, par = self.led, self.P, self.par; a, iv, n = self.A.loc[t], self.I.loc[t], self.N.loc[t]
        cen, loc, ss, gg = (self.F[k].loc[t] for k in ("CENTRAL", "LOCAL", "SOCIAL_SECURITY", "GENERAL_GOVERNMENT"))
        L.begin_year(t); gdp = float(n["nominal_gdp_trn"]); defl = float(n["implicit_gdp_deflator"]); k = gdp / self.gdpO
        Pt = float(n["b5_wage_bill"]); I_nom = float(iv["nominal_realized_formation_at_output_price"]); I_nom = 0.0 if pd.isna(I_nom) else I_nom
        C_old = float(n["consumption_real_trn"]) * defl
        emp, hhc = float(n["b5_employer_contribution"]), float(n["b5_household_contribution"]); contrib = float(n["social_contributions"]); imp = contrib - emp - hhc
        itx, vat, ctx, otx = (float(n[x]) for x in ("income_tax", "consumption_tax", "corporate_tax", "other_tax"))
        acct = {s: {} for s in M.SECT}
        # ---------- income formation (GDP income side) ----------
        if par["h1_wage_is_primary"]:
            comp = Pt * P["HH_comp"] / P["HH_prim_net"]; os_hh = Pt * P["HH_os_net"] / P["HH_prim_net"]
            ph_rec, ph_pay = Pt * P["HH_prop_rec"] / P["HH_prim_net"], Pt * P["HH_prop_pay"] / P["HH_prim_net"]
        else:                                    # OLD interpretation: wage bill = wages; employer contribution on top; HH OS/property not separated
            comp = Pt + emp; os_hh = 0.0; ph_rec = ph_pay = 0.0
        wages = comp - emp
        dep_nom = float(iv["depreciation"]) * defl            # model CFC (B11 delta x K), real->nominal; differs from SNA CFC (see Results)
        subs = P["gdp_subs"] / self.gdpO * gdp; tprod = vat + otx
        os_tot = gdp - comp - (tprod - subs) - dep_nom        # balancing item by SNA definition
        fin_sh = P["FIN_os_net"] / (P["FIN_os_net"] + P["NFC_os_net"]); os_fin = max(0.0, (os_tot - os_hh) * fin_sh); os_nfc = os_tot - os_hh - os_fin
        # ---------- expenditure side ----------
        hh_c = C_old * P["HH_cons"] / P["gdp_Cpriv"]; npish_c = C_old - hh_c
        sh = {s: P[s + "_GFCF"] / P["gdp_GFCF"] for s in ("HH", "NFC", "FIN", "GG", "NPISH")}
        cap = {s: I_nom * v for s, v in sh.items()}
        cs = {x: P[x + "_CFC"] / P["gdp_cfc"] for x in ("HH", "NFC", "FIN", "GG", "NPISH")}       # observed CFC shares by sector, applied to the model CFC (B11 delta x K)
        cfc = {x: dep_nom * v for x, v in cs.items()}
        noncash_g = cfc["GG"] + cfc["NPISH"]          # CFC embedded in government/NPISH non-market output is a non-cash cost: not paid to any producer
        unid_dem = gdp - C_old - I_nom - noncash_g
        # ---------- cash flows (ledger) ----------
        pay = L.pay
        pay("HH", "NFC", "consumption_incl_vat", hh_c); pay("NPISH", "NFC", "consumption", npish_c)
        for s, nm in (("HH", "HH"), ("FIN", "FIN"), ("GOV", "GG"), ("NPISH", "NPISH")):
            pay(s, "NFC", "capex_purchase", cap[nm])
        pay("UNID", "NFC", "demand_remainder_unidentified", unid_dem)
        pay("NFC", "HH", "wage", wages); pay("NFC", "SS", "employer_contribution", emp); pay("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent", os_hh + cfc["HH"]); pay("NFC", "FIN", "gross_os_fin", os_fin + cfc["FIN"])
        pay("NFC", "GOV", "consumption_tax", vat); pay("NFC", "GOV", "other_production_tax", otx); pay("GOV", "NFC", "production_subsidies", subs)
        pay("HH", "GOV", "income_tax", itx); pay("HH", "SS", "household_contribution", hhc); pay("UNID", "SS", "imputed_contribution_unclassified_payer", imp)
        ctx_n = ctx * P["NFC_tax"] / (P["NFC_tax"] + P["FIN_tax"]); pay("NFC", "GOV", "corporate_tax", ctx_n); pay("FIN", "GOV", "corporate_tax", ctx - ctx_n)
        ben = float(ss["primary_expenditure"]); b_cash = ben * self.cash_share; b_mk = ben * (1 - self.cash_share) * self.mk_share; b_nm = ben * (1 - self.cash_share) - b_mk
        pay("SS", "HH", "ss_cash_benefits", b_cash); pay("SS", "NFC", "ss_inkind_market_purchases", b_mk); pay("SS", "UNID", "ss_inkind_nonmarket_provision_unclassified", b_nm)
        t_ss = float(ss["primary_revenue"]) - contrib; pay("GOV", "SS", "gov_to_ss_transfer", t_ss)
        other_rev = float(gg["primary_revenue"]) - float(gg["tax"]) - contrib; pay("UNID", "GOV", "other_revenue_unclassified_payer", other_rev)
        gov_ext = float(gg["primary_expenditure"]) - ben; rest = gov_ext - cap["GG"] - subs
        pay("GOV", "UNID", "gov_expenditure_unclassified_payee", rest)
        pay("GOV", "FIN", "gg_interest_paid", float(cen["interest_paid"] + loc["interest_paid"])); pay("SS", "FIN", "gg_interest_paid", float(ss["interest_paid"]))
        pay("FIN", "GOV", "gg_interest_received", float(cen["interest_received"] + loc["interest_received"])); pay("FIN", "SS", "gg_interest_received", float(ss["interest_received"]))
        # property income and other transfers via clearing account CLR (bilateral matrix not retrieved); observed ratios, incremental interest on stock changes
        inc = par["interest_incremental"]
        di = (par["r_dep"] * (L.A["HH"]["DEP"] - self.open_dep["HH"]) if inc else 0.0); dl = (par["r_loan"] * (L.L["NFC"]["LOAN"] - self.open_loan["NFC"]) if inc else 0.0)
        dn = (par["r_dep"] * (L.A["NFC"]["DEP"] - self.open_dep["NFC"]) if inc else 0.0)
        pr = lambda key: P[key] * k
        prop = {"HH": (ph_rec + di, ph_pay), "NFC": (pr("NFC_prop_rec") + dn, pr("NFC_prop_pay") + dl), "FIN": (pr("FIN_prop_rec") + dl, pr("FIN_prop_pay") + di + dn), "NPISH": (pr("NPISH_prop_rec"), pr("NPISH_prop_pay"))}
        for s, (r_, p_) in (prop.items() if par["prop_on"] else []): pay("CLR", s, "property_income_received", r_); pay(s, "CLR", "property_income_paid", p_)
        if par["prop_on"]: pay("ROW", "CLR", "property_income_from_abroad", pr("ROW_prop_pay")); pay("CLR", "ROW", "property_income_to_abroad", pr("ROW_prop_rec"))
        oth = {"HH": (P["HH_oth_rec"] * k, P["HH_oth_pay"] * k), "NFC": (P["NFC_oth_rec"] * k, P["NFC_oth_pay"] * k), "FIN": (P["FIN_oth_rec"] * k, P["FIN_oth_pay"] * k), "NPISH": (P["NPISH_oth_rec"] * k, 0.0)}
        for s, (r_, p_) in (oth.items() if par["oth_on"] else []): pay("CLR", s, "other_current_transfers_received", r_); pay(s, "CLR", "other_current_transfers_paid", p_)
        if par["oth_on"]: pay("ROW", "CLR", "other_current_transfers_from_abroad", P["ROW_oth_pay"] * k); pay("CLR", "ROW", "other_current_transfers_to_abroad", P["ROW_oth_rec"] * k)
        if self.adapter:
            for tr in self.adapter.extra_transfers(t, None): pay(tr.payer, tr.payee, "ART:" + tr.item, tr.amount)
        iss = float(cen["net_issuance"])
        if iss: L.issue_bond("GOV", "FIN", iss)
        if par["ss_reserve_drawdown"]:   # diagnostic only (legal conditions unconfirmed): SS sells its OTHER assets to FIN against deposits when DEP is negative
            x = min(max(0.0, -L.A["SS"]["DEP"]), L.A["SS"]["OTHER"])
            if x > 0:
                L.A["SS"]["OTHER"] -= x; L._flow[("SS", "OTHER")] -= x; L.A["SS"]["DEP"] += x; L._flow[("SS", "DEP")] += x
                L.A["FIN"]["OTHER"] += x; L.sector_acct[(t, "SS")]["fin:reserve_drawdown"] += x
        L.settle_year(borrow_sectors=("NFC", "HH", "NPISH"))
        L.end_year()
        # ---------- sector accounts (cash+imputed basis, SNA-like) ----------
        net_soc_hh = hhc + 0.0
        pf = 1.0 if par["prop_on"] else 0.0; of = 1.0 if par["oth_on"] else 0.0
        hh_prim = wages + emp + os_hh + pf * (ph_rec + di - ph_pay)           # comp incl. employer contribution (SNA)
        hh_disp = hh_prim - itx - (hhc + emp) + of * (oth["HH"][0] - oth["HH"][1]) + b_cash
        acct["HH"] = dict(comp=wages + emp, os=os_hh, prop_rec=pf * (ph_rec + di), prop_pay=pf * ph_pay, primary=hh_prim, income_tax=itx, soc_contr=hhc + emp, cash_benefits=b_cash, other_net=of * (oth["HH"][0] - oth["HH"][1]), disposable=hh_disp, consumption=hh_c, saving=hh_disp - hh_c, capex=cap["HH"])
        nfc_prim = os_nfc + prop["NFC"][0] - prop["NFC"][1]; nfc_disp = nfc_prim - ctx_n - oth["NFC"][1] + oth["NFC"][0] + subs + 0.0   # subsidies enter NFC primary in SNA (t-s on products); shown separately
        acct["NFC"] = dict(os=os_nfc, prop_rec=prop["NFC"][0], prop_pay=prop["NFC"][1], primary=nfc_prim, corp_tax=ctx_n, disposable=nfc_disp, saving=nfc_disp, capex=cap["NFC"])
        row = dict(year=t, mode=self.label, gdp_nominal=gdp, P_old_wage_bill=Pt, comp_total=comp, comp_over_gdp=comp / gdp, wage_cash=wages, employer_contrib=emp, os_hh=os_hh, os_nfc=os_nfc, os_fin=os_fin, os_total=os_tot, cfc_model_nominal=dep_nom,
                   tprod=tprod, subs=subs, C_hh=hh_c, C_npish=npish_c, I_nom=I_nom, unid_demand=unid_dem, cash_share=self.cash_share, ss_benefits=ben, ss_cash=b_cash, ss_inkind_market=b_mk, ss_inkind_nonmarket=b_nm, gov_rest_unid=rest, imputed_contrib=imp)
        nl = {s: sum(v for kk, v in L.sector_acct[(t, s)].items() if kk.startswith("receipt:")) - sum(v for kk, v in L.sector_acct[(t, s)].items() if kk.startswith("outlay:")) for s in SECTORS}
        nw = {s: self._nw(s) for s in SECTORS}
        for s in SECTORS: row[f"NL_{s}"] = nl[s]; row[f"dNW_{s}"] = nw[s] - self.nw_prev[s]; row[f"NW_{s}"] = nw[s]; row[f"DEP_{s}"] = L.A[s]["DEP"]
        row["LOAN_L_NFC"] = L.L["NFC"]["LOAN"]; row["LOAN_L_HH"] = L.L["HH"]["LOAN"]
        for s, d in (("HH", acct["HH"]), ("NFC", acct["NFC"])):
            for kk, v in d.items(): row[f"{s}_{kk}"] = v
        row["HH_nl_from_accounts"] = acct["HH"]["saving"] - cap["HH"]            # saving(net of CFC?) -> cash basis check; CFC_HH treated inside OS as non-cash
        row["gg_pb_fixed"] = float(a["gg_pb"]); self.rows.append(row); self.nw_prev = nw

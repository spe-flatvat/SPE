"""SPE_BASE_ACCOUNT=SNA_FY2024 (default OFF): rebuild the 2026 fixed anchor row on the same
definitions as the behaviour years. Ratios are FY2024 SNA flows over FY2024 nominal GDP (observed
package), applied to the model's 2026 nominal GDP. Opening 2026 stocks, the capital stock path, the
wage bill and every non-2026 year are untouched. Every new flow has a payer and a payee.

Changed for t == 2026 only:
  - private consumption, gross fixed capital formation and CFC take the observed ratios
    (stub: consumption 60% of GDP, formation 0, CFC 0);
  - exports and imports are identified instead of being inside "demand_remainder_unidentified",
    which now holds only the non-SS government purchases (the anchor formation turns payroll and
    domestic supplies into identified public claims) and the statistical residual;
  - SS market purchases of in-kind benefits are part of government consumption (the stub paid
    them to NFC on top of demand that already summed to GDP);
    Exports and imports are recorded gross in the row but settled net: a gross export receipt\n    would have to come out of non-resident yen that the anchor year does not provide, and the\n    unpaid amount would be carried into 2027 as arrears;\n  - owner-occupied housing services and NPISH CFC are non-cash, as in the behaviour years.
The remaining residual stays visible as unid_demand (rounding and statistical discrepancy).
"""
import inspect
import os
import textwrap

MODE = os.getenv("SPE_BASE_ACCOUNT", "")
if MODE not in ("", "SNA_FY2024"):
    raise ValueError("Unknown base-account mode: " + MODE)


def _patch(src, old, new):
    if src.count(old) != 1:
        raise ValueError(("base-account patch anchor", old, src.count(old)))
    return src.replace(old, new)


def apply(run_income):
    if not MODE or getattr(run_income.IncRun.year, "base_account", False):
        return
    src = textwrap.dedent(inspect.getsource(run_income.IncRun.year))
    src = _patch(src, 'C_old = float(n["consumption_real_trn"]) * defl',
                 'C_old = (P["gdp_Cpriv"] / P["gdp_gdp"] * gdp) if t == 2026 else float(n["consumption_real_trn"]) * defl')
    src = _patch(src, "I_nom = 0.0 if pd.isna(I_nom) else I_nom\n",
                 'I_nom = 0.0 if pd.isna(I_nom) else I_nom\n    if t == 2026: I_nom = P["gdp_GFCF"] / P["gdp_gdp"] * gdp\n')
    src = _patch(src, 'dep_nom = float(iv["depreciation"]) * defl',
                 'dep_nom = (P["gdp_cfc"] / P["gdp_gdp"] * gdp) if t == 2026 else float(iv["depreciation"]) * defl')
    src = _patch(src, "unid_dem = gdp - C_old - I_nom - noncash_g\n",
                 """unid_dem = gdp - C_old - I_nom - noncash_g
    g_cash = x_nom = m_nom = g_gov = owner_service = owner_os = owner_cfc = npish_noncash = 0.0
    if t == 2026:
        ratio = gdp / P["gdp_gdp"]
        g_cash = P["gdp_G"] * ratio - cfc["GG"]                      # government consumption excluding its CFC
        x_nom, m_nom = P["gdp_X"] * ratio, P["gdp_M"] * ratio
        g_gov = g_cash - float(ss["primary_expenditure"]) * (1 - self.cash_share) * self.mk_share   # part not bought by SS
        if "owner_service_ratio" in P and os.getenv("SPE_GOV_INCOME") == "FULL":
            owner_service = gdp * P["owner_service_ratio"]
            owner_os = os_hh * P["owner_os_share"]; owner_cfc = cfc["HH"] * P["owner_cfc_share"]
        npish_noncash = cfc["NPISH"]
        unid_dem = gdp - C_old - I_nom - cfc["GG"] - x_nom + m_nom - (g_cash - g_gov)   # keeps the non-SS government purchases, from which the anchor formation forms the public claims
""")
    src = _patch(src, 'pay("HH", "NFC", "consumption_incl_vat", hh_c); pay("NPISH", "NFC", "consumption", npish_c)',
                 'pay("HH", "NFC", "consumption_incl_vat", hh_c - owner_service); pay("NPISH", "NFC", "consumption", npish_c - npish_noncash)')
    src = _patch(src, 'pay("UNID", "NFC", "demand_remainder_unidentified", unid_dem)\n',
                 'pay("UNID", "NFC", "demand_remainder_unidentified", unid_dem)\n'
                 '    pay("NFC", "ROW", "base_year_net_imports", m_nom - x_nom)\n')
    src = _patch(src, 'pay("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent", os_hh + cfc["HH"])',
                 'pay("NFC", "HH", "gross_os_hh_mixed_and_imputed_rent", os_hh + cfc["HH"] - owner_os - owner_cfc)')
    src = _patch(src, 'row["gg_pb_fixed"] = float(a["gg_pb"]); self.rows.append(row)',
                 """row["gg_pb_fixed"] = float(a["gg_pb"])
    if t == 2026:
        row.update(BASE_account=MODE_, X=x_nom, M=m_nom, G_cash=g_cash, G_noncash_cfc=cfc["GG"],
                   I_firm=cap["NFC"] + cap["FIN"], I_gg=cap["GG"], I_npish=cap["NPISH"], HH_housing_inv=cap["HH"],
                   HH_cfc=cfc["HH"], NFC_CFC_cash=cfc["NFC"], owner_cfc=owner_cfc,
                   HH_market_consumption=hh_c - owner_service, BASE_owner_service=owner_service,
                   BASE_formation_real=I_nom / defl, BASE_depreciation_real=dep_nom / defl,
                   gdp_expenditure_side=hh_c + npish_c + I_nom + g_cash + cfc["GG"] + x_nom - m_nom + unid_dem - g_gov,
                   BASE_government_purchases_non_ss=g_gov, BASE_statistical_residual=unid_dem - g_gov)
    self.rows.append(row)""")
    scope = run_income.__dict__
    scope["MODE_"] = MODE
    scope.setdefault("os", os)
    local = {}
    exec(compile(src, "BaseAccount:IncRun.year", "exec"), scope, local)
    local["year"].base_account = True
    run_income.IncRun.year = local["year"]

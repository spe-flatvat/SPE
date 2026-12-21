"""Education / land / real-estate taxable-base formation and overlap with the existing identified VAT base (trillion JPY, caller-consistent).

Nothing here creates deposits, credit or debt cancellation.  Unidentified inputs are None and propagate as None (never zero, never a residual plug).
Static rule evaluation on delivered bases: not an endogenous policy effect.  Medical diagnostic parameters (46/59 %) are NOT reused for other sectors.
"""
import f_base as F, tax_policy as T

# existing-law status (NTA: 消費税法別表第二, 基本通達6-11-1 etc.) x classification under the formal F principle (all non-financial transactions taxable)
_TX = {"EDU_TUITION": ("EXEMPT_NOW", "NEW_BASE"),            # 授業料・入学金・施設設備費 of 学校教育法第1条校 etc. (NTA 6-11-1)
       "EDU_JUKU": ("TAXABLE_NOW", "ALREADY_IN_BASE"),       # non-qualifying private tutoring / classes
       "EDU_PUBLIC_NONMARKET": ("NONE", "NONMARKET"),       # publicly provided schooling: no consideration
       "EDU_SUBSIDY": ("NONE", "SUBSIDY"),                   # public funding is not consideration for a sale
       "LAND_TRANSFER": ("EXEMPT_NOW", "ASSET_TRANSFER"),    # 土地の譲渡・貸付け (NTA 6225)
       "LAND_LEASE": ("EXEMPT_NOW", "NEW_BASE"),
       "BLDG_NEW": ("TAXABLE_NOW", "ALREADY_IN_BASE"),       # new construction already taxable
       "BLDG_TRANSFER_USED": ("MIXED", "ASSET_TRANSFER"),
       "RES_RENT": ("EXEMPT_NOW", "NEW_BASE"),               # 住宅の貸付け
       "BIZ_RENT": ("TAXABLE_NOW", "ALREADY_IN_BASE"),       # 事務所等の家賃
       "IMPUTED_RENT": ("NONE", "NON_TRANSACTION"),          # SNA owner-occupier imputation
       "FIN": ("EXEMPT_NOW", "EXCLUDED_FINANCIAL")}          # formal F: 金融取引を除く
def tx_class(kind):
    if kind not in _TX: raise ValueError("unknown kind")
    return _TX[kind]
_CAT = {"EDU_TUITION": T.EDU, "LAND_LEASE": T.LAND, "LAND_TRANSFER": T.LAND, "RES_RENT": T.RENT}

def new_base(total, existing_taxed, nonmarket, subsidy):
    """New qualifying sales of a category = total - already taxable - non-market - subsidy.  Any unidentified component -> None (not zero)."""
    parts = (total, existing_taxed, nonmarket, subsidy)
    if any(p is None for p in parts): return None
    F._chk(*parts)
    if existing_taxed + nonmarket + subsidy > total + 1e-12: raise ValueError("components exceed total")
    return total - existing_taxed - nonmarket - subsidy

def overlap_increment(base, r_new, in_existing):
    """Tax increment from adding a category to the base at r_new.  in_existing True: the category already sits inside the identified consumption base (taxed at the
    policy rate there) -> increment 0 and the tax is a removed duplicate.  False: full tax.  None: unidentified overlap -> interval [0, tax]."""
    if base is None: return None
    t = F.vat_in_gross(base, r_new)
    if in_existing is True: return dict(lo=0.0, hi=0.0, duplicate_removed=t, status="IN_EXISTING_BASE")
    if in_existing is False: return dict(lo=t, hi=t, duplicate_removed=0.0, status="NEW")
    return dict(lo=0.0, hi=t, duplicate_removed=None, status="UNIDENTIFIED_OVERLAP")

def staged_increment(base, year, cat, in_existing):
    """Broadening staged by tax_policy.broaden_share_f (2033-35, WORK_ASSUMPTION) at rate_f."""
    if base is None: return None
    sh = T.broaden_share_f(year, cat); r = T.rate_f(year, cat)
    if r is None or sh == 0: return dict(lo=0.0, hi=0.0, duplicate_removed=0.0, status="NOT_YET")
    return overlap_increment(base * sh, r, in_existing)

def accrue_sale(ledger, inv_id, kind, delivered, cash, credit, rate, policy_includes, kind_flow="NEW_SALE"):
    """Invoice-level accrual.  Only NEW_BASE kinds (or an asset transfer explicitly included by policy) accrue new tax; others record why not."""
    cls = tx_class(kind)[1]; key = (inv_id, _CAT.get(kind, kind))
    if cls == "NEW_BASE": return {**ledger.accrue(inv_id, _CAT[kind], delivered, cash, credit, rate, kind=kind_flow), "class": cls, "status": "ACCRUED"}
    if cls == "ASSET_TRANSFER":
        if policy_includes is None: return dict(key=key, accrued=0.0, cash_remit=0.0, unpaid=0.0, entries=[], **{"class": cls}, status="UNIDENTIFIED_POLICY")
        if policy_includes: return {**ledger.accrue(inv_id, T.LAND, delivered, cash, credit, rate, kind=kind_flow), "class": cls, "status": "ACCRUED_ASSET_TRANSFER_NO_GDP"}
        return dict(key=key, accrued=0.0, cash_remit=0.0, unpaid=0.0, entries=[], **{"class": cls}, status="EXCLUDED_BY_POLICY")
    return dict(key=key, accrued=0.0, cash_remit=0.0, unpaid=0.0, entries=[], **{"class": cls}, status="NO_NEW_TAX")

def sector_year(base_gross, r, share, theta, rho0, phi, in_existing, on=True):
    """One year of a non-medical broadened sector.  theta (taxable purchases / receipts) has NO observation outside medicine -> pass None to keep credit unidentified.
    No compensation (kappa=0) is assumed: the formal text names compensation only for medicine."""
    z = dict(sales_tax=0.0, sales_tax_lo=0.0, credit=0.0, elimination=0.0, nondeductible=0.0, gov_net=0.0, inst_net=0.0, payer_net=0.0, payable=0.0,
             refund_liability=0.0, duplicate_removed=0.0, status="OFF")
    if not on: return z
    if base_gross is None: return dict(sales_tax=None, sales_tax_lo=None, credit=None, elimination=None, nondeductible=None, gov_net=None, inst_net=None, payer_net=None,
                                       payable=None, refund_liability=None, duplicate_removed=None, status="BASE_UNIDENTIFIED")
    full = F.sales_tax(base_gross * share, r, phi)
    if in_existing is True: return {**z, "duplicate_removed": full, "status": "IN_EXISTING_BASE"}
    if theta is None:
        d = dict(sales_tax=full, sales_tax_lo=(0.0 if in_existing is None else full), credit=None, elimination=None, nondeductible=None, gov_net=None, inst_net=None,
                 payer_net=None, payable=None, refund_liability=None, duplicate_removed=None, status="CREDIT_UNIDENTIFIED")
        return d
    m = F.medical_year(base_gross, r, share, theta, rho0, phi, 0.0, "KEEP")
    out = dict(sales_tax=m["sales_tax"], sales_tax_lo=(0.0 if in_existing is None else m["sales_tax"]), credit=m["credit"], elimination=m["elimination"],
               nondeductible=m["nondeductible"], gov_net=m["gov_net"], inst_net=m["inst_net"], payer_net=m["payer_net"], payable=m["payable"],
               refund_liability=m["refund_liability"], duplicate_removed=(None if in_existing is None else 0.0), status="UNIDENTIFIED_OVERLAP" if in_existing is None else "NEW")
    return out

def pool_from_identified(delta_vs_sq_identified, new_sector_net, medical_net):
    """Allocation-eligible increase from CONFIRMED identified sources only.  A None sector contribution (unidentified) adds nothing."""
    s = (0.0 if new_sector_net is None else new_sector_net) + (0.0 if medical_net is None else medical_net)
    return max(0.0, delta_vs_sq_identified + s)

def sna_cell(xlsx, coord):
    """SNA table 12 (年度) cell value converted from 10 billion... unit is １０億円 -> trillion JPY."""
    import openpyxl
    return openpyxl.load_workbook(xlsx, data_only=True)["年度"][coord].value / 1000.0
def sna_label(xlsx, coord):
    import openpyxl
    return str(openpyxl.load_workbook(xlsx, data_only=True)["年度"][coord].value)

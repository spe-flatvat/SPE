"""F broadening tax base / input-tax-credit / 損税 structure as pure functions (trillion JPY, caller-consistent).

Nothing here creates deposits, credit or debt cancellation.  Unidentified bases are returned as None and never filled by a residual.
Static rule evaluation on delivered bases: NOT an endogenous effect.  Parameters theta / rho0 / kappa / phi are DIAGNOSTIC sensitivities unless a caller
labels them OBSERVED; the formal F text fixes none of them.
"""
from math import fsum

def _chk(*v):
    for x in v:
        if x != x or x < 0: raise ValueError("negative or NaN input")

def vat_in_gross(gross, rate):
    _chk(gross, rate); return gross * rate / (1 + rate)

# ---- sales-side tax with price pass-through -------------------------------------------------------------------------------------
def sales_tax(S0, r, phi=0.0):
    """Tax on tax-inclusive receipts when a share phi of the new tax is passed into prices/fees.  S1 = S0 + phi*T, T = r*S1/(1+r)  =>  T = r*S0/(1+r-phi*r)."""
    _chk(S0, r, phi)
    if phi > 1: raise ValueError("phi > 1")
    return r * S0 / (1 + r - phi * r)

def embedded_tax(P_gross, r):
    """Tax embedded in DELIVERED tax-inclusive taxable purchases."""
    return vat_in_gross(P_gross, r)

def vat_return(T, C):
    """Output tax T, input credit C.  A negative net is a refund LIABILITY of the government, reported separately (never netted into another source)."""
    _chk(T, C)
    return dict(payable=max(T - C, 0.0), refund_liability=max(C - T, 0.0), net=T - C)

# ---- input-credit split: 損税 elimination vs remaining non-deductible tax --------------------------------------------------------
def taxable_ratio(rho0, share):
    """Taxable share of sales: existing taxable share rho0 plus the broadened part (1-rho0)*share."""
    _chk(rho0, share)
    if rho0 > 1 or share > 1: raise ValueError("ratio > 1")
    return rho0 + (1 - rho0) * share

def input_credit_split(P_gross, r, rho0, share):
    """Proportional (taxable-sales ratio) credit.  nondeductible = embedded tax not creditable under the rule in force;
    elimination = increase in credit versus the current-law ratio rho0 (this is the 損税 elimination; it is NOT the remaining non-deductible amount)."""
    E = embedded_tax(P_gross, r); rho = taxable_ratio(rho0, share)
    return dict(embedded=E, credit=E * rho, nondeductible=E * (1 - rho), elimination=E * (rho - rho0), nondeductible_current=E * (1 - rho0))

# ---- existing compensation (補てん) overlap -------------------------------------------------------------------------------------
def compensation_overlap(K, elimination, mode):
    """KEEP: both the credit and the fee add-on are kept -> the overlap min(K, elimination) is a duplicate benefit (flagged, removed in net_inst_dedup).
    ABOLISH: the fee add-on K is removed; payers save K.  Without a formal basis this is DIAGNOSTIC only."""
    _chk(K, elimination)
    if mode not in ("KEEP", "ABOLISH"): raise ValueError("mode")
    ov = min(K, elimination)
    if mode == "KEEP": return dict(overlap=ov, duplicate_flag=ov > 0, net_inst_dedup=elimination - ov, payer_saving=0.0)
    return dict(overlap=0.0, duplicate_flag=False, net_inst_dedup=elimination - K, payer_saving=K)

# ---- burden attribution of passed-through tax -----------------------------------------------------------------------------------
def payer_split(T, phi, shares):
    """Passed-through part phi*T is paid by insurer/patient/public by payment shares; the institution bears the rest."""
    _chk(T, phi)
    if phi > 1: raise ValueError("phi > 1")
    if abs(fsum(shares.values()) - 1.0) > 1e-9 or any(v < 0 for v in shares.values()): raise ValueError("shares must sum to 1")
    out = {k: phi * T * v for k, v in shares.items()}; out["institution"] = (1 - phi) * T
    return out

# ---- real estate / education bases -----------------------------------------------------------------------------------------------
_RE = {"LAND_TRANSFER": "ASSET_TRANSFER", "BLDG_TRANSFER": "ASSET_TRANSFER", "LAND_LEASE": "SERVICE", "RES_RENT": "SERVICE", "BIZ_RENT": "SERVICE"}
def classify_real_estate(kind):
    if kind not in _RE: raise ValueError("unknown real-estate kind")
    return _RE[kind]

def consumption_addition(kind, amount):
    """Asset transfers are never added to GDP / consumption; rents (services) are."""
    _chk(amount); return amount if classify_real_estate(kind) == "SERVICE" else 0.0

def taxable_base(kind, amount, policy_includes):
    """Tax base of a real-estate flow.  policy_includes None = formal F text leaves the treatment to later design -> None (unidentified, never zero)."""
    _chk(amount); classify_real_estate(kind)
    if policy_includes is None: return None
    return amount if policy_includes else 0.0

def education_base(tuition, incidental, public_cost):
    """Education sales = tuition + incidental charges actually paid to institutions; public cost is production cost, not a sale.  None if a sales item is unidentified."""
    if tuition is None or incidental is None: return None
    _chk(tuition, incidental)
    if public_cost is not None: _chk(public_cost)
    return tuition + incidental

# ---- refund liability vs actual payment -----------------------------------------------------------------------------------------
class RefundLedger:
    """A refund claim is a government liability; payment is limited by cash actually available (no automatic funding, no deletion of the liability)."""
    def __init__(self): self.claims = {}
    def claim(self, filing_id, amount):
        _chk(amount)
        if filing_id in self.claims: raise ValueError("duplicate refund claim")
        self.claims[filing_id] = amount
    def pay(self, filing_id, cash_cap):
        _chk(cash_cap); paid = min(cash_cap, self.claims[filing_id]); self.claims[filing_id] -= paid; return paid
    def outstanding(self, filing_id): return self.claims[filing_id]

# ---- one year of the medical sector (aggregate representative) --------------------------------------------------------------------
def medical_year(base_gross, r, share, theta, rho0, phi, kappa, comp_mode, on=True):
    """base_gross : tax-inclusive receipts of medical institutions paid in cash (OBSERVED in the model, Work 989a56b7 medical_domestic_cash_base)
       share      : broadened share of that base in the tax base (staged 1/3,2/3,1; WORK_ASSUMPTION from prior delivery)
       theta      : taxable purchases (tax-inclusive) / receipts  -> sensitivity, derived from sample 控除対象外 ratio; NOT a model flow
       rho0       : taxable-sales share under current law (0 = all social-insurance sales non-taxable); kappa: share of current non-deductible tax compensated by fee add-ons
       Returns transfers that close: gov_net + inst_net + payer_net = 0."""
    keys = ["sales_tax", "embedded", "credit", "elimination", "nondeductible", "compensation", "overlap", "gov_net", "inst_net", "payer_net", "payable", "refund_liability"]
    if not on:
        d = {k: 0.0 for k in keys}; d["duplicate_flag"] = False; return d
    _chk(base_gross, r, share, theta, rho0, phi, kappa)
    if share > 1 or kappa > 1: raise ValueError("share/kappa > 1")
    T = sales_tax(base_gross * share, r, phi)
    s = input_credit_split(theta * base_gross, r, rho0, share)
    K = kappa * s["nondeductible_current"]
    c = compensation_overlap(K, s["elimination"], comp_mode)
    vr = vat_return(T, s["credit"])
    K_eff = K if comp_mode == "ABOLISH" else 0.0
    inst = phi * T - K_eff - T + s["credit"]; payer = -phi * T + K_eff; gov = T - s["credit"]
    return dict(sales_tax=T, embedded=s["embedded"], credit=s["credit"], elimination=s["elimination"], nondeductible=s["nondeductible"], compensation=K, overlap=c["overlap"],
                duplicate_flag=c["duplicate_flag"], gov_net=gov, inst_net=inst, payer_net=payer, payable=vr["payable"], refund_liability=vr["refund_liability"])

def f_pool(delta_vs_sq_identified, medical_gov_net):
    """Allocation-eligible increase from CONFIRMED identified sources only: max(0, identified F-minus-SQ tax change + medical net).  Unidentified bases add nothing."""
    return max(0.0, delta_vs_sq_identified + medical_gov_net)

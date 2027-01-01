"""Policy interface. A policy provides (1) baseline flow mapping from its fiscal ledger to payer/payee sectors,
(2) optional extra transfers, (3) optional conditional behaviour rules. Sector models contain no policy-specific tax rates."""
from dataclasses import dataclass, field

@dataclass
class Transfer:
    payer: str; payee: str; item: str; amount: float          # nominal trn
    cell: object = None                                      # optional household income-cell index (None = proportional to cell income)

@dataclass
class Rules:
    """Conditional behaviour hooks (all optional; None = base case)."""
    nfc_credit_limit_ratio: float = None   # NFC LOAN <= ratio x nominal GDP (None = unconstrained)
    nfc_min_cash: float = 0.0
    hh_drawdown_rate: float = 0.0          # share of opening HH deposits drawn down for extra consumption (diagnostic)
    hh_mpc_wealth_slope: float = 0.0       # MPC change per +1 of deposits/income above opening ratio (diagnostic, uncalibrated)
    payout_ratio: float = 0.0              # NFC dividend payout from net profit after tax (base 0 = fixed model has none)
    test_capacity_slack: float = 0.0       # TEST-ONLY: artificial real capacity added so that demand-side rules can be exercised when supply binds
    tag: str = "BASE"

class PolicyAdapter:
    name = "BASE"
    def extra_transfers(self, year, state): return []
    def rules(self, year, state): return Rules()
    def old_core_dependencies(self): return []

class SQAdapter(PolicyAdapter):
    """SQ = existing-system maintenance. Baseline GFS extension flows are mapped to sectors; no policy delta transfers.
    Payer mapping parameters are DIAGNOSTIC assumptions (see Data/Parameters.csv)."""
    name = "SQ"
    TAX_PAYER = {"income_tax": ("HH", 1.0), "corporate_tax": ("NFC", 1.0), "consumption_tax": ("HH", 1.0)}
    OTHER_TAX_HH_SHARE = 0.5
    def old_core_dependencies(self):
        return ["GFS tax/contribution/expenditure levels are the 2026 baseline extended by the fixed model (old core, not agent-derived)",
                "household consumption level = fixed 'consumption_real_trn' x deflator (old demand core x B6 factor)",
                "labor_index, technology, desired demand, available orders, allocation transfer = fixed B12-12 series (exogenous in this build)"]

class ArtificialAdapter(PolicyAdapter):
    """Artificial inputs for interface tests only. Never a policy result (F/N3 formal connection is out of scope)."""
    def __init__(self, name, transfers=None, rules=None):
        self.name, self._t, self._r = name, transfers or {}, rules or Rules(tag=name)
    def extra_transfers(self, year, state): return list(self._t.get(year, []))
    def rules(self, year, state): return self._r

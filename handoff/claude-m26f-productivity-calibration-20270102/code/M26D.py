"""SPE M-26d research module (not part of the formal engine).  Every switch unset = the base formulas, bit for bit.

Research switches (default OFF, independent of each other)
  SPE_M26D_BACKLOG=<rho>    0..1.  Firm orders that were placed (funded) but not delivered are carried to the next
                            year with share rho; 1-rho is cancelled.  Orders on the way are counted in the capital
                            gap, so the same shortfall is not ordered twice:
                              orders = max(0, (dep + phi*(target - K - B))*share + B)
                            Nothing undelivered is capitalised.  Reconstruction keeps its own existing backlog.
  SPE_M26D_WAGE=<lambda>    0..1.  Real wage premium from labour shortage, with error correction:
                              w(t) = (1-psi)*w(t-1) + lambda*u(t)*R(t-1),   wage bill x exp(w(t))
                            psi = SPE_M26D_WAGE_ECM (0.28: ESRI labour-share equation 89, converted to a year)
                            R = lagged net return / anchor return, clipped to 0..1 (ability to pay, the factor the
                            investment rule already uses).  SPE_M26D_WAGE_PROFIT=OFF sets R = 1 (diagnostic).
  SPE_M26D_LABORSAVE=<theta> 0..2.  Labour-saving investment.  The firm wants to fill the share theta of the labour
                            shortage, no further than the point where the marginal saving equals its user cost:
                              phi* = min(theta*l, phimax*max(0, 1 - uc/(rho0*w_rel))),  l = (1+u)^((1-s)/0.65) - 1
                              S*   = -(phimax*W/rho0)*ln(1 - phi*/phimax),     order = max(0, dS*S + 0.3*(S* - S))
                            Orders are funded and rationed like other expansion orders.  From the year after
                            delivery, effective labour is L*(1+phi(S)), phi(S) = phimax*(1 - exp(-rho0*S/(phimax*W))).
                            The accounting stock of S stays inside total capital but is taken out of the capital
                            term of the production function, so it is not counted twice.
  SPE_M26D_LSPROD=OFF       diagnostic: the same orders, but no labour augmentation (S is ordinary capital).
Parameters of labour saving (proxies, see the report): SPE_M26D_PHIMAX (0.10), SPE_M26D_RHO (0.30),
SPE_M26D_DELTA_S (0.20).

Labour shortage signal u: unmet demand that lasted two years, min(unmet(t-1), unmet(t-2)) / capacity(t-1), capped 0.3.
It is a proxy: the model has no unemployment and labour is fully employed by construction.
"""
import os
from math import exp, isfinite, log

CAP = 0.3
REAL_RATE = 0.02      # real financing cost in the user cost of labour-saving capital
SPEED = 0.3           # adjustment speed of the labour-saving stock
LABOUR_SHARE = 0.65
STATE = {}            # year -> values at the start of that year (set when the previous year is accepted)
CTX = {}


def _num(name, default, lo, hi):
    raw = os.getenv(name, "")
    if raw == "":
        return default
    value = float(raw)
    if not isfinite(value) or not lo <= value <= hi:
        raise ValueError((name, "out of range", value))
    return value


def rho():
    return _num("SPE_M26D_BACKLOG", None, 0.0, 1.0)


def wage_coef():
    return _num("SPE_M26D_WAGE", None, 0.0, 1.0)


def theta():
    return _num("SPE_M26D_LABORSAVE", None, 0.0, 2.0)


def effect_on():
    raw = os.getenv("SPE_M26D_LSPROD", "")
    if raw not in ("", "OFF"):
        raise ValueError("SPE_M26D_LSPROD must be OFF or unset")
    return raw == ""


def _choice(name, value):
    raw = os.getenv(name, "")
    if raw not in ("", value):
        raise ValueError(name + " must be " + value + " or unset")
    return raw == value


def held_stock(st):
    """Part of capital that is taken out of the capital term."""
    if _choice("SPE_M26F_LSBOOK", "EFFECT"):
        return min(st["s_eff"], st["s_acct"])
    return st["s_acct"]


def active():
    return any(x is not None for x in (rho(), wage_coef(), theta()))


def params():
    return (_num("SPE_M26D_PHIMAX", 0.10, 0.01, 0.4), _num("SPE_M26D_RHO", 0.30, 0.05, 1.0),
            _num("SPE_M26D_DELTA_S", 0.20, 0.02, 0.6))


def start(year):
    return STATE.setdefault(year, dict(backlog=0.0, s_eff=0.0, s_acct=0.0, wage=0.0))


def _unmet(row):
    if "research_desired_volume" not in row:
        return 0.0
    return max(0.0, float(row["research_desired_volume"]) - float(row["research_realized_volume"]))


def ability_to_pay(annual):
    raw = os.getenv("SPE_M26D_WAGE_PROFIT", "")
    if raw not in ("", "OFF"):
        raise ValueError("SPE_M26D_WAGE_PROFIT must be OFF or unset")
    if raw == "OFF":
        return 1.0
    last, anchor = annual[-1], annual[0]
    now = (last["os_nfc"] + last["os_fin"]) / (last["capital_open"] * last.get("capital_price", last["defl"]))
    ref = (anchor["os_nfc"] + anchor["os_fin"]) / (anchor["capital_open"] * anchor["defl"])
    return min(1.0, max(0.0, now / max(0.01, ref)))


def augmentation(stock, base_output):
    """phi(S): share by which effective labour is raised."""
    phimax, rho0, _ = params()
    work = LABOUR_SHARE * base_output
    return phimax * (1.0 - exp(-rho0 * stock / (phimax * work)))


def augment(year, market, kp, labour_exp, capital_exp):
    """Factor on the market part of capacity (called by the production function at the start of a year)."""
    if theta() is None or not effect_on():
        return 1.0
    st = start(year)
    st["mbase"] = 580.0 * market
    stock = st["s_eff"]
    if _choice("SPE_M26F_LSLAG", "1"):
        stock = STATE.get(year - 1, {}).get("s_eff", 0.0)
    st["phi"] = augmentation(stock, 580.0 * market)
    if not 0.0 <= st["s_acct"] < kp:
        raise ValueError(("labour-saving stock outside productive capital", year, st["s_acct"], kp))
    return (1.0 + st["phi"]) ** labour_exp * ((kp - held_stock(st)) / kp) ** capital_exp


def open_year(year, annual, market_share_rent):
    CTX.clear()
    CTX.update(year=year)
    if not active():
        return
    st = start(year)
    one = _unmet(annual[-1])
    two = _unmet(annual[-2]) if len(annual) >= 2 else 0.0
    u = min(CAP, min(one, two) / float(annual[-1]["capacity"]))
    CTX.update(unmet_prior=one, u=u)
    lam = wage_coef()
    if lam is not None:
        psi = _num("SPE_M26D_WAGE_ECM", 0.28, 0.0, 1.0)
        previous = STATE.get(year - 1, {}).get("wage", 0.0)
        pay = ability_to_pay(annual)
        st["wage"] = (1.0 - psi) * previous + lam * u * pay
        CTX.update(ability_to_pay=pay)
    th = theta()
    if th is not None:
        phimax, rho0, delta = params()
        w_rel = 1.0
        if len(annual) >= 2:
            def factor(row):
                wage = float(row["wage_bill"]) / (float(row["defl"]) * float(row["labor"]))
                return wage / (float(row.get("capital_price", row["defl"])) / float(row["defl"]))
            w_rel = factor(annual[-1]) / factor(annual[1])
        gap = (1.0 + u) ** ((1.0 - market_share_rent) / LABOUR_SHARE) - 1.0
        profitable = phimax * max(0.0, 1.0 - (delta + REAL_RATE) / (rho0 * w_rel))
        target_phi = min(th * gap, profitable)
        output_base = float(annual[-1]["real_gdp"])
        if _choice("SPE_M26F_LSBASE", "MARKET"):
            previous = STATE.get(year - 1, {}).get("mbase")
            output_base = previous if previous is not None else output_base * (1.0 - market_share_rent)
        work = LABOUR_SHARE * output_base
        CTX.update(output_base=output_base)
        target = -(phimax * work / rho0) * log(1.0 - target_phi / phimax)
        CTX.update(w_rel=w_rel, labour_gap=gap, phi_profitable=profitable, phi_target=target_phi, s_target=target,
                   s_order=max(0.0, delta * st["s_eff"] + SPEED * (target - st["s_eff"])))


def productive(capital, depreciation, share, depreciation_rate):
    """Take the labour-saving stock out of the capital the ordinary investment rule works on."""
    if theta() is None or not effect_on():
        return capital, depreciation
    held = held_stock(start(CTX["year"]))
    return capital - held, depreciation - depreciation_rate * held / share


def on_order():
    return start(CTX["year"])["backlog"] if rho() is not None else 0.0


def labour_saving_order():
    return CTX.get("s_order", 0.0) if theta() is not None else 0.0


def note_expansion(ordinary, labour_saving):
    if active():
        CTX.update(exp_ordinary=ordinary, exp_ls=labour_saving)


def wage_factor(year):
    return exp(start(year)["wage"]) if wage_coef() is not None else 1.0


def settle(year, row, ledger, depreciation_rate):
    """Accepted year: split placed and delivered firm orders, roll the backlog and labour-saving stocks."""
    if not active():
        return
    if ledger is None or ledger["year"] != year:
        raise ValueError(("investment ledger row missing", year))
    st = start(year)
    price = float(ledger["investment_price"])
    placed = float(ledger["firm_real_financed"])
    delivered = float(ledger["firm_real_formation"])
    order_p = float(row.get("RISK_private_recon_order_nominal", 0.0) or 0.0)
    placed_rec = delivered_rec = 0.0
    if order_p:
        placed_rec = float(row["F_fin_repl"]) * order_p / float(row["F_repl_wanted"]) / price
        delivered_rec = placed_rec * (delivered / placed if placed > 0 else 0.0)
    expansion = float(row["F_fin_exp"]) / price
    wanted_exp = CTX.get("exp_ordinary", 0.0) + CTX.get("exp_ls", 0.0)
    placed_ls = expansion * CTX.get("exp_ls", 0.0) / wanted_exp if wanted_exp > 0 else 0.0
    delivered_ls = placed_ls * (delivered / placed if placed > 0 else 0.0)
    placed_ord = placed - placed_rec - placed_ls
    delivered_ord = delivered - delivered_rec - delivered_ls
    unfilled = max(0.0, placed_ord - delivered_ord)
    if __import__("M26E").attrib():
        fin_part = float(ledger["firm_fin_undelivered"]) / price * (placed_ord / placed if placed > 0 else 0.0)
        row["M26E_backlog_excluded_fin"] = min(unfilled, fin_part)
        unfilled -= row["M26E_backlog_excluded_fin"]
    keep = rho()
    nxt = start(year + 1)
    nxt["backlog"] = keep * unfilled if keep is not None else 0.0
    _, _, delta = params()
    nxt["s_eff"] = st["s_eff"] * (1.0 - delta) + delivered_ls
    nxt["s_acct"] = st["s_acct"] * (1.0 - depreciation_rate) + delivered_ls
    wanted = (float(row["F_repl_wanted"]) + float(row["F_exp_wanted"])) / price
    row.update(M26D_unmet_prior=CTX["unmet_prior"], M26D_shortage=CTX["u"],
               M26D_backlog_open=st["backlog"], M26D_wanted_real=wanted, M26D_placed_real=placed,
               M26D_unfunded_real=max(0.0, wanted - placed), M26D_delivered_real=delivered,
               M26D_unfilled_ordinary=unfilled, M26D_backlog_carried=nxt["backlog"],
               M26D_cancelled=unfilled - nxt["backlog"], M26D_reconstruction_placed=placed_rec,
               M26D_ls_order=CTX.get("s_order", 0.0), M26D_ls_placed=placed_ls, M26D_ls_delivered=delivered_ls,
               M26D_ls_target=CTX.get("s_target", 0.0), M26D_ls_stock=st["s_eff"], M26D_ls_book=st["s_acct"],
               M26D_augmentation=st.get("phi", 0.0), M26D_phi_target=CTX.get("phi_target", 0.0),
               M26D_phi_profitable=CTX.get("phi_profitable", 0.0), M26D_relative_wage=CTX.get("w_rel", 1.0),
               M26D_wage_premium=st["wage"], M26D_ability_to_pay=CTX.get("ability_to_pay", 1.0))
    if any(os.getenv(name) for name in ("SPE_M26F_LSBOOK", "SPE_M26F_LSBASE", "SPE_M26F_LSLAG")):
        row.update(M26F_held_stock=held_stock(st), M26F_output_base=CTX.get("output_base", 0.0))

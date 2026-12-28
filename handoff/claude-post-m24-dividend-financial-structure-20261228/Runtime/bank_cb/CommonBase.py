"""M24e: common separation of statutory-exempt purchases from the household standard/food VAT base, the SAME table for SQ, F and N3.
Default OFF (no SPE_COMMON_BASE_CSV -> nothing here is imported).

SPE_COMMON_BASE_CSV              table of statistical classes (one source, one period, one denominator)
SPE_COMMON_BASE_ALLOW_CANDIDATE  must be ON for status STAT_CLASS_CANDIDATE (no table row is an OBSERVED_BASE today)
SPE_COMMON_BASE_MODE             HOLD | TRUE (no default; must be stated)
    HOLD : SQ statutory tax formerly computed on the separated amount is re-labelled into the unidentified SQ remainder, which every policy keeps.
           SQ revenue is unchanged BY CONSTRUCTION (apparent revenue maintenance, not evidence that the base is right).
    TRUE : the tax formerly computed on the separated amount is removed and nothing replaces it (base correction shown at face value).
SPE_F_BROADEN_COMMON             "" | comma list of EDU,RENT (policy F only): F taxes the separated class at rate_f x broaden_share_f from 2033
SPE_F_BROADEN_CREDIT             "" (output tax before input credit) | ON (net of the credit on the table's taxable input share)

Exact arithmetic: adjust = (moved - removed) + new_net.  For SQ moved and removed are the same floating-point number, so adjust is exactly 0.0 in HOLD.
Food: the separated classes contain no food, so they leave the STANDARD part only (food part stays food_share x gross).
FIN stays exempt in every policy (F text 4.1 excludes financial transactions).
"""
import csv, math, os
import tax_policy as tp

# M24ao: CARE (social welfare, childcare, long-term care paid by households) follows the same broadening schedule and rate as the other sectors
CLASSES = {"EDU": tp.EDU, "RENT": tp.RENT, "FIN": None, "CARE": tp.EDU}
STATUS = ("OBSERVED_BASE", "STAT_CLASS_CANDIDATE")
COLS = ("class", "numerator_trn", "numerator_source", "denominator_trn", "denominator_source", "period", "unit", "status", "overlap_removed",
        "taxable_input_share", "input_share_source", "scope_note")


def _num(x, name, zero=False):
    v = float(x)
    if not math.isfinite(v) or v < 0 or (v == 0 and not zero):
        raise ValueError(name + " must be finite and positive")
    return v


def validate(rows, allow_candidate=False):
    if not rows: raise ValueError("empty common base table")
    out = {}
    for r in rows:
        for c in COLS:
            if str(r.get(c, "") or "").strip() == "": raise ValueError("missing field " + c)
        k = r["class"].strip()
        if k not in CLASSES: raise ValueError("unknown class " + k)
        if k in out: raise ValueError("duplicate class " + k)
        st, ov = r["status"].strip(), r["overlap_removed"].strip()
        if st not in STATUS: raise ValueError("status not allowed " + st)
        if st == "STAT_CLASS_CANDIDATE" and not allow_candidate: raise ValueError("STAT_CLASS_CANDIDATE needs SPE_COMMON_BASE_ALLOW_CANDIDATE=ON")
        if (st == "OBSERVED_BASE") != (ov == "YES") or (st != "OBSERVED_BASE" and ov != "BY_STATISTICAL_CLASS"):
            raise ValueError("overlap_removed must be YES (observed) or BY_STATISTICAL_CLASS (candidate)")
        if r["unit"].strip() != "trn_nominal": raise ValueError("unit must be trn_nominal")
        n, d = _num(r["numerator_trn"], "numerator"), _num(r["denominator_trn"], "denominator")
        th = _num(r["taxable_input_share"], "taxable_input_share", zero=True)
        if n >= d or th >= 1: raise ValueError("share out of range")
        out[k] = dict(share=n / d, theta=th, status=st, period=r["period"].strip(), den=d, den_source=r["denominator_source"].strip())
    if len({(v["period"], v["den"], v["den_source"]) for v in out.values()}) != 1:
        raise ValueError("all classes must share one period and one denominator")
    return out


class CommonBase:
    def __init__(self, table, mode, policy, food_share, broaden=(), credit=False):
        if mode not in ("HOLD", "TRUE"): raise ValueError("SPE_COMMON_BASE_MODE must be HOLD or TRUE")
        if policy not in ("SQ", "F", "N3"): raise ValueError("policy " + str(policy))
        for b in broaden:
            if policy != "F": raise ValueError("SPE_F_BROADEN_COMMON applies to F only")
            if b not in ("EDU", "RENT", "CARE") or b not in table: raise ValueError("cannot broaden " + b)
        if credit and not broaden: raise ValueError("SPE_F_BROADEN_CREDIT needs SPE_F_BROADEN_COMMON")
        self.t, self.mode, self.policy, self.fs = table, mode, policy, food_share
        self.broaden, self.credit = tuple(broaden), credit
        self.total = math.fsum(v["share"] for v in table.values())
        # M24f diagnostic controls (default ""): switch the tax side and the price side of this module separately. Not a policy.
        self.cf_tax, self.cf_price = os.environ.get("SPE_CF_COMMON_TAX", ""), os.environ.get("SPE_CF_COMMON_PRICE", "")
        for x in (self.cf_tax, self.cf_price):
            if x not in ("", "SEP", "OFF"): raise ValueError("SPE_CF_COMMON_TAX/PRICE must be empty, SEP or OFF")
        if self.total >= 1 - food_share: raise ValueError("separated classes exceed the standard part")

    def terms(self, year, gross, rate_std):
        """rate_std: the policy's executed standard rate.  All amounts in trillion yen, tax inside the delivered gross."""
        rows, S = [], tp.rate_sq(year, tp.STD)
        for k, v in self.t.items():
            e = v["share"] * gross
            removed = tp.vat_in_gross(e, rate_std)
            moved = tp.vat_in_gross(e, S) if self.mode == "HOLD" else 0.0
            out = cr = 0.0
            if k in self.broaden and self.cf_tax != "SEP":
                b = tp.broaden_share_f(year, CLASSES[k]); r = tp.rate_f(year, CLASSES[k])
                if r is not None and b > 0:
                    out = tp.vat_in_gross(e * b, r)
                    cr = tp.vat_in_gross(v["theta"] * e * b, r) if self.credit else 0.0
            if self.cf_tax == "OFF": removed = moved = out = cr = 0.0
            rows.append(dict(cls=k, base=e, removed=removed, moved=moved, output_tax=out, input_credit=cr, net=out - cr))
        s = lambda n: math.fsum(x[n] for x in rows)
        removed, moved, net = s("removed"), s("moved"), s("net")
        return dict(rows=rows, removed=removed, moved=moved, new_net=net, adjust=(moved - removed) + net)

    def add_copay(self, t, year, copay, copay_sq, rate_std, broaden_med, theta_med):
        """M24aq (default OFF, SPE_COPAY_EXEMPT=ON): insured medical co-payments are non-taxable in current law.
        copay: the policy's model patient charge (inside household consumption); copay_sq: the SQ-equivalent charge.
        Only the SQ-equivalent tax is re-labelled into the remainder under HOLD, so no policy taxes the extra co-payment.
        F taxes the class only when medicine is broadened (same schedule and rate as the insured medical purchases)."""
        S = tp.rate_sq(year, tp.STD)
        removed = tp.vat_in_gross(copay, rate_std)
        moved = tp.vat_in_gross(copay_sq, S) if self.mode == "HOLD" else 0.0
        out = cr = 0.0
        if self.policy == "F" and broaden_med and self.cf_tax != "SEP":
            b, r = tp.broaden_share_f(year, tp.MED), tp.rate_f(year, tp.MED)
            if r is not None and b > 0:
                out = tp.vat_in_gross(copay * b, r)
                cr = tp.vat_in_gross(theta_med * copay * b, r) if self.credit else 0.0
        row = dict(cls="MEDCOPAY", base=copay, removed=removed, moved=moved, output_tax=out, input_credit=cr, net=out - cr)
        t["rows"].append(row)
        for k, n in (("removed", "removed"), ("moved", "moved"), ("new_net", "net")):
            t[k] += row[n]
        delta = (moved - removed) + row["net"]
        t["adjust"] += delta
        return delta

    def price_factor(self, year, rates, base_value, copay_share=0.0, broaden_med=False, theta_med=0.0):
        """Tax-inclusive price of the household basket: only taxed parts move.  At SQ's non-LAW rates the engine's own value is returned unchanged."""
        S0 = (.1, .08)
        broaden = () if self.cf_price == "SEP" else self.broaden
        med = broaden_med and self.policy == "F" and self.cf_price != "SEP"
        if self.cf_price == "OFF" or (tuple(rates) == S0 and not broaden and not (med and copay_share and tp.broaden_share_f(year, tp.MED) > 0)): return base_value
        w = 1 - self.fs - self.total - copay_share
        num = 1 + w * rates[0] + self.fs * rates[1]
        if med and copay_share:
            r = tp.rate_f(year, tp.MED)
            if r is not None:
                num += copay_share * tp.broaden_share_f(year, tp.MED) * r * (1 - (theta_med if self.credit else 0.0))
        for k in broaden:
            r = tp.rate_f(year, CLASSES[k])
            if r is not None:
                v = self.t[k]
                num += v["share"] * tp.broaden_share_f(year, CLASSES[k]) * r * (1 - (v["theta"] if self.credit else 0.0))
        return num / (1 + w * S0[0] + self.fs * S0[1])


def load(policy, food_share):
    with open(os.environ["SPE_COMMON_BASE_CSV"], newline="", encoding="utf-8") as f: rows = list(csv.DictReader(f))
    b = tuple(x for x in os.environ.get("SPE_F_BROADEN_COMMON", "").split(",") if x)
    c = os.environ.get("SPE_F_BROADEN_CREDIT", "")
    if c not in ("", "ON"): raise ValueError("SPE_F_BROADEN_CREDIT")
    return CommonBase(validate(rows, os.environ.get("SPE_COMMON_BASE_ALLOW_CANDIDATE") == "ON"), os.environ.get("SPE_COMMON_BASE_MODE", ""), policy, food_share, b, c == "ON")

"""M24c: optional observed-share tax bases for F's broadening sectors (EDU, RENT, LAND).  Default OFF (no SPE_F_BASE_CSV).

What it does (only when SPE_F_BASE_CSV is set, policies SQ and F only):
  * a received observation is accepted as a SHARE of the household consumption base:  share = numerator / denominator, both observed, same period and scope;
  * the share is carved out of the engine's household consumption base (`gross`, the HH->NFC/ROW consumption_incl_vat ledger lines) into its own category, so the
    amount stays inside the existing ledger line and no sale is created;
  * the tax on the carved amount in SQ is moved, unchanged, into the held SQ remainder, so SQ's fixed total is invariant by construction (verified by a run);
  * F taxes the carved category at its own rate path x broaden_share_f (tax_policy), SQ leaves it exempt (rate_sq -> None).
Validation rejects anything that is not a labelled observation.  Status OBSERVED_BASE requires overlap_removed=YES (the numerator is already separated from
already-taxed and non-market parts).  Status UPPER_BOUND_DIAGNOSTIC (the numerator still contains parts already taxed or non-market) is refused unless
SPE_F_BASE_ALLOW_BOUND=ON, is labelled in every output, and is output tax BEFORE input credit (sellers' credit unknown) -> an upper bound, never a base.
Share held constant at the observed value for every year (WORK_ASSUMPTION, labelled).  No value is invented here.
"""
import csv, math, os
import tax_policy as tp

CATS = (tp.EDU, tp.RENT, tp.LAND)
STATUS = ("OBSERVED_BASE", "UPPER_BOUND_DIAGNOSTIC")
COLS = ("category", "numerator_trn", "numerator_source", "denominator_trn", "denominator_source", "period", "unit", "status",
        "overlap_removed", "scope_note")


def _num(x, name):
    v = float(x)
    if not math.isfinite(v) or v <= 0:
        raise ValueError("%s must be finite and positive" % name)
    return v


def validate(rows, allow_bound=False):
    if not rows:
        raise ValueError("empty base table")
    seen, out = set(), {}
    for r in rows:
        for c in COLS:
            if c not in r or str(r[c]).strip() == "":
                raise ValueError("missing field %s" % c)
        cat = r["category"].strip()
        if cat not in CATS:
            raise ValueError("category %s is not an F broadening sector outside MED" % cat)
        if cat in seen:
            raise ValueError("duplicate category %s" % cat)
        seen.add(cat)
        st = r["status"].strip()
        if st not in STATUS:
            raise ValueError("status %s not allowed" % st)
        if st == "UPPER_BOUND_DIAGNOSTIC" and not allow_bound:
            raise ValueError("UPPER_BOUND_DIAGNOSTIC needs SPE_F_BASE_ALLOW_BOUND=ON")
        ov = r["overlap_removed"].strip()
        if (st == "OBSERVED_BASE") != (ov == "YES") or (st != "OBSERVED_BASE" and ov != "NOT_SEPARATED"):
            raise ValueError("overlap_removed must be YES for OBSERVED_BASE and NOT_SEPARATED for UPPER_BOUND_DIAGNOSTIC")
        if r["unit"].strip() != "trn_nominal":
            raise ValueError("unit must be trn_nominal")
        n = _num(r["numerator_trn"], "numerator")
        d = _num(r["denominator_trn"], "denominator")
        if n > d:
            raise ValueError("numerator exceeds denominator")
        out[cat] = dict(share=n / d, status=st, num_source=r["numerator_source"].strip(), den_source=r["denominator_source"].strip(),
                        period=r["period"].strip(), scope=r["scope_note"].strip())
    if sum(v["share"] for v in out.values()) >= 1:
        raise ValueError("shares sum to 1 or more")
    return out


class BaseInput:
    def __init__(self, table, path):
        self.t = table
        self.path = path

    def amounts(self, gross):
        return {c: v["share"] * gross for c, v in self.t.items()}

    def bases(self, gross, food_share):
        ex = self.amounts(gross)
        rest = gross - math.fsum(ex.values())
        d = {tp.STD: rest * (1 - food_share), tp.FOOD: rest * food_share}
        for c in CATS:
            d[c] = ex.get(c)            # None = unidentified, as before
        return d

    def held_extra(self, year, gross, food_share):
        """SQ tax on the carved amount, kept in the held SQ remainder: SQ total unchanged."""
        e = math.fsum(self.amounts(gross).values())
        return tp.vat_year("SQ", year, {tp.STD: e * (1 - food_share), tp.FOOD: e * food_share})["total"]

    def terms(self, policy, year, gross, food_share, executed=None):
        """M24e fix of M24c FAIL Y2: same definition as bases()+held_extra(), written as one difference on the untouched base.
        SQ: moved and removed are the same floating-point number, new_net = 0 -> adjust is exactly 0.0 (M24c subtracted and re-added, 1e-16 noise)."""
        am = self.amounts(gross); e = math.fsum(am.values()); plain = {tp.STD: e * (1 - food_share), tp.FOOD: e * food_share}
        removed = tp.vat_year(policy, year, plain, executed)["total"]
        moved = tp.vat_year("SQ", year, plain)["total"]
        by = tp.vat_year(policy, year, am, executed)["by_cat"]
        net = math.fsum(by.values())
        rows = [dict(cls=c, base=am[c], output_tax=by[c]) for c in am]
        return dict(rows=rows, removed=removed, moved=moved, new_net=net, adjust=(moved - removed) + net)

    def status_label(self):
        return ",".join(sorted({v["status"] for v in self.t.values()}))


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return BaseInput(validate(rows, os.environ.get("SPE_F_BASE_ALLOW_BOUND") == "ON"), path)

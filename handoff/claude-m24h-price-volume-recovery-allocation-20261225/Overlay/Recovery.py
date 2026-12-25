"""M24h: allocation of one payer's recovery cash among old claims.  Default OFF (the fixed engine's name order is kept).

SPE_RECOVERY  ""              : existing order (origin year, payer, receiver, item)
              "PRO_RATA"      : candidate; inside the existing tier (same payer, same origin year) cash is split in proportion to the open balance,
                                and all payers act from the same opening balances in each round (no dependence on names or list order).
                                Older years still come first.  Existing separate routes (external claims, personal income tax) are untouched.
              "NAME_REVERSED" : diagnostic only; the existing order with names compared backwards (origin year order kept).
"""
import math
import os

EPS = 1e-12


def mode():
    v = os.getenv("SPE_RECOVERY", "")
    if v not in ("", "PRO_RATA", "NAME_REVERSED"): raise ValueError("SPE_RECOVERY must be PRO_RATA, NAME_REVERSED or unset")
    return v


def reversed_name(s):
    return tuple(-ord(c) for c in s) + (1,)


def pro_rata(engine, year, outgo, closure, personal):
    total = 0.0
    for _ in range(1000):
        groups = {}
        for line in engine.arrears:
            d = line["payer"]
            if not (line["out"] > EPS and line["year"] < year): continue
            if d == "ROW" or (d in closure and d != "UNID"): continue
            if personal and year > 2026 and (d, line["payee"], line["item"]) == ("HH", "GOV", "income_tax"): continue
            groups.setdefault(d, []).append(line)
        moves = []
        for d, lines in groups.items():
            cash = max(engine.dep[d] - engine.o.floor_frac * max(outgo.get(d, 0.0), 0.0), 0.0)
            for origin in sorted({x["year"] for x in lines}):
                if cash <= EPS: break
                tier = [x for x in lines if x["year"] == origin]
                owed = math.fsum(x["out"] for x in tier)
                share = min(1.0, cash / owed)
                moves += [(d, x, x["out"] * share) for x in tier]
                cash -= owed * share
        moves = [m for m in moves if m[2] > EPS]
        if not moves: return total
        for d, line, amount in sorted(moves, key=lambda m: (m[1]["year"], m[0], m[1]["payee"], m[1]["item"])):
            line["out"] -= amount; engine._dep_move(d, line["payee"], amount); total += amount
            engine.repay_lines.append((year, d, line["payee"], line["item"], line["year"], amount))
    raise RuntimeError("pro-rata recovery did not converge")

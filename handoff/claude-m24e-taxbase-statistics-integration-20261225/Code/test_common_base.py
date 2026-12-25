"""Unit tests (no engine run).  test_common_base.py STAGE_DIR COMMON_CSV M24C_EDU_CSV"""
import sys, csv, math, random
sys.path.insert(0, sys.argv[1])
import tax_policy as tp, CommonBase as C, FBaseInput as F
rows = list(csv.DictReader(open(sys.argv[2], encoding="utf-8"))); ok = []
def t(n, c): ok.append(bool(c)); print("PASS" if c else "FAIL", n)
def rej(f, *a, **k):
    try: f(*a, **k); return False
    except ValueError: return True
def mod(i=0, **kw): r = [dict(x) for x in rows]; r[i].update(kw); return r
T = C.validate(rows, True); fs = .25; mk = lambda p, m="HOLD", b=(), c=False: C.CommonBase(T, m, p, fs, b, c)
t("candidate refused without the flag", rej(C.validate, rows, False)); t("relabel to OBSERVED_BASE refused", rej(C.validate, mod(status="OBSERVED_BASE"), True))
t("unknown class refused", rej(C.validate, mod(**{"class": "LAND"}), True)); t("duplicate refused", rej(C.validate, rows + [rows[0]], True))
t("mixed period refused", rej(C.validate, mod(period="FY2024"), True)); t("mixed denominator refused", rej(C.validate, mod(denominator_trn="276.7896"), True))
t("mode must be stated", rej(mk, "SQ", "")); t("broadening refused for SQ", rej(mk, "SQ", "HOLD", ("EDU",))); t("broadening refused for N3", rej(mk, "N3", "HOLD", ("RENT",))); t("FIN cannot be broadened", rej(mk, "F", "HOLD", ("FIN",)))
random.seed(1); G = [random.uniform(150, 400) for _ in range(300)]
t("SQ HOLD adjust is exactly 0.0", all(mk("SQ").terms(y, g, .1)["adjust"] == 0.0 for g in G for y in (2027, 2033, 2055)))
t("legacy M24c route: SQ adjust exactly 0.0", all(F.BaseInput(F.validate(list(csv.DictReader(open(sys.argv[3], encoding="utf-8"))), True), "").terms("SQ", y, g, fs)["adjust"] == 0.0 for g in G for y in (2027, 2055)))
L = F.BaseInput(F.validate(list(csv.DictReader(open(sys.argv[3], encoding="utf-8"))), True), "")
def old(y, g): return tp.vat_year("F", y, L.bases(g, fs))["total"] + L.held_extra(y, g, fs)
def new(y, g): return tp.vat_year("F", y, {tp.STD: g * .75, tp.FOOD: g * .25})["total"] + L.terms("F", y, g, fs)["adjust"]
t("legacy route equals the M24c definition for F (1e-12)", all(abs(old(y, g) - new(y, g)) < 1e-12 for g in G[:50] for y in range(2027, 2056)))
def direct(p, y, g, r0, b, th):   # independent evaluation: tax each part directly
    s = {k: v["share"] * g for k, v in T.items()}; std = .75 * g - sum(s.values())
    x = std * r0 / (1 + r0)
    for k in b: q = s[k] * tp.broaden_share_f(y, C.CLASSES[k]); x += q * .05 / 1.05 * (1 - (T[k]["theta"] if th else 0))
    return x
for p, y, r0, b, th in (("SQ", 2030, .1, (), 0), ("F", 2030, .08, (), 0), ("F", 2034, .05, ("EDU", "RENT"), 0), ("F", 2040, .05, ("EDU", "RENT"), 1), ("N3", 2040, .2, (), 0)):
    g = 231.7; z = mk(p, "TRUE", b, bool(th)).terms(y, g, r0)
    t(f"TRUE mode equals direct part-by-part tax {p} {y} {b} credit={th}", abs(.75 * g * r0 / (1 + r0) + z["adjust"] - direct(p, y, g, r0, b, th)) < 1e-12)
a, b = mk("F").terms(2040, 230, .05), mk("F", "TRUE").terms(2040, 230, .05); q, u = mk("SQ").terms(2040, 230, .1), mk("SQ", "TRUE").terms(2040, 230, .1)
t("F minus SQ is the same in HOLD and TRUE (static)", abs((a["adjust"] - q["adjust"]) - (b["adjust"] - u["adjust"])) < 1e-12)
base = (1 + .75 * .1 + .25 * .08) / (1.1 - .02 * .25)
t("SQ price factor returned bit-identical", mk("SQ").price_factor(2040, [.1, .08], base) == base)
t("exempt parts do not move with N3's rate", mk("N3").price_factor(2040, [.2, .2], 0) < (1 + .2) / 1.095)
t("F broadening starts 2033 only", mk("F", "HOLD", ("EDU",)).terms(2032, 230, .08)["new_net"] == 0 and mk("F", "HOLD", ("EDU",)).terms(2033, 230, .05)["new_net"] > 0)
print(len(ok), "tests", "ALL PASS" if all(ok) else "FAILURES"); sys.exit(not all(ok))

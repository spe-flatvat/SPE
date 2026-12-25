"""Unit tests of the M24c input adapter (no engine run).  Run: python3 -I -B test_fbaseinput.py STAGE_DIR"""
import sys, math
sys.path.insert(0, sys.argv[1])
import tax_policy as tp, FBaseInput as F
ok=[]
def t(name, cond): ok.append((name, bool(cond))); print(("PASS " if cond else "FAIL ")+name)
base=dict(category="EDU",numerator_trn="7.0073",numerator_source="s",denominator_trn="276.7896",denominator_source="s",period="FY2024",
          unit="trn_nominal",status="UPPER_BOUND_DIAGNOSTIC",overlap_removed="NOT_SEPARATED",scope_note="n")
def rejects(**kw):
    r=dict(base); r.update(kw)
    try: F.validate([r], allow_bound=kw.pop("_b",True) if False else True); return False
    except ValueError: return True
t("accepts a labelled upper bound when allowed", F.validate([dict(base)],True)["EDU"]["share"]==7.0073/276.7896)
try: F.validate([dict(base)],False); t("bound refused without allow flag",False)
except ValueError: t("bound refused without allow flag",True)
t("unknown category refused", rejects(category="MED"))
t("negative numerator refused", rejects(numerator_trn="-1"))
t("numerator above denominator refused", rejects(numerator_trn="300"))
t("bad unit refused", rejects(unit="JPY_BILLION"))
t("bound with overlap_removed=YES refused", rejects(overlap_removed="YES"))
t("observed base with NOT_SEPARATED refused", rejects(status="OBSERVED_BASE"))
t("empty source refused", rejects(numerator_source=""))
try: F.validate([dict(base),dict(base)],True); t("duplicate category refused",False)
except ValueError: t("duplicate category refused",True)
bi=F.BaseInput(F.validate([dict(base)],True),"x")
g,fs=215.0,.25
b=bi.bases(g,fs)
t("carved + rest = gross", math.isclose(b[tp.STD]+b[tp.FOOD]+b[tp.EDU],g,rel_tol=1e-12))
t("RENT/LAND stay unidentified (None)", b[tp.RENT] is None and b[tp.LAND] is None)
plain={tp.STD:g*(1-fs),tp.FOOD:g*fs,tp.EDU:None,tp.LAND:None,tp.RENT:None}
for y in (2027,2033,2036,2055):
    sq_plain=tp.vat_year("SQ",y,plain)["total"]
    sq_carved=tp.vat_year("SQ",y,b)["total"]+bi.held_extra(y,g,fs)
    t("SQ total invariant %d"%y, math.isclose(sq_plain,sq_carved,rel_tol=1e-12,abs_tol=1e-12))
t("F 2032 carved category pays 0 (before broadening)", tp.vat_year("F",2032,b)["by_cat"][tp.EDU]==0.0)
t("F 2033 carved pays 1/3 of the 5% on the carved base", math.isclose(tp.vat_year("F",2033,b)["by_cat"][tp.EDU],tp.vat_in_gross(b[tp.EDU]/3,.05),rel_tol=1e-12))
t("F 2035 carved pays full 5%", math.isclose(tp.vat_year("F",2035,b)["by_cat"][tp.EDU],tp.vat_in_gross(b[tp.EDU],.05),rel_tol=1e-12))
print("ALL PASS" if all(x for _,x in ok) else "FAILURES"); sys.exit(0 if all(x for _,x in ok) else 1)

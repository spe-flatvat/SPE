"""B12-11 decision-only adjustment. Quantities are real annual order proxies."""
def marginal_authorized(cap, wanted, addition):
    return min(cap,wanted)-min(cap,max(0.,wanted-addition))


def adjusted_unmet(desired, output, capacity, excluded):
    eligible=desired-excluded
    return 1.-output/eligible if eligible>output and output>=capacity else 0.

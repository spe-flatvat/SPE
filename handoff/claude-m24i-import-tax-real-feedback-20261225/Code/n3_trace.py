"""Independent replay of the N3 pre-hike review from the run's own confirmed real income (HH_cash_resource / defl).
M24i: optional consumer-price income."""
import math, os
import pandas as pd

FLOOR, SEVERE, STEP = 0.005, -0.02, 0.01
PLANNED = {2030: .10, 2032: .12, 2034: .15, 2038: .18, 2040: .20}


def replay(run_dir, case, price_income=False):
    """price_income: the review deflates by the consumer price (deflator x basket factor), M24i N3_INCOME."""
    k = pd.read_csv(os.path.join(run_dir, "Kernel_ON_Annual.csv")).set_index("year")
    p = pd.read_csv(os.path.join(run_dir, "Policy_Tax.csv")).set_index("year")
    pf = pd.read_csv(os.path.join(run_dir, "Tax_Audit_Annual.csv")).set_index("year").price_factor if price_income else None
    income = {y: k.HH_cash_resource[y] / (k.defl[y] * (pf[y] if price_income else 1.0)) for y in k.index if y >= 2027}
    rate, queue, out = 0.10, [], []
    for y in range(2027, 2056):
        before, qb = rate, list(queue)
        a, b = income.get(y - 3), income.get(y - 1)
        g = (b / a) ** 0.5 - 1 if a and b else None
        if y in PLANNED: queue.append((y, PLANNED[y]))
        if y == 2035: why = "MIDTERM_FLAG_NO_STEP"
        elif not queue: why = "NO_PENDING_STEP"
        elif g is None or g < SEVERE: why = "DEFER_CRISIS_OR_SEVERE_OR_NO_HISTORY"
        elif g < FLOOR:
            target = queue[0][1]; rate = min(target, rate + STEP); why = "SLOW_ONE_PP"
            if rate >= target - 1e-12: queue.pop(0)
        else:
            rate = queue.pop(0)[1]; why = "ONE_STEP_EXECUTED"
        # 2029's window needs 2026 income, which is not a column of the run output; no step is pending before 2030
        match = why == p.n3_reason[y] and abs(rate - p.rate_standard[y]) < 1e-12
        out.append(dict(case=case, year=y, real_income_y3=a, real_income_y1=b, growth=g, engine_growth=p.n3_prior_growth[y],
                        margin_to_floor=None if g is None else g - FLOOR, margin_to_severe=None if g is None else g - SEVERE,
                        queue_before=" ".join(f"{q[0]}:{q[1]:.2f}" for q in qb), rate_before=before, decision=why,
                        engine_decision=p.n3_reason[y], executed_rate=rate, engine_rate=p.rate_standard[y],
                        planned_rate=p.n3_planned[y], replay_matches=match))
    return out

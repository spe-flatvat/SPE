"""Read-only diagnostics and a same-map numerical zero-wedge face solver."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from convdiag import classify_history, split_solutions

BASE = ["gdp_real", "household_consumption", "household_disposable",
        "household_cash_gap", "nfc_cash_gap", "household_old_cash"]
TAX = ["corporate_nfc_central", "corporate_nfc_local",
       "corporate_fin_central", "corporate_fin_local"]
CREDIT = ["credit_approve_hh", "credit_approve_nfc", "credit_repay_hh",
          "credit_repay_nfc", "credit_inc_hh", "credit_inc_nfc", "credit_dividend_limit"]
EXTERNAL = ["hh_external_spend", "nfc_external_receipt", "external_bank_room", "asset_sale_room"]
MARKET = ["government_fin_underwriting", "government_hh_underwriting",
          "government_nfc_underwriting", "government_insurer_underwriting",
          "central_bank_treasury_receipt"]


def names(medical):
    return BASE + TAX + CREDIT + EXTERNAL + MARKET + (["medical_vat"] if medical else []) + [
        "personal_income_tax", "domestic_delivery_wedge"]


class Trace:
    def __init__(self, folder, year, labels, opening, tol):
        assert len(labels) in (28, 29)
        self.year, self.labels, self.tol = year, labels, tol
        self.file = Path(folder) / f"Convergence_{year}.jsonl"
        self.rows = []
        self.write(kind="opening", labels=labels, **opening)

    def write(self, **record):
        with self.file.open("a") as stream:
            stream.write(json.dumps(record, default=float, allow_nan=False) + "\n")

    def iteration(self, i, point, error, finance, previous, step, active, fiscal):
        self.rows.append(list(map(float, error)))
        self.write(kind="iteration", iteration=i, point=list(map(float, point)),
                   residual=self.rows[-1], finance=list(map(float, finance)),
                   previous_finance=None if previous is None else list(map(float, previous)),
                   step=step, active=active, fiscal=fiscal)

    def finish(self, accepted):
        self.write(kind="classification", accepted=accepted,
                   **classify_history(self.rows[-40:], self.tol))


def evaluate_same(evaluate, point, session):
    saved = session._t
    try:
        trial = evaluate(list(point[:-1]), float(point[-1]))
        error = np.asarray([*trial["errors"], trial["losses"]["domestic_orders"]-point[-1]], dtype=float)
    finally:
        session._t = saved
    credit = trial["credit_result"]
    branch = "CAPACITY" if trial["latent"]/trial["d"] >= trial["capacity"] else "DEMAND"
    due = credit["scheduled_nfc"] + credit["opening_due_nfc"]
    active = dict(gdp_branch=branch, bank_binding=credit["binding"],
                  due=due, repayment_funds=credit["repayment_funds_nfc"],
                  principal=credit["principal_nfc"], approved=credit["approved_nfc"],
                  demand=credit["demand_nfc"], liquidity=credit["cap_liquidity"],
                  borrower=credit["cap_borrower_nfc"], investment=trial["row"]["I_firm"],
                  target_wedge=trial["losses"]["domestic_orders"],
                  nfc_investment_proxy=trial["row"]["I_firm"]*trial["trial"].sh_bus,
                  nfc_order_ceiling=trial["row"]["F_repl_wanted"]*trial["trial"].sh_bus
                  + trial["row"]["F_exp_wanted"]*trial["trial"].sh_bus)
    return error, active


def probe(trace, evaluate, point, session, phase):
    center, active = evaluate_same(evaluate, point, session)
    for h in (1e-3, 1e-5):
        left, right = [], []
        sides = []
        for j in range(len(point)):
            a,b = list(point),list(point)
            a[j] -= h
            b[j] += h
            try:
                minus, m = evaluate_same(evaluate,a,session)
                plus, p = evaluate_same(evaluate,b,session)
            except (ValueError,AssertionError,ArithmeticError,RuntimeError) as exc:
                trace.write(kind="jacobian_unavailable",phase=phase,h=h,column=j,error=str(exc))
                break
            left.append((center-minus)/h)
            right.append((plus-center)/h)
            sides.append(dict(column=j,left=m,right=p))
        if len(left)!=len(point):
            continue
        left,right = np.asarray(left).T,np.asarray(right).T
        _,s,vt = np.linalg.svd((left+right)/2)
        limits = {}
        for label,matrix in (("left",left),("right",right)):
            _,values,vectors=np.linalg.svd(matrix)
            limits[label]=dict(singular=values.tolist(),null=vectors[-1].tolist(),
                               rank=int(np.count_nonzero(values>1e-8*values[0])))
        trace.write(kind="jacobian",phase=phase,h=h,center=center.tolist(),active=active,
                    singular=s.tolist(),rank=int(np.count_nonzero(s>1e-8*s[0])),
                    null=vt[-1].tolist(),kink=float(np.max(np.abs(left-right))),
                    left=left.tolist(),right=right.tolist(),sides=sides,**{"one_sided":limits})
    # This is a frozen two-use counterfactual, with an envelope inferred
    # from the accepted pair. It is not the solution set of the native map.
    funds=max(0.,active["principal"]+active["nfc_investment_proxy"])
    planned=max(0.,active["nfc_order_ceiling"])
    low,high,unique=split_solutions(funds,active["due"],planned)
    trace.write(kind="pair_shadow",phase=phase,funds=funds,due=active["due"],
                investment_ceiling=planned,principal_low=low,principal_high=high,
                unique=unique,classification="ALGEBRAIC_SHADOW_NOT_NATIVE_SOLUTION_SET")


def zero_face(evaluate, guess, session, tolerance, trace):
    """Eliminate the existing delivery wedge only on its zero-target face."""
    x=np.asarray(guess,dtype=float)
    original, start=evaluate_same(evaluate,x,session)
    if abs(start["target_wedge"]) > tolerance:
        trace.write(kind="candidate",status="OFF_ZERO_FACE",residual=float(np.max(abs(original))))
        return guess

    def residual(y):
        vector=np.r_[y,0.]
        return evaluate_same(evaluate,vector,session)[0][:-1]

    try:
        fit=least_squares(residual,x[:-1],jac="3-point",diff_step=1e-5,
                          max_nfev=18,x_scale="jac",ftol=None,xtol=1e-13,gtol=1e-13)
        candidate=np.r_[fit.x,0.]
        error,active=evaluate_same(evaluate,candidate,session)
    except (ValueError,AssertionError,ArithmeticError,RuntimeError) as exc:
        trace.write(kind="candidate",status="FAILED_EVALUATION",error=str(exc))
        return guess
    singular=np.linalg.svd(fit.jac,compute_uv=False)
    rank=int(np.count_nonzero(singular>1e-8*singular[0]))
    accepted=(max(abs(error))<=tolerance and active["gdp_branch"]==start["gdp_branch"]
              and rank==len(fit.x))
    trace.write(kind="candidate",status="RECHECK_IN_NATIVE" if accepted else "REJECTED",
                initial_residual=float(max(abs(original))),candidate_residual=float(max(abs(error))),
                rank=rank,dimension=len(fit.x),singular=singular.tolist(),initial=start,
                candidate=active)
    return candidate.tolist() if accepted else guess

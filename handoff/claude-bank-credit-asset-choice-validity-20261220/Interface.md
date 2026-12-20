# Interface.md - Work connection specification (bank credit supply / asset choice / firm funding)
Units: trillion JPY; annual; pure functions in `Code/bank_credit.py`; nothing here is adopted.

## 1. State (per year, from the Work's native state)
Bank (FIN): liquidity pool `liquidity_before` (common finite budget), capital `capital_before`, loans (NFC/HH), government bonds, external claims `bank_close`, deposit liability. Firms (NFC): deposits `D_nfc_deposit_open`, loans `D_nfc_loan_open`, debt limit, operating cash raw, replacement/expansion wish.
Coefficients read from the fixed data (not regulatory ratios; unidentified): liquidity use 0.1816 per unit approved, capital use 0.0371.

## 2. Inputs per candidate
`id, kind (DOMESTIC_LOAN_NFC | DOMESTIC_LOAN_HH | GOV_BOND_BUY | EXTERNAL_CLAIM), requested, score (net expected return), profit_annual, exp_loss, recovery_status`.

## 3. Annual order (to be implemented in the native year loop)
1) firms register wish -> application -> approval -> execution (`Pipeline`; each stage once, never above the previous stage)
2) `credit_screen(request, repay_capacity, payback_years, existing_debt, debt_limit, collateral_ok)` -> cap and reason (an over-limit existing debt is a REJECT_OVER_LIMIT reason, not a zero room)
3) `order_by_score(scores, hurdle)` (C2 / net-return choice) or the fixed rank order (C1) -> `allocate(requests, order, liquidity, liq_coef, cap_vol)`
4) accounting entries for what was approved: `loan_entries` (loan + deposit creation), `claim_purchase_entries`, `repay_entries`, `recovery_entries` (to the CURRENT holder; only confirmed recovery), `loss_entries`
5) Session trial -> commit / discard (duplicate commit rejected; OFF preserves the state)

## 4. Replacement points (existing Work code)
a) the portfolio approval loop (replace the fixed-rank loop by order_by_score + allocate; C1 can still be run by passing the fixed order)
b) `max(0, limit - loan)` legacy credit room -> keep the signed value and a reason code
c) operating-cash zero floor -> keep the raw value and pass it to credit_screen as repayment capacity
d) external-claim purchase only if net score > hurdle or by an explicit, separately approved rule
Unmet requests stay as unapproved/unpaid (`unmet` output); no funding is created.

## 5. Accounting entries (see bank_credit.py): loan = LOAN(A) bank / LOAN(L) firm / DEP(A) firm / DEP(L) bank; settlement liquidity is a separate use of the pool (liq_coef x approved). Deposits are bank liabilities, not free funds.

## 6. Comparison cases for the native run
C1 / C2 x E1 (E0 2049 as control) x L0 (current) / L1 (credit screen) / L2 (net-return asset choice) / L3 (both).

## 7. Rejection conditions (stop and report; do not repair by assumption)
liquidity exceeded; approved above request; duplicate stage or duplicate claim holder; stage above previous stage; repayment above the borrower's deposit; unconfirmed recovery monetised; deposit-free-fund use; any automatic BOJ underwriting/reserve top-up/BOP funding.

## 8. Unidentified (not constructed)
regulatory capital / liquidity ratios; the pool's yearly refill rule; the recovery rate of foreign claims; PD by borrower; collateral values; the "other term" in the Work's cash-before-credit identity.

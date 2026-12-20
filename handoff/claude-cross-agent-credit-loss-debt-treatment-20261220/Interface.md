# Interface.md - Work connection specification (cross-agent claims / credit loss / valuation / unpaid treatment)
Units: trillion JPY, annual. Pure functions: `Code/credit_loss.py` (+ `bank_credit.py` HolderRegister/Pipeline/allocate, `fin_sector.py` ledger). Nothing is adopted.

## 1. State (per claim class and per year)
For each (holder, payer, class, origin year or UNKNOWN, maturity or UNKNOWN): open, accrued, acquired, transferred, repaid, extinguished, close; face, overdue, recoverable (diagnostic), provision, book net, realised loss. Classes kept apart: GOV_PAYABLE (government unpaid), SS_PAYABLE (social-security benefits), PRIVATE_LOAN (bank loans), TRADE_PROPERTY (trade and property-income claims; today mostly foreign payer), BOJ_PAYABLE, EXTERNAL_CLAIM. Bank: equity, capital (model coefficient 0.0371 per unit of approved volume), settlement liquidity (0.1816 per unit), reserves. A current holder per claim (HolderRegister).

## 2. Inputs per year
accruals, payments actually settled this year (current year and old arrears separated; no repayment counted twice), transfers (holder change), diagnostic recovery rate / horizon / discount per class (None = UNIDENTIFIED), legal basis and counterpart when an extinction is proposed.

## 3. Annual order
1) `roll(open, accrued, acquired, transferred, repaid, extinguished)` per class and pair (refuses a negative closing balance)
2) payments through `pay_entries` (only from the debtor's existing deposit; a payment above it is refused)
3) `valuation(face, overdue, recovery_rate)` per class -> recoverable, provision, book net (UNIDENTIFIED stays flagged and is not zero risk)
4) `provision_effect(equity, prov_before, prov_after)` -> equity (non-cash; cash and reserves do not move; a reversal creates no cash)
5) `credit_capacity(capital, liquidity, cap_coef, liq_coef, provision)` -> capacity by capital and by liquidity; the smaller binds; feed the result to the existing allocation (bank_credit.allocate) as `cap_vol` / liquidity
6) `writeoff(face, provision, amount, basis, counterpart)` only as a separate conditional path: needs a stated basis and counter-entries; the provision is used first (no double loss); the debtor's liability falls by the same amount and the creditor's claim likewise
7) Session trial -> commit / discard (duplicate commit rejected; OFF preserves the state)

## 4. Replacement points in the existing Work
a) arrears columns AR_x / AP_y: keep their closure (sum AR = sum AP) and add the class, holder-payer pair and origin year (today only the government items 2050-55 are itemised)
b) `legacy credit room = max(0, limit - loan)` -> keep the signed value and a reason code (the floor hides an over-limit position)
c) operating cash floor `max(0, raw)` -> pass the raw value to credit screening and to the unpaid logic
d) bank provision / equity / capital: connect `provision_effect` and `credit_capacity` to the existing capital and liquidity pool; reserves are not a loss-absorbing cash source
e) bond holder ledger: add redemption and valuation columns so that open + flow + valuation = close holds for every holder (FIN does not close today)

## 5. Comparison cases for the native run
H0 / HBOOK (book control) / H2 / H3 on C1 and C2; class-wise recovery-rate grids; write-off paths only as labelled conditional runs.

## 6. Convergence diagnostics to add (no solver rewrite)
- threshold jump report (`threshold_jump`) at every floor/limit in the year loop;
- multi-start (`multi_start`): restart each accepted year from several initial household/firm cash and credit guesses and compare the accepted residual vector; two distinct limits = multiple solutions; any 2-cycle is reported non-convergent;
- log iterations per year (this Work: C2 H1 2042 reached 1,358; C1 H3 2041 962) with the binding thresholds of those years.

## 7. Rejection conditions
negative closing balance; payment above the debtor's deposit; write-off without basis or counterpart or above face; loss counted twice; recovery credited to an old seller; provision treated as cash or as debtor relief; unidentified class treated as zero risk; transfer of funds between schemes; unconfirmed set-off; asset sale; foreign-currency exchange; any BOJ automatic underwriting / new reserve supply / BOP auto-funding.

## 8. Unidentified (not constructed)
observed credit losses, provisions, non-performing loans, recovery rates, legal restructuring amounts; regulatory capital and liquidity ratios; vintages of unpaid items other than the government items 2050-55; holder-payer pair detail for basis B; the pool's yearly refill rule.

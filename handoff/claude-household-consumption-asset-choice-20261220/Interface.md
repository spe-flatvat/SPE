# Interface.md - Work connection specification (household consumption / saving / asset choice / withdrawal)
Units: trillion JPY, annual. Pure functions: `Code/household.py` (+ `bank_credit.py` Pipeline/allocate reused). Nothing is adopted.

## 1. State (opening, per year)
Household: deposits `DEP_HH`, government-bond holdings (not in the fixed Annual.csv; must be added by the Work as a stock), loans, unpaid receivable `AR_HH`, the existing funding floor `HH_floor`. Bank: finite capital / liquidity (not bypassed). Government: issuance room (existing frame) and `unraised`.

## 2. Inputs per year
Cash income items by kind (`wage, property_cash, transfer_cash, pension_cash, business_cash` are cash; `in_kind, imputed_rent, accrued_unpaid, valuation_gain` are NOT cash; unknown kind is an error), history of cash income, desired consumption, rates / tax / expected loss / liquidity / maturity cost, confirmed buyer cash, issuance room.

## 3. Annual order (to implement in the native loop)
1) `cash_income(items)` -> `permanent_income(history, weights)` (weights are diagnostic)
2) `funds_split(deposits_open, desired_C, living_months, precaution_factor)` -> living / precaution / investable (a floor target; neither creates funds nor forces consumption)
3) `consume_with_withdrawal(target, cash, pools, debt_service)`: contractual debt service first, then consumption from cash, then finite withdrawals in the order investable deposits -> bond sale -> precaution -> living; unmet is a forced cut (never funded)
4) bond sale: `bond_sale(wanted, holdings, buyer_cash, price)`: bounded by holdings and a confirmed buyer's settlement cash
5) asset choice: `asset_score` for deposits and bonds; `prefer_bond(dep_net, bond_net, hurdle)`
6) purchase: `bond_purchase(wish, issuance_room, deposits, investable)`: wish -> approved (<= existing issuance room) -> executed (<= deposits and investable surplus)
7) entries `consume_entries`, `buy_entries`, `sell_entries` (paired; spending above the held deposit refused by the ledger)
8) `Session` trial -> commit / discard; duplicate commit rejected; OFF preserves the state; `assert_unique` rejects duplicate consumption lines (no double count with existing consumption/investment allocation)

## 4. Replacement points in the existing Work
a) `HH_C_desired = ratio x current HH_Yd` -> ratio x permanent cash income (unpaid accrual excluded)
b) `HH_floor` (about 1.4 years of consumption) -> separate living fund / precaution / investable split; the floor must not be the funding constraint of bond purchases
c) the household bond purchase column `hh_actual` -> `bond_purchase` with explicit wish/approval/execution; `hh_secondary` (always 0 today) -> `bond_sale`
d) saving: report cash saving and accrual saving separately (disposable includes unpaid accrual)
e) household bond holdings as a stock with maturity / redemption (not in the fixed Annual.csv)

## 5. Comparison cases for the native run
H0 current / H1 consumption-reserve-withdrawal only / H2 asset choice only / H3 combined, on C1/C2 E1 L3 (E0 and L1-L2 as controls).

## 6. Rejection conditions
outflow above cash + pools; consumption financed above target; sale above holdings or without confirmed buyer cash; purchase above issuance room or deposits; non-cash item counted as cash; duplicate consumption line; duplicate commit; any BOJ automatic underwriting / new reserve supply / BOP auto-funding / bank limits bypassed.

## 7. Unidentified (not constructed)
household bond holdings path and redemptions; deposit and bond rates; household-specific tax on interest; permanent-income weights, living-fund months, precaution factor; income distribution by household type; equities / insurance claims (observed 554.9 / 581.6 trn, no model counterpart).

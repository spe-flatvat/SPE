# Interface.md - Work connection specification (bank / central-bank liquidity, reserve formation, policy transmission)
Units: trillion JPY, annual. Pure functions: `Code/cb_liquidity.py` (+ `fin_sector.py` ledger, `bank_credit.py` Pipeline/Session). Nothing is adopted.

## 1. State (separate fields; none is derived from another by plug)
Per bank (and consolidated FIN): reserves (settlement balance proxy, NOT an observed reserve deposit), customer deposits, equity (capital), loans, bonds, BOJ borrowing, other liabilities (today an unexplained block), dividends payable; collateral: eligible holdings, pledged, haircut; funding rates. BOJ: loan assets, reserve liabilities. Inter-bank items are eliminated in the consolidated FIN (`consolidate`); an individual bank's shortfall is never invented from the aggregate.

## 2. Inputs per year
credit requests; settlement route of each payment (same bank / other bank / non-FIN payee); policy rate, reserve remuneration, BOJ lending rate, deposit pass-through (diagnostic); eligibility, haircut, term and pledge rule of a central-bank facility (UNIDENTIFIED today: lending executed = 0); buyer cash for any bond sale.

## 3. Annual order
1) liquidity: `liquidity(R, encumbered, liq_min, D, leak)` -> signed raw, free, credit capacity = free/(leak+liq_min); capital capacity is a separate number (never netted against liquidity)
2) credit: `loan_entries` creates loan and deposit one-for-one; the reserve effect appears only through `payment_entries` to a non-FIN payee (the Work's read leak: exactly 5% of deposits created)
3) legacy flows: reserves move by the settlement route of legacy payments; deposits move by customer deposit changes (both itemised, today only totals)
4) central-bank facility (only if confirmed): `boj_lend(request, face, eligible_share, haircut, pledged)` with `CollateralRegister` (no double pledge); `boj_loan_entries` books bank reserve asset + borrowing liability + BOJ loan asset + BOJ reserve liability together; `boj_repay_entries`; `interest` / `interest_entries` paid in reserves (refused above held reserves)
5) market liquefaction: `market_sale_entries`: customer buyer -> deposits and bonds fall, reserves unchanged (pool gain = liq_min per unit); bank buyer -> reserves move, cancels in FIN
6) rates: `policy_income_change(delta, beta, D, R, boj_borrow)` components counted once (`assert_unique_components`); loan/bond expected net return = yield - funding cost - expected loss, never re-adding a component already in the yield
7) Session trial -> commit / discard (duplicate commit rejected; OFF preserves state)

## 4. Replacement points in the existing Work
a) pool definition `R - encumbered - liq_min D`: keep, but carry R, D, encumbrance, liq_min as explicit state and report the signed raw value (the floor hides how far below zero it is: C1D2 2055 about -109)
b) bank_cash_flow: itemise (bond purchases, legacy loan flows, dividends, interest, settlement leak) so the reserve path is not a single drifting number; `cash_net_before_reserve_memo` vs `bank_cash_flow` (max difference 4.4) needs an itemised bridge
c) other liabilities (assets - D - E - payable: 987 in 2027, 4.8 in 2055): name and model them (BOJ borrowing, interbank, bonds issued) or fix them; today they run off with no counter-entry in reserves
d) dividends: declared 15-16 per year but unpaid after 2048 (payable 126.8 by 2055): decide how a payable interacts with reserves; do not let equity grow as a non-cash block that never meets the pool
e) add a central-bank facility module only after Owner confirms eligibility, haircut, term, pledge and rate; until then executed lending stays 0 and capacity is reported as conditional
f) bank file `bonds_close` vs Annual `bond_fin_close` (35.9 gap): single scope

## 5. Comparison cases for the native run
M0 current / M1 itemised settlement and reserve roll / M2 secured facility with confirmed rules (or zero) and customer-sale liquefaction / M3 liq_min, haircut, rate, pass-through grids; C1 and C2 on E1 L3 H3 D2.

## 6. Rejection conditions
double pledge or collateral above headroom; lending without eligible collateral (no unsecured replenishment); payment or interest above held reserves/deposits; BOJ automatic underwriting of government debt; new reserve supply; residual plug into reserves, capital or deposits; the same rate component counted twice; individual-bank shortfall inferred from the aggregate; credit amount equated mechanically to reserve use; duplicate commit.

## 7. Unidentified (not constructed)
observed reserve deposits of the model's FIN, reserve requirement or liquidity minimum, policy rate and reserve remuneration paths, central-bank facility eligibility / haircut / term / usage, pledged amounts, bank-by-bank balance sheets, composition of `other liabilities`, composition of reserve drift, deposit pass-through.

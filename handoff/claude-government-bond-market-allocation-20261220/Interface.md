# Interface（Work接続の最小仕様）— Code/gov_bond_market.py（純関数）
## 入力と出力
- `funding_need(deficit, net_redemption, asset_drawdown, refinancing=None)` → 純必要額。借換は別項目（不明はNone、純必要額に混ぜない）。
- `issue_plan(net_need, frame_cap)` → 提示額（既存発行枠は入力、変更しない）と枠超過。
- `order(buyer, funds, willing, authority, kind, capacity_limit)` → 購入注文（確認済み資金・希望・権限）。
- `settle_primary(offered, orders, rule, priority)` → 決済額、拒否理由、未消化、複式記帳行。`rule=FORCED_RESIDUAL` は現行規則の対照、`VOLUNTARY` は任意購入。日銀は権限なしで拒否。
- `fin_voluntary(offer, other_cands, other_evals, gov_cases, cap_liq, cap_capital)` → FIN任意購入額。国内貸出・対外債権と `credit_choice.allocate` の同一枠で判断（二重使用なし）。
- `secondary_sale`（既存債売買）、`coupon_flows`（既存クーポン帰属）、`redeem`（確認済み政府資金内で按分償還）、`shortfall`（未調達の保持と接続候補）、`Session`（trial/commit/discard、重複確定拒否、OFF保持）。
## Workの最小接続点（未改変）
1. 現行 `government_purchase = net_issuance` の強制残余購入を `settle_primary(rule=VOLUNTARY)` に切替可能なフラグ（OFFで現行）。
2. FIN購入額は共有容量（流動性0.20/単位、資本k_min）の同一プールで国内貸出・対外取得と順位判断。
3. 家計・その他主体の購入は確認済み預金余力から（既存債売却の購入枠と二重使用しない）。
4. 未消化＋枠超過は未調達として保持し、次の接続候補から政策判断で選ぶ：(a) 既存の政府未払計上経路へ接続、(b) 支出繰延（政策判断）、(c) 翌年必要額へ繰越。日銀自動引受け・架空資金・BOP自動補完は使わない。
## 内生比較ケース（次回Work用の提案、本納品では未実行）
G0 現行強制残余／G1 FIN任意のみ／G2 家計有限購入（5%診断）追加／G3 利回り・購入余力の有限感度。いずれもC1・C2基準で、民間貸出・対外取得・未払・企業資金への内生効果を同一実行で比較する。

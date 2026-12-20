# Interface（Work接続の最小仕様）— Code/credit_choice.py（純関数、I/Oなし）
## 入力（候補）
`candidate(id, kind, amount, price_ratio, coupon_rate, coupon_basis, maturity_years, scenarios, funding_rate, liquidity_use, capital_use, borrower_limit)`
- kind：DOMESTIC_LOAN_NFC / DOMESTIC_LOAN_HH / EXTERNAL_CLAIM / GOV_BOND_BUY。
- 利息は coupon_basis=True（契約根拠あり）のときのみ。配当未収・貿易信用に自動利回りなし。
- scenarios=None は「回収見通し未同定」：保有費用（資金調達費）のみ。ゼロリスクでも確定損失でもない。
- scenarios=[{p, recovered, written_off, within_horizon}]：確率は評価期間合計。元本回収は利益ではなく現金（cash_annual）に入る。割引購入の回収益と償却損のみ損益。
## 評価・判断・配分
- `evaluate(c, horizon)` → 年次期待利益、期待現金、流動性1単位あたり利益(per_liq)、最悪損失。
- `decide(c, {lo,mid,hi}, hurdle, mode)`：CENTRAL=mid、ROBUST=lo。期待利益≦ハードル→見送り（NEGATIVE_EXPECTED_RETURN / BELOW_HURDLE）。
- `allocate(cands, evals, cap_liq, cap_capital, order, fixed_order)`：流動性（0.20/単位＝預金0.15＋漏出0.05）、資本（k_min 0.0371/単位）、借手上限を全候補で共有し二重使用なし。order=RETURN（per_liq降順）または FIXED（現行順位対照）。同点規則：①最悪損失が小さい ②既知満期が短い（未知は最後）③id辞書順。入力順に依存しない。
- `sale_value(q, 家計余力, 売却上限, クーポン率, 容量影の価格)`：有限売却 min(要求, 家計余力, 上限)。解放容量=0.75q、逸失利息は家計へ帰属、容量価値>逸失利息のとき承認。
- `hh_securities_purchase(余力, 診断購入率, 証券期待収益, 預金収益)`：証券収益が預金収益未満なら0。行動係数は追加しない（5%は診断対照）。資産移転は所得・GDPに加算しない。
- `Session(on)`：trial / commit / discard、同年重複commit拒否、OFFは状態不変。
## Workの最小接続点（未改変）
1. 年次の共有容量配分（現行：対外買取→国内審査の固定順）を `allocate` に差し替え（フラグOFFで現行）。cap_liq は遊休流動性×(1/0.20)に換算して渡す。
2. 国債売却判断（現行：容量不足分を2%上限内で要求）を `sale_value` の容量影価格に結び付ける。
3. 家計購入は `hh_securities_purchase` のゲートを通し、既存5%を診断対照として維持。
4. 状態：保有簿（由来・保有者・期日）、前年までの延滞実績（事後実績の先読み禁止）。入出力は上記辞書のみ。
## 内生比較ケース（Workネイティブ再実行用の提案、本納品では未実行）
C0 現行順位／C1 国内優先（順位のみ）／C2 リスク収益（CENTRAL）／C3 ROBUST／C4 売却上限を家計意欲まで緩和（診断のみ。家計預金・消費への内生反応を要確認）。

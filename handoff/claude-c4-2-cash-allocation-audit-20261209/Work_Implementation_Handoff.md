# ChatGPT Work向け 実装引継ぎ（C4.3仮称）：未配分現金の源泉別報告と最小補完

本書は提案であり、採用・Freeze・Acceptanceを意味しない。固定C4.2（`cd7590c2c0de40004ffb61b87a5cb225a7f29020`）・M20・C4.1・C6/C7は変更しない。新機能は新モード名で追加し、既存モードのバイト再現を保つ。追加調査や全面再実装は不要。実装・検証済みの参照コードが`Code/Household_audit.py`（固定`Household.py`との差分は`Code/Household_audit.diff`、89行）。

## 1. 変更箇所（すべて`Household.py`、他ファイルは不変）

| # | 変更 | 場所 | 既定 | 区分 |
|---|---|---|---|---|
| W1 | 源泉別分解の報告列と閉じ検査（計算は変えない） | `n3_instrument`のhook、`Report.py`出力列 | オン | 報告のみ |
| W2 | VAT置換分の除外（AC07、`vatnet`） | `replaced_vat(w)`、N3のincidence呼出し | オフ（新モードで使用） | 二重計上防止 |
| W3 | 現物給付の費用回避を配分（AC01、`alloc=["inkind"]`） | `n3_extras` | オフ（新モードで使用） | ① |
| W4 | 年金・配当・基金振替の実験配分（AC02/04/03） | `n3_extras`、`pens_key` | オフ | ③ |
| W5 | 残差MPCオプション（`rmpc`） | `incidence` | 0.72 | 感度 |
| W6 | 帰属検査の式に残差MPC項を追加 | `attribution` | — | 検査 |

## 2. 式と入力

- 現金入力: `raw = cash − ss.household − pen.household_cash_delta_trn − replaced`（`replaced`はvatnet時のみ`w['quantity_replaced_price_benefit_trn']`、他は0）。
- 配分: `alloc_i = vat_i + med_i + identified_i`。N3の`identified_i = −flat_tax_i + premium_saved_i − EITC_i + extra_i`。
- `extra_i`（`n3_extras(co,y,native,cs)`）:
  - inkind: `0.7·x['in_kind_trn']`（セル`x['cell']`）。
  - div: `0.8·Σ co.firms[year].dividend_delta_trn × key_F_i`。
  - pens: `Σ co.pension[year].household_pension_cash_delta_trn × key_{E|P}_i`。
  - debit: `−native['pension_domestic_income_debit_trn'] × key_F_i`。
- キー（`Results/Allocation_Keys_by_Cell.csv`、各列は29セルで和が1、`Code/Allocation_Keys.py`で再生成可）: `key_F = share·income·fin`、`key_E = share·elder_share`、`key_P = share·income·pension`、ここで `fin = .05(1−e)+.10e`、`labour = .95(1−e)+.20e`、`pension = 1−labour−fin`、`e = elder_share`（N3_Components.stepの既存規則）。
- 効果: `effective = Σ mpc_i·alloc_i + rmpc·residual`、`correction = effective − mpc·raw`、`Ctarget += dom·correction/deflator`（式は既存のまま）。
- 残差MPC: 既定は`generic_mpc`（0.72）。感度0.60／0.80。

## 3. 排他と二重計上防止

- 相続・贈与税は配分しない。Ctargetの`(mpc−estate_mpc)·wealth_tax_delta`を維持し、報告列に`c42_cash_separately_treated = wealth_tax_delta`を追加して未配分指標から分離する。
- vatnetを使うとき、VAT配分額も`VAT − replaced`にする（Ctarget側の`−mpc·replaced`は変えない）。これで`raw`、配分、補正の恒等式が閉じる（検証済み）。
- 年金台帳・旧社会保障は、現行式（`cash − ss − pen`）を維持。N3では0。
- 年金基金運用益の振替（debit）は`SPE_PENSION_MODE=DOMESTIC_TRANSFER`のときのみ`extra`に入れる。他のモードでは0。
- 配分したチャネルは未配分に残さない（`residual = raw − allocated`）。

## 4. 固定対照の保持

- 既定オプションで固定C4.2の対照16ファイル（Annual／C5／Cells）がバイト一致することを確認済み（`Results/Control_Reproduction.json`）。新機能のスイッチは全てオプションキーで、固定の`Settings.json`のモードは変更しない。
- `Report.py`の既存の恒等式（セル合計＋残差＝現金入力、均一MPC等価、フィルタ後目標）は拡張版でも全て成立（4,050行、最大誤差2.8e-14）。

## 5. 最小試験（実行済み・再現可能）

1. 固定モードの再現（既定オプションでバイト一致）。
2. `Code/Verify_Identities.py`: 配分＋未配分＝現金入力、重み付き現金＝0.72×入力＋セル再加重、実効MPC＝重み付き現金÷入力。
3. `Code/Cash_Source_Bridge.py`: 源泉の和が現金入力に一致（閉じ誤差1e-9以下）。
4. COMMON_FLATは実効MPC 0.72、セル再加重ゼロ。

## 6. 設定（`Code/Settings_audit.json`）

主モード: NONE、COMMON_FLAT、COMMON_CELL。感度ケース（3代表経路CN/CB/AN）: AINKIND、ASTAT_E、ASTAT_P、AVATNET、AMIN、ARM060、ARM080。オプションキー: `alloc`（inkind, div, pens, debit）、`pens_key`（E|P）、`vatnet`、`rmpc`。

## 7. 実行範囲と未接続

- 実行済み: 代表3経路×SQ/F/N3の上記ケース（GDP・C5・財政・供給拘束を固定ランナーで実計算）。所要約565秒（2並列、45マクロ・24財政・24C5）。
- 未実行: STAT系の成分記録、全4経路、AC08（VATの消費キー）、年金の所得階層別統計の追加取得。
- 未接続: 相続の階層別帰着、配当の集中度、SQ/Fの年金集計差の内訳。

## 8. 推奨（優先順）

1. W1（報告のみ）を必ず入れる。計算結果が変わらず、残差の読み違いを防ぐ。
2. W2（AC07）を新モードで入れる。N3実質GDPは約0.3％低くなる。採否はOwner判断。
3. W3（AC01）を新モードで入れる。効果は小さい（+0.05）。
4. W4はスイッチのみ用意し既定オフ。年金キーはOwner判断、統計追加が出るまで残差維持。
5. 入れない: 相続のセル配分、基金振替の既定オン、VATの消費キー、残差MPCの変更。

## 9. Owner判断（政策変更に当たらないが採否が必要）

年金の帰着キー、AC07の採否、基金振替の相手方の確定。

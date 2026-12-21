# Work 接続仕様（次回Work限定ネイティブ統合用）

## 1. 置換点
- `gov_bond_market` の新規発行配分: 家計(5%診断)/NFC → 銀行（`credit_choice.allocate` の共有流動性・自己資本プール）→ 保険・年金（有限の預かり資金プール）→ 未消化。この**順序と式は現行のまま**、判定記録のみを `fin_underwriting.bank_order` / `underwrite_year` と同一の入出力に揃える。
- 制度枠（名目GDP×6.569993%、above_frame）と購入者側資金制約（unabsorbed）は別列で保持。unraised = above_frame + unabsorbed（自動補填0）。

## 2. 純関数 I/O (`Code/fin_underwriting.py`)
- `free_liquidity(reserves, encumbered, liq_min, deposits, leak)`: 預金は負債であり自由資金ではない。None→UNIDENTIFIED。
- `bank_order(requested, free_liq, free_cap, liq_use, cap_use)` → approved/reason/liq_used/cap_used/shortfall/required_liq/margin_liq。
- `underwrite_year(offer, hh_cap, nfc_cap, bank_free_liq, bank_free_cap, ins_pool, boj_authority=False, relax_bank=0, relax_ins=0)`: BOJ権限→AUTO_UNDERWRITING_FORBIDDEN。relax_* は反実仮想（仕訳なし、commit不可）。
- `UnderwritingLedger(enabled=False)`: trial/commit/discard、年1回、重複拒否、非保存仕訳・GOV債券負債の不保存・反実仮想は拒否。既定OFF時は何も commit しない。
- `gap_decomposition`, `nonadditivity`, `unraised`。

## 3. OFF 回帰
OFF では現行出力と完全一致（Current_Rule_Reproduction.csv: 290/290、settled・unabsorbed 差 最大6.6e-10、理由コード不一致0）。

## 4. 限定ネイティブ比較計画（次回Work）
対象 SQ/F/N3/N3_BOTH の各アンカー・対照、C−0.5%平時、2026基準 名目600/実質580、制度枠不変、BOJ引受0、準備預金新規供給0、地方余剰・政府預金97.066・C3/C4/CF4 不使用。ON/OFF差は流動性判定の余裕(margin_liq)年次表と債務・PB・利払い・未充足の別掲で示す。ON が既定になることはない。

## 5. 必須の追加出力（Results/Required_Additional_Outputs.csv）
銀行プールの年次トレース（候補別の使用前後自由流動性・資本）、銀行BS項目（準備、拘束、顧客預金、貸出、債券）、保険・年金の預かり資金プール（期首、給付控除、購入、期末）、判定余裕フラグ、F/N3アンカー・対照の引受列。これらが無い年は None のまま（較正しない）。

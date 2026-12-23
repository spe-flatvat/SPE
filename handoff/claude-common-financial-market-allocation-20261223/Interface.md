# Interface: 共通金融市場・主体間資金配分 (finmarket.py)

状態: default OFF（`finmarket.ENABLED=False`）。純関数のみ。native・モデル本体・UI・固定Workは未変更。家計側は固定Claude納品 `hhasset.py`（3b4834bf）をバイト同一で再利用。単位: 兆円。nativeへの接続は未実行（Report 参照）。

## 1. 段階と挿入点（年次試行内）
1. 期首計画: 各主体の確定済み期首残高・契約償還。政府は発行計画 `plan_issue`、既存の企業固定取得（ROWなし／現金15／現物交換）は priority 0 の固定取得。
2. 需要: 家計は `hhasset.household_funds → asset_scores → desired_purchases`。銀行・保険年金・企業の需要は既存native出力を使う（新規根拠なしの需要は作らない）。
3. 供給・審査: 政府債は `gov_issue_room(plan, placed)`（枠超過は例外）。銀行は `bank_room(credit_cap, loans, securities)` を貸出と証券引受で共有し `bank_underwrite`。株式・海外証券は供給根拠が無ければ供給0または需要のみ。
4. 配分: `allocate(supply, orders)`（priority昇順、同順位は有効需要=min(承認, 現金)の比例配分）。複数商品は `run_round(instruments, supply, orders, cash, issuer)` が指定順に処理し、買い手の識別現金を商品間で消費する。
5. 決済・台帳: `securities_entries`（NEW_ISSUE_CASH／NEW_ISSUE_BANK_DEPOSIT／SECONDARY）、`loan_entries`（貸出で預金創造、返済で消滅）。`balanced`・`deposit_balances`・`no_negative_deposit`。
6. 試行: `TrialLedger.stage → commit`（確定は一回、同ID再stageは PermissionError、discardで全消去）。年次繰越は確定分のみ。

## 2. 禁止（関数として0または例外）
`central_bank_auto_underwrite`=0、`bop_residual_funding`=0、観測構成の強制なし（`observed_reference_forces_allocation`=False）、外貨・海外証券は `foreign_execution` が通貨・供給・決済根拠なしで0。偽装資金・無制限信用・制度間流用・未払の削除・二重計上は関数に存在しない。

## 3. 台帳対応
政府債: 政府 BOND L = 家計・銀行(FIN)・保険年金・企業の BOND A（固定出力で全年・全8条件 1e-14 以内）。銀行購入は FIN BOND A / FIN DEP L（預金創造）、家計・保険年金・企業は DEP 減。

## 4. 固定出力から得た接続上の事実（診断。内生GDP効果ではない）
- 国債市場は2027–2036年は供給制約（発行計画を全額消化）、2037年以降は需要制約。銀行(FIN)の引受は2036年が最後で、以降は家計・保険年金・企業のみ。政府の未調達資金は HH_RF で2040年75.0兆円・2050年68.5兆円（年額）。
- 未調達資金は充当・補填せず「未調達」のまま保持する（偽装資金・日銀引受・BOP補填の禁止）。

## 5. native接続時の手順（Workが再実装せず使うため）
(1) `Code/finmarket.py` と `hhasset.py` を同一ディレクトリに置く。(2) 年次試行の「政府市場の承認・発行・現金決済」の直前で、既存の買い手別の承認額を `orders` に変換し `run_round` の結果と既存結果を照合（OFF時は既存経路そのまま、ON時のみ置換）。(3) 配分差を診断列に保持、決済は既存の識別現金のみ。(4) 受理した年だけ `TrialLedger.commit`。
実行コマンド（再現の基準）: `python3 -I -B Code/tests_fm.py`（62）、全スイート計1053。

## 6. 反証条件（成立でON不採用）
預金負、政府債 L ≠ 全買い手 A、執行が供給・承認・買い手現金を超過、固定取得（企業）と家計注文の合計が供給超過、銀行購入が貸出枠と共有されない、日銀自動引受・BOP補填が正、外貨執行が根拠なしで正、未来情報の使用、discard後の残存、commit済みIDの再stage、許容誤差1e-8・反復上限1800の緩和、OFF回帰が固定Workの生CSVとバイト不一致。

## 7. 代表30年計算→4政策比較へ進む条件
(1) nativeの再構築ステージ（bank_cb と root Run.sh と依存437 Blob）が用意されること。(2) 代表SQ ROWなしのOFFが固定Workと生CSVバイト一致。(3) ON 2026–2055完走と独立再実行の一致。(4) 銀行の証券引受余力・信用上限の出所（現状未識別）。(5) 既存STOP（F現金15の2051年を含む）を解消・隠蔽しないこと。比較に採用基準・順位付け・高GDP分岐選択を用いない。

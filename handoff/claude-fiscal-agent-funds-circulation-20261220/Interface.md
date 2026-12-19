# Interface｜Business Work向け 資金循環・決済契約（DRAFT・非採用）

機械可読契約: `Data/Settlement_Contract.json`、試験入出力: `Data/Test_Vectors.json`（`Code/check_vectors.py`で5件PASS）、実行コード: `Code/fce.py` `Code/fce_api.py`。

## 1. 置換・再利用の境界（M21年次関数に対して）
| 区分 | 内容 |
|---|---|
| **置換** | `Code/Settlement.py::settle(ledger)`（年内・支払者単位の比例清算、繰越なし）→ `fce_api.settle_year(state, year, claims, financing, opts)` |
| **そのまま再利用** | 請求権（`ledger.flows`、payer≠payee）の生成、財政核の金融フロー（国債発行・ローン増減）、GDP・所得・需要形成、Workの収束ループ |
| **新規に持ち回る状態** | `state = {dep, arrears[], ext, reserve}`（年末→翌年期首へrollover） |
| **新規の入力** | `financing`＝請求権でない預金増減（資金＝期首預金＋financing）。Workの `ledger.A[s]["DEP"]` から請求権の純額を引いた分に相当し、本成果は `Data/Financing_Flows_Derived.csv` で逆算例を示す |
| **二重計上防止** | 返済・BOP預金創出・準備金売却は請求権・所得・GDP需要に入れない。非現金項目(`noncash_items`)は決済から除外。統合GOV内の中央→地方移転は台帳に出さない。制度分割は総額保存（試験S2=S1） |

## 2. 入出力
- 入力 `claims=[(payer,payee,item,amount_trn)]`、`financing={sector:trn}`、`opts`（`row_fin clr_memo unid_memo noncash unid_ident ss_scheme repay ss_reserve_draw floor_frac`）、`shares`（制度別シェアCSV）。
- 出力 `(new_state, result)`: `annual`（支払・受取・未払・返済・メモ・BOP・預金・期末未払/未収）、`unpaid_lines`、`repayments`、`memo_closure_residual`、`noncash`、`reserve_drawn`、`ledger`（年,支払者,受取者,品目,発生,実支払）、`negative_funding`（強制補正しない）。
- 制度別SS: SS請求権は `SS_PEN/SS_MED/SS_LTC/SS_OTH` に分割（項目→シェア規則は `Code/fce.py::_split_ss`、規則外のSS項目は例外）。制度間の現金・準備金移動は禁止。
- 資金源は契約・制度上の根拠があるもの（自預金・金融フロー・自制度準備金（シナリオのみ））に限る。優先順位・フロア・BOP・シェアは**未校正の仮定**として扱う。

## 3. 同一期首試行・収束・一回コミット手順
1. 期首状態 `state_t` を固定（rollover元の確定済み状態）。
2. `Session.trial(year)` を反復：Workの内生帰還（資金実現→所得→消費・投資・生産→請求権）を `claims` に反映→`settle_year`。試行は永続状態を更新しない（`snapshot/restore`）。
3. 反復ごとの `max|Δ claims| < tol` で収束判定（本成果はFCE側の収束を実装せず、収束対象は**Work側の帰還**。固定点の接続試験はT10の模擬帰還のみ）。
4. 収束後 `Session.commit(year)` を**一回だけ**。二重commitは `DuplicateCommit`、非連続年は `ValueError`。確定した期末状態が翌年期首。

## 4. Workに必要な変更（最小）と未決事項
必要: (1) `settle` 呼出の置換と `state` の年次持ち回り、(2) `financing` の取り出し（請求権以外の預金増減）、(3) ROW/CLR/UNIDの扱い（`row_fin`等）の方針決定、(4) 制度別SSを使う場合は請求権の制度別発生、(5) 返済が所得に入らないことの回帰試験。
未決（Work/Ownerの判断）: BOP金融勘定をNIIPへ校正するか、返済優先順位とフロア、制度シェアの時間変化、公費の法定負担率連動、年金準備金売却の制度根拠、政府賃金の直接経路（一般政府雇用者報酬の統計）、未識別政府支払の相手方、帰属家賃の現金比率。
**固定経路（Work M21主体ON）を将来のネイティブON解として入力してはならない**（本成果は固定請求権上の部分再導出）。

## 5. 試験入出力
`Data/Test_Vectors.json`：T1資金不足(未払5)、T2翌年返済(返済5・請求権3のまま)、T7aBOP黒字(対外債権+6)、T8閉鎖残差メモ(6、未払0)、T9自制度準備金(売却5・未払3、他制度預金不変)。実トレース用は `Results/Functional_Tests.csv`。

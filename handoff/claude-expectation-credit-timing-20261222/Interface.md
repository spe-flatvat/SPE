# Interface（次Work接続仕様）  ※全関数は既定OFF・純関数・未同定は None
モジュール `Code/expect.py`（`fundalloc.Ledger` は先行Claudeと同一バイト）。

## 置換点（ネイティブ年次経路）
| 置換点 | 現行 | 接続する関数 | 条件 |
|---|---|---|---|
| 期待産出 | `F_Yexp_real = 前年実質GDP×(1+前年成長率)` | `gdp_expectation(prev, g)` | OFFで現行と一致（30件で差0を確認） |
| 事前与信上限 | 同年スクリーン時の準備預金・預金変化から算出 | OPENING時点の `free = R_open − m·D_open` を `InfoSet(stage=OPENING)` に格納 | S1適用ではなく診断。限定ONは次Workで判断 |
| 同年情報遮断 | なし | `InfoSet.put(name,value,stage)` / `read(name,at)`（後段の値の前段読みは `FutureInformation`） | 4行（SQ2040/2041, F2041, N3置換2041）で同年承認が開始時上限を超える |
| 決済順序 | 解は出力として決まる | `ordered_settlement(funds,due,orders,order)`、`ordering_bounds` | 順序は未同定。境界のみ。ONにしない |
| 売り手別期待 | なし | `scale_by_expectation(prev,exp,prev_out)`（仮定A1） | 仮定。根拠データ追加まで内生ONにしない |
| 局所診断 | なし | `jacobian_columns`, `iteration_matrix`, `spectral_radius` | 有限プローブのみ。一意性の証明ではない |

## 時点別入出力
OPENING→EXPECT→SCREEN→DELIVERY→SETTLE→CLOSE。各変数は `known_at` 以前の段階からのみ参照可。CLOSE で得た実現値は翌年OPENINGにのみ入る。試行値は `fixedpoint.picard` の変異ガード（先行Claude）で破棄。

## 台帳接続
資金は `fundalloc.Ledger`（`add_source`/`spend`）で1源泉1回のみ支出可（重複支出・過剰支出は ValueError）。決済の保存則: principal_paid+orders_paid+leftover=funds（試験済み）。

## OFF回帰
`SPE_TIMING_TRACE` 既定OFF時に既存出力とバイト一致であること。本納品ではネイティブ実行を行っていないため未実施（次Workの必須条件）。

## 限定ONの事前判定基準（事前固定）
(1) OFF回帰が一致 (2) 未来情報遮断の試験が全通過 (3) 資金保存・対応相手・重複拒否の恒等式 ≤1e-8 (4) 期待・順序の根拠が Results/Unidentified.csv の解消条件を満たす。(4)が満たされない候補は内生ONにしない。分岐の消滅だけを妥当性の根拠にしない。

## 未同定と解消条件
Results/Unidentified.csv 参照（期待営業キャッシュ、契約台帳、元本対投資の優先順、R2資金の定義、民法488条文、0.5/0.05/5年均等返済、ROW決済）。

## 次Workへの提案
代表分岐のみ（100系列再利用）で4政策×30年の内生比較を行えるのは、上記(1)-(4)を満たした候補に限る。現状は S2 部分・S3 順序が未達のため限定STOP。

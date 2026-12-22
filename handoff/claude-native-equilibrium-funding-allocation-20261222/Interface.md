# Work接続仕様（Interface.md）

## 1. 置換点・追加純関数（既定OFF、本体未変更）
| 関数 | 用途 | 現行との関係 |
|---|---|---|
| `fundalloc.existing_rule(op,due,funds,wanted,cap)` | 現行の支払→内部資金→信用→投資を再現 | 現行と同一（3ケース残差≤7.6e-10） |
| `fundalloc.single_pool_rule(pool,due,wanted,cap)` | 診断: 単一原資を元本→投資で各1回使用 | 診断のみ・不採用 |
| `fundalloc.Ledger` | 同一資金の重複使用・過大引出・未同定原資の使用を拒否 | 監査用 |
| `fixedpoint.picard(T,x0,damping,tol,maxit,seed_scale)` | 試行入力の非変異を検査する減衰反復 | 現行`x+d(T−x)`と同形 |
| `fixedpoint.active_flags / regime_switches / infeasible_control` | 反復中の有効制約・制御逸脱の記録 | 追加出力用 |
| `fixedpoint.classify_solutions / tail_rate / distance_bound` | 別枝/同枝許容差分離の分類、収束率・距離上界 | 診断 |
入出力は名目兆円、負値はValueError、未同定はNone（ゼロ扱いしない）。
## 2. OFF回帰
既存コードに接続しない限り挙動不変（本納品でWork本体は無変更）。接続時は `existing_rule` を既定とし、既存97系列がバイト一致することを確認する。
## 3. 追加出力（次Workで年次ログに追加を要請）
各反復: 元本推測・期日・支払候補・返済原資（R2）・営業現金・信用要求・承認・流動性上限・自由流動性（符号付き）・銀行準備・預金・有効制約フラグ・制御の実行可能域逸脱・ステッパー使用有無。確定年: 期首預金・延滞・増分貸出。
## 4. 次Workの最小ネイティブ検証（限定、採用目的でない）
(a) 2041年N3置換100%ON-1を現行・低初期値(0.8)・高初期値(1.2)・初期値0.9/1.1・減衰0.22/0.5・ステッパー無効の少なくとも7条件で実行し、到達枝（フラグ組）と停止残差を表にする。(b) SQ/F/N3共通個人税でも同条件の初期値感度2点以上。(c) 判定基準（事前固定）: 枝が単一→「年次解は一意に見える（有限試験）」、複数→「政策比較は枝条件付き」と記す。同一枝内の差が1e-6超なら悪条件フラグ。GDP高低による枝選択は行わない。(d) 制御を[0,期日]へ射影した変種は**診断のみ**で、現行規則の変更ではない旨を明記。
## 5. 判定基準
`classify_solutions`: ラベル不一致=DISTINCT_BRANCH、同ラベルで差≤許容=SAME_BRANCH_APPROX、同ラベルで差>許容=SAME_BRANCH_TOL_SEPARATED。
## 6. 未同定（`Results/Unidentified.csv`）
低初期値・低減衰の返済原資と銀行状態、ステッパー、TOL定数、ベクトル成分名、基底の一意性、借換契約。

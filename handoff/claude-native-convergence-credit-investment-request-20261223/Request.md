# SPE｜非収束・多重経路・信用投資制約の共通原因解析
Status: OWNER-AUTHORIZED / LIMITED ANALYSIS AND IMPLEMENTATION
Repository: spe-flatvat/SPE
担当: Claude
## 固定入力
- 最新Work e2046ec0dfcecdb30b1658727e81b274acef1efd : handoff/chatgpt-operating-cash-working-capital-native-20261223/
- 前段Work 506bf48840a48e815b696f361a064cd738b83ae1
- ROW統合Work 81ee12e2b4892bb6fef81c2ee1ce973ad9e6e732
- Claude e03ebe49eb5227ece938e0d6482ca8ad6edf8836, 1bf078516c21d283a9daa19c5da976a5f3556b49, 9d4fd7aa4cb5cbb84d455bbbf2bf6198af728ec4
## 目的
SQ・ROWなし2042年未収束を優先し、2041年N3置換100%三分岐及び2044年現物交換投資停止との共通原因を識別する。完走7主条件と既存140系列を維持する。
## 実施
1. 固定原本・失敗ログ・実行コード・依存先を自己回収。SQの2041年確定状態から2042年の反復履歴、残差ベクトル、更新写像、制約の活性化・切替、振動・周期・初期値依存を追跡する。取得不能な内部変数は明示し、推測で埋めない。
2. 期首期待・申請、銀行承認、当年不足、契約返済、資金床、投資履行、GDP・利益・決済ギャップの依存関係をコードと台帳で追跡。2041三枝と2044停止について同じ機構か別機構かを検証。経済的な資金不足と数値的な非収束を区別する。
3. 同一方程式・許容差の下で残差評価、局所写像、制約境界、複数解候補を診断する純関数を既定OFFで実装し、事前固定手計算試験を実行。数値解法改善候補と経済規則変更候補を分離し、前者は元方程式の残差・会計恒等式・再現性を検証する。後者は根拠・影響・反証条件を明示し未採用とする。単なる反復増加、許容差緩和、信用緩和、高GDP枝選択、架空資金は禁止。
4. ネイティブ実行可能ならSQ2042限定再現・候補比較を実施。不可能なら固定ログ・局所診断・人工試験まで実行し、Workで必要な追加出力と具体的な接続点を提示。既存646試験を可能な範囲で再利用し、新規試験と区別。全140系列再計算不要。
5. Report.md、Interface.md、Reproduce.md、コード、試験、結果表、ログ、Manifest、SHA256SUMSを個別原本で納品。InterfaceにはOFF回帰、同一方程式の判定、SQ30年再実行と4政策比較への移行条件、未解決STOP範囲を記載。
## 引渡し
work/claude-handoff の handoff/claude-native-convergence-credit-investment-20261223/ に格納し、固定Commitから事後取得して集合・サイズ・実バイトSHA-256を照合。所要時間、実行件数、初期不合格、残存制約を報告。追加開始承認不要。main変更、正式採用、Finding Close、DecisionLog、Freeze、HOLD解除は禁止。RP-023/M19–25 HOLD、RP-024 PENDING、M21 COMPLETED、既存固定基準を維持する。

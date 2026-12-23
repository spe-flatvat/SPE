# SPE｜共通家計の貯蓄・金融資産選択・国内外資金配分の構造改善
発出日：2026-12-23
Status：OWNER-AUTHORIZED / LIMITED ANALYSIS AND IMPLEMENTATION
Repository：spe-flatvat/SPE
納品先：work/claude-handoff
## 1. 目的
家計の所得・消費・貯蓄・金融資産需要を共通経済主体の経済規則として接続し、次Workでのネイティブ統合・30年内生計算に使える既定OFFの純関数を実装する。単なるGDP差分や残差配分ではなく、主体の意思決定と有限資金による履行を形成する。
## 2. 固定入力
- 最新Work：d3805ddb3eca837392de310d5c6a5d552a6eadd4 / handoff/chatgpt-social-security-institutional-allocation-native-20261223/
- 社会保障Claude：cdf8d447a8a60a94dd635098e27587fd2a09045f / handoff/claude-social-security-institutional-allocation-20261223/
- ROW Claude：a7fe745c079f23a93c91f368a4020491e8e10979 / handoff/claude-row-income-payment-capacity-20261223/
- 企業配分Claude：b80a9e2fb00c1908591b2526f8b2a728efc60fbc / handoff/claude-corporate-allocation-contract-credit-20261223/
- 一次統計Work：6d68061c02e6774647d1feda4aee35e91d0ce673 / handoff/chatgpt-primary-statistics-acquisition-20261219/
必要な先行成果は固定原本から自己回収し、実バイト照合する。既存916試験を再利用する。
## 3. 実施内容
1. 家計の期首BS、可処分所得、現金受取、消費、貯蓄、債務返済、資産取得・売却、評価差を年次分解。SNAと日銀資金循環の既存原本から預金・債券・株式・投資信託・保険年金・対外資産の観測範囲を確認し、直接保有と仲介経由、残高と取引、評価差を区別する。未同定は明示する。
2. 期首保有・前年確定情報による流動性需要、期待収益・リスク・保有構成による資産需要候補を形成する。観測構成比は参考であり強制配分しない。期待収益は現金ではない。較正不能な係数は人工感度として明示する。
3. 生活支出・約定返済・流動性床と投資可能資金を区別し、希望取得額、相手側供給・承認、決済可能額、実現額、未充足を分離する。預金・国内債券・株式・外国資産を識別可能な範囲で扱い、相手主体の資産負債・現金・取引を対応させる。売却は買い手と決済根拠がある場合のみ。新規発行と既発資産移転を区別する。保険年金資産を自由現金扱いしない。
4. 銀行・企業・政府・ROWとの接続仕様を作成。既存企業資金計画・候補A・ROW識別済み現金決済・S1を維持。ROW債なし、現金15（企業による固定取得）、現物交換を固定対照として維持し、家計の内生需要候補と重複計上しない。外国資産の通貨・供給・決済根拠がなければ需要のみ保持し、実行は限定STOP。BOP残差補填、架空現金、任意信用供給、制度間流用は禁止。
5. 既定OFFの純関数、時点別API、試行/破棄/確定一回、翌年繰越を実装。固定年次入力による診断と限定感度を4政策の利用可能な条件で実施。資金不足、収益期待変化、リスク変化、供給ゼロ、売却不能、二重計上防止、OFF回帰等の手計算期待値を実行前に固定して検証する。固定入力診断を内生GDP効果と呼ばない。
## 4. 次Work接続
Interface.md に差込点、入出力、単位、時点、台帳、政策共通性、OFF回帰、ON反証条件、代表30年計算から4政策比較へ進む条件を明記。SQ現金15の2048年、N3置換100%現金15の2054年の未収束は既存STOPとして保持し、原因解消を今回の必須条件としない。枝選別・許容1e-8緩和・反復上限変更は禁止。native起動・全系列再計算は今回要求しない。
## 5. 納品
Report.md、Interface.md、純関数コード、試験・期待値、診断CSV、再現手順、検証ログ、Manifest、SHA256SUMS、保全記録を個別原本で handoff/claude-household-financial-asset-choice-20261223/ に格納。ZIP禁止。初期不合格と訂正を開示。固定納品Commitから空のbareリポジトリへ事後取得し、集合・サイズ・実バイトSHA-256を照合、保全記録も再取得する。固定URL、件数、所要時間、未同定・STOP範囲を報告する。
## 6. 権限境界
今回の限定解析・実装・検証・指定handoffへの納品保全を承認対象とする。追加開始承認不要。正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main反映、HOLD解除は禁止。M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、B12-7 DEFERRED、R4保留を維持。候補は未採用。実行可能な範囲を完了し、未達を明示する。

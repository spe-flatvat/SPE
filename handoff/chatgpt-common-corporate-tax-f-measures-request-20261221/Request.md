# SPE｜共通法人税形成改善・F法人関連施策の限定ネイティブ統合
Status: Owner承認待ち / LIMITED IMPLEMENTATION AND EXECUTION
対象: Plus Work
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff

## 固定入力
- 最新Work: d3fd482f7bd181df47cfd2523dcc5b47cea7aef5（6系列・180行、教育等未同定維持）
- 医療控除統合: abc6e030ae7a0d40fea0dc307afb63f356dcf345
- Claude法人施策: 157798b1577a32217926b9652a18e01528a10dd3 / handoff/claude-f-corporate-defense-hyper-depreciation-20261221/
- 既存利益連動法人税Work: 881cee6759ed9384999b0abbebd73f90c7ef9c95 / handoff/chatgpt-enterprise-profit-native-integration-20261220/
- 同Claude: ba794b1051ad99d0b4ab304a45a8cb5a07395426
- 正式政策本文: ed36668086af97f1b7cb43f86f694adab86c3b32
固定版から必要原本を自己回収し、Claude API・Interface・試験および最新実行経路を確認する。既存成果を再利用し旧モデルを復活させない。

## 実施
1. 最新履行・発生台帳の企業売上、費用、利益、税務調整、現金を接続し、GDP比例法人税を利益連動の共通診断へ置換する。NFC/FIN、国地方、会計利益と税務所得、発生・納付・未払・旧債を区別。既存21.8%/29.2%等は診断値であり正式採用しない。観測根拠と未同定部分を明示し、税収合わせの逆算や残差補完は禁止。旧税と新税の二重計上禁止。
2. F正式本文の法人税23%の適用範囲を確認し、共通税形成変更とF固有変更を分離する。防衛付加税の法人税額基準/所得基準、取得年別ハイパー償却をClaude純関数から接続。税率・対象・段階・加速度・適格比は未確定であり説明用のみ。既存税務償却との重複、欠損、繰越、上限、コホート残高を確認。会計CFC・実物資本を税務償却で直接変更しない。税額下限、対向記帳、旧債回収、trial/commit/discardを維持。法人税をVAT50対50原資へ混入しない。
3. SQ/F/N3 C−0.5%平時2026–2055の共通税形成診断を実計算し、Fの23%のみ、付加税のみ、加速償却のみ、併用を必要最小限の代表ケースで分離する。説明用の代表値はClaude固定ケースから選択し明記する。共通条件を揃えた対照を確保し、F既存医療診断の選択は明示する。投資可能資金から既存投資判断・供給制約への内生接続を用い、投資を強制しない。識別不能な場合は限定診断として分離し、実行可能部分を納品する。既存6系列は再計算せず比較に再利用する。N3未接続税制、教育・土地・不動産、医療補てん変更は今回対象外。
4. 税発生・収納・未払・旧債、企業利益・内部留保・投資可能資金、税務償却残高、実現投資・資本・GDP・家計所得、PB・財政資金不足を年次比較。税務繰延と恒久減税を区別し、政策効果と共通構造変更を混同しない。比較HTML（単体・外部依存なし）とCSVを更新する。
5. Claude43試験、既存OFF回帰、代表再実行、主体別現金・対向記帳・税源保存・既存S1〜S5を確認。既存収束許容を維持し、未収束は限定報告。既存PASSの無意味な反復は不要。実行時間、初回失敗と訂正、未同定、未達を報告する。

## 引渡し
個別原本（コード、入力台帳、年次CSV、比較HTML、Report.md、再現手順、試験結果、Manifest、SHA256SUMS）を work/chatgpt-handoff の handoff/chatgpt-common-corporate-tax-f-measures-20261221/ に格納。固定Commitを空のbareリポジトリから事後取得し、集合・サイズ・実バイトSHA-256を照合して報告。ZIP禁止。追加開始承認は不要（Owner発出後）。実計算未達を文書のみで完了扱いしない。
M21 COMPLETED、RP-023/M19–25 HOLD、RP-024 PENDING、M20固定基準・名目アンカーHOLD、B12-7 deferred、既存Findingを維持。Acceptance、Finding Close、DecisionLog更新、Freeze、main反映、HOLD解除、政策採用・順位付けは禁止。

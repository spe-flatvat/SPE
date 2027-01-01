# SPE M-25f｜最終統合DF候補・2038年度非収束限定補完
Status: OWNER REQUEST / LIMITED RESEARCH IMPLEMENTATION AND EXECUTION
## 固定基準
- Work独立検算: adaa0fc4865e884f7945e6c31445e5524b60c7f0
  https://github.com/spe-flatvat/SPE/blob/adaa0fc4865e884f7945e6c31445e5524b60c7f0/handoff/chatgpt-m25f-final-integrated-verification-20270102/Report.md
- Claude DF原本: b37a1c501dbd2e2af0c27acedc6cfda52ad08c50
  https://github.com/spe-flatvat/SPE/tree/b37a1c501dbd2e2af0c27acedc6cfda52ad08c50/handoff/claude-m25f-housing-cash-cost-20270102/
## 目的
F・非労働成長−0.5%・複合リスクの2038年度停止のみを起点に、正式環境での収束を回復する。2037年度まではGDP・反復数一致、2038年度はClaude環境402反復で収束、Work正式環境1800反復で停止、家計旧現金項目残差1.7363e-5。原因は未確定。既存11ケースの独立PASS、DFの経済規則、既存GDP支出側FAIL2件の原記録と納入基準検算を維持する。
## 実施
1. 固定報告・コード・設定・原本索引を自己回収し、正式ランナー指定のPython/依存版・実行設定をWork証拠から確認。可能なら同一環境で停止を再現し、Claude環境との2038年初期状態、反復残差、分岐、現金上限、決済順序、丸め差を比較する。環境差を推測だけで確定しない。
2. 家計旧現金残差の原因を特定し、必要最小限の解法修正を研究候補として実装。許容差・反復上限は維持し、経済規則・政策・DF費用定義・消費性向を変更しない。補間、残差隠蔽、強制収束は禁止。解法のみで解消不能なら限定STOPと根拠を提出。
3. 対象Fを2055年度まで実行し、2038年の反復数・残差、現金・相手勘定、納入・資本形成、GDP恒等式を確認。修正OFF回帰と影響範囲の比較を行い、共通解法変更なら候補12ケースを再実行して既存11ケースの年次値・政策比較への影響を明示する。既存PASSを無意味に再取得しない。正式環境が構築不能なら代替環境を明記し、正式環境での解消を主張しない。
4. 新規課題は既存登録との重複を確認して次の空き番号を使用。Finding Close、正式採用は行わない。Pyodide全件試験は最終コード確定後に別途扱い、今回の必須範囲に追加しない。
## 成果引渡し
work/claude-handoff の handoff/claude-m25f-convergence-followup-20270102/ に Report.md、原因・残差比較、最小コード差分、再現手順、環境情報、回帰・影響比較、検査結果、生CSV原本または既存固定原本参照索引、サイズ・SHA-256索引を格納。新規原本は固定Commitから再取得し実バイトサイズ・SHA-256照合、欠落・余分を確認。ZIP禁止。大容量は分割格納。独立検算と自己検査を区別する。
main、正式Engine、公開版、政策裁定、既存HOLD対象を変更しない。M-25g AcceptanceはOwner裁定まで保留。追加承認待ちを挟まず許可範囲の実行・検証・固定納品まで進める。

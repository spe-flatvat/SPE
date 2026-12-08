# SPE｜C6・C7 供給側較正候補・限定統合再計算依頼
発出日：2026-12-08
Status: OWNER-AUTHORIZED / LIMITED EXECUTION
担当：ChatGPT Work
## 目的
SQ/F/N3の供給制約・需要吸収・投資の供給寄与に関する比較精度を高める。既存診断を再利用し、独立add-onを実装・実行・引渡しする。家計較正調査を待たない。実証根拠のない感度幅は較正済みと称さない。
## 固定参照・境界
- M20基準 cd441e1c24d79ebd0ea9eb718081bf201deeed68
- Claude供給側調査 0311d99ee2efe96591c2f592167d5f0c742a71b9 / handoff/claude-supply-side-audit-n3-gap-20261203/Report.md
- C4独立検算 adf7f01606bf0c8d7db082603d00f87bac3ccb3c / handoff/claude-c4-independent-verification-20261205/Report.md
- C4.1 58d837cafb248b66ddc77248a300972ded103236 / handoff/chatgpt-c4-1-calibration-20261205/
- 資本復興 5fa8272deacc7adc14b9229e66a8e55cc3ec73d5 / handoff/chatgpt-capital-recovery-addon-20261207/
既存成果を自己回収し、既存PASSを再利用する。M20・C4・C4.1・C5・jpfs・共通リスク・資本復興の固定成果を変更しない。main、タグ、DecisionLog、正式Acceptance、Freeze、Finding Closeは対象外。M19・RP-023 HOLD、RP-024 PENDING、R4当面保留を維持。新規承認ゲート・全面監査・ZIPは不要。特定政策に有利な結果への調整は禁止。
## 実装・実計算
1. C4.1 COMMON_05を比較条件とし、現行供給式・パラメータの実値を固定コードから確認する。先行診断値はslack 0.02、capacity_absorption 0.5、capital_yield 0.10、education_yield 0.06、education_decay 0.03。最新値と異なれば記録し、現行対照を優先する。
2. 平時比較は共通リスクモデルのNONE（リスク除外）を明示し、同一条件の固定対照を使用する。A/C×4成長経路×SQ/F/N3×2026–2055年を主比較とする。現行値の再現と、slack 0/0.005/0.01/0.02、吸収率0.25/0.5/1、資本収率0.05/0.10/0.15を一因子ずつ比較する候補とし、現行値重複は省略。全組合せは不要。代表C・−0.5%で低slackと吸収率の組合せを限定診断。根拠のある幅が得られれば理由を明記して調整可。教育Hがゼロなら教育収率・減耗率の無効性を確認し、C1/C2の新規接続はしない。
3. 最新資本復興モデルの代表C・−0.5% BACKGROUND/COMPOUNDで現行対照と選択した供給パラメータ候補を限定比較する。資本毀損・復興仮定は固定し、供給制約の変化のみを評価する。通常投資・資本の全面再構築、政策TFP、家計モデル変更、R4は対象外。
4. 実質・名目GDP、消費、投資、コア供給、吸収供給、潜在供給、未充足需要、拘束年数、税収、PB、条件付き債務、利払い・償還を年次出力。C5の定義を維持し、政策差とSQ自身の変化を分離。絶対差・相対差・累積差、供給拘束時期、パラメータ別寄与を比較する。価格・単位・勘定範囲を明記。実債務未接続の留保維持。
5. 現行設定で固定同条件結果を再現、完全キー・有限性・供給上限・C5恒等式・財政恒等式・変更対象外の入力維持を確認。先行slack診断との差はモデル版差と区別。外部根拠が不足する場合も感度実計算を完了し、推奨値の正式採用はしない。
## 実行・引渡し
既存再開ランナーを再利用し、入力・設定・コード指紋を分離。1セルNotebook、並列初期値2（1–3）、heartbeat、工程時間・異常ログ、チェックポイント再開を維持。Workで実計算し、コード・設定・根拠表・年次CSV・C5・比較CSV/HTML・検証・実行ログ・README・Notebook・SHA-256一覧を個別原本で引き渡す。
保存先：work/chatgpt-handoff / handoff/chatgpt-c6-c7-supply-calibration-20261208/
固定Commitから再取得して実バイトSHA-256照合、件数・終了コード・時間・代表値・固定Notebookリンク・留保を報告。GitHub保全は本依頼の範囲で承認。Owner管理Colabは後続引継ぎとし、未実施を明示。計画のみで完了扱いしない。

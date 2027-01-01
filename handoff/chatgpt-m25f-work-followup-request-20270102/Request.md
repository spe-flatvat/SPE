# SPE M-25f 補完｜担当別実行依頼
Status: OWNER-AUTHORIZED / LIMITED RESEARCH AND EXECUTION
Repository: spe-flatvat/SPE
発出日: 2027-01-02 JST

固定基準:
- 正式v7.0: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
- M-25e CAND: ddc41a6dc861d81174cc5e618e814e7e4414f5c6
- Work独立検算: f84a94ef9c45144893dc8e9f65a509d9e53315b2
- Claude CAL: 0e8087c24c95abad7710f27a2e2a03da3defcfc1 (handoff/claude-m25f-calibration-20270101/)

既存PASSと原本を再利用し、平穏/複合×0%/−0.5%×SQ/F/N3の12ケースを比較する。政策順位を改善するための調整は禁止。NORMALとDAMAGEは組で扱う。許容差・反復上限を変更せず、停止は補間しない。i001/i002等の未解決事項を維持し、正式採用、Finding Close、Freeze、main、公開版、政策裁定の変更は禁止。旧M19–25/R4 HOLDを維持。追加承認待ちを挟まず担当範囲の成果引渡しまで実行する。

## Work担当：CAL独立実行・検算
Claudeの固定CALを自ら取得・原本照合し、既存M-25fの正式ランナー環境（Python 3.12.16、numpy 2.3.5、pandas 2.2.3等は固定ランナー指定を優先）で12ケース再実行。既存CAND・v7.0対照は同一条件なら再利用する。環境差と変更差を区別し、OFF回帰、i028修正維持、資産別ロールフォワード、帰属家賃、部門資金過不足、信用・決済、支出GDP恒等式を独立検算する。i033/i034の分解、i035較正値の公表根拠と適用範囲、住宅償却率感度、N3順位変動を確認する。診断停止2件は影響範囲を明示し、必要な再現に限定する。Claudeの住宅修正版を待たずCALを完了し、後続固定版受領後の差分検算は別段階とする。Pyodideは可能なら確認し、未実施なら明記する。
納品先: work/chatgpt-handoff / handoff/chatgpt-m25f-cal-independent-20270102/

## 成果引渡し
Report.md、Comparison.md、Verification.md、Reproduce.md、必要な較正根拠・課題登録・コード差分・年次生CSV・原本索引を個別ファイルで格納。既存同一原本は固定参照で再利用可。新規原本はサイズ・実バイトSHA-256を記録し、固定Commitから再取得して照合する。ZIP禁止。大容量は分割格納し、欠落・余分・不一致を報告する。自己検査と独立検算を区別し、未完了・停止・採否推奨を明示する。正式採用はOwner裁定に委ねる。

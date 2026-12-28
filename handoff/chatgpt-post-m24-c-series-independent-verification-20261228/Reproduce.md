# C系列独立計算の再現と照合

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0の公開固定環境で実行した。M22のSetup出力を複製し、銀行ステージを固定候補コミット 75b0db52fbfcf05fb54066fda741d075300a54ab の Runtime/bank_cb で置換した。先行と同じM22・固定M24at入力および Repro_Code/repro.sh を用いた。

- Execute_Independent.sh が原本取得・サイズとハッシュの照合・ジョブ構成を記録する。Config/Independent_Jobs.txt と Config/Additional_Sensitivity.txt、Config/Additional_Regression.txt、Config/Diagnostic_Seed_Jobs.txt、Config/Selected_Additional_C3.txt、Config/Selected_Taiwan_C3.txt は別レーンで実行した行。初期値診断は既存のLOW_SEEDのみを追加した。Config/Remaining_C3_Jobs.txt の状況は Case_Ledger.csv で確認できる。
- Check_C_Series.py FIXED_C_FOLDER RUNS PRIOR_B0_FOLDER DEST で独立検査を行う。Check_OFF.py RUNS DEST でOFFを照合し、Verify_Inputs.py FIXED_C_FOLDER DEST で原本と先行比較資料を照合する。
- Extract_B0_Reference.py PRIOR_B0_FOLDER DEST、Compare_C_Series.py DEST PRIOR_B0_FOLDER PRIOR_B3_FOLDER PRIOR_B3_RUNS、Build_Report.py DEST の順で比較・報告を生成する。原本の経路は入力照合台帳を参照。固定C候補の別環境値は別表に保存する。
- 主要な年次マクロ・量・信用・財政・配当・資金計画・引受CSVをケース別に保持した。全生成CSVの Raw_Hashes.csv に指定ブランチの格納分とワークスペースのみの保全分を記載した。

## 再開した優先C

先行納品 `686313d1139bc82e18002f8cb326576dd1c8dcf4` の完走ケースおよび先行B系列を再利用した。再開対象は同版のケース台帳で未実行だった10件。固定候補の設定行を `Config/Resume_Jobs.txt` にそのまま収載した。上記の固定環境で同じ再現スクリプトを実行し、`Logs/Resume_Execution.log` に結果を追記した。閾値と候補機構は固定設定を使用した。

`Custody_Receipt.csv` は先行納品版の照合台帳。再開納品版の事後取得結果は `Resume_Custody_Receipt.csv` を参照。各ケースの `Raw_Hashes.csv` の `WORKSPACE_ONLY` は実行環境で回収した原本を示す。指定ブランチから取得できる生CSVの範囲は同台帳の `YES` 行を参照。

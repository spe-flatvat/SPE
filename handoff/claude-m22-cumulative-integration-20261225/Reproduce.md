# Reproduce
1. M22パッケージ（9a968817、Setup.sh、`Config/M22_Pins.txt`）で実行ルート ROOT を準備。
2. `bash Apply_Overlay.sh ROOT`（元SHAを確認してオーバーレイ10ファイルを適用）。`--verify` で適用状態のみ確認。
3. 全OFF：`bash Run_Integrated.sh ROOT P0_ALL_OFF casefile`（casefile: `X_IQ0 SQ COMMON NONE 1 BOTH 0 0 2055 A`、F/N3は政策名を変更）。他のプロファイルも同様（約1.5〜2分/ケース）。
4. 85/85照合：同一環境で元のM22ステージCM_ONの出力とバイト比較（`Code/integ.py` I01）。固定原本との照合は M22 パッケージの Compare.py（補完環境では13/85）。
5. `python3 -I -B Code/annual.py ROOT/runs Data Config/Cases.csv`、`effects.py`、`integ.py ROOT/runs M22_RUNS Results`。
6. 環境：補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。固定Work環境とは異なる。原本CSVは外部未格納。
7. 実行ルートの Run_Integrated は環境変数 SPE_SS_INSTITUTION=S1 SPE_ROW_CAPACITY=ON SPE_HH_ASSET=ON SPE_COMMON_FINANCIAL_MARKET=ON を設定する（M22パッケージの Run.sh/Household_Run.sh と同じ）。

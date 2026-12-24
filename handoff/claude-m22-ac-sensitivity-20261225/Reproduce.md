# 再現手順

前提: M22直接起動基盤 `9a968817` を Setup.sh で用意した ROOT と、累積オーバーレイ（`handoff/claude-m22-cumulative-integration-20261225/Apply_Overlay.sh`）の適用。実行は逐次のみ（共有 fiscal-source.git）。Python は常に `-I -B`。

1. `bash Apply_Overlay_AC.sh ROOT`（`--verify` で適用状態だけ確認）。基底SHAが想定外なら中止する。
2. 新規実計算: `bash Run_AC.sh ROOT A_NEGATIVE_M05 SQ AQ0`、同様に F／N3、`C_BASE_1PCT` で BQ0／BF0／BN0（各 70〜100秒、出力 `ROOT/runs/X_<TAG>`）。経路を指定しない既存の起動（`SPE_AC_ROUTE` 未設定）は従来と同じ C_NEGATIVE_M05。許容外の経路は起動前に拒否される。
3. 年次データ: `python3 -I -B Code/annual.py ROOT/runs Data Config/Cases.csv`（出力名は Annual_Comparison.csv／Run_Summary.csv。納品では `_M22_AC` を付けて保存）。
4. 検査: `python3 -I -B Code/ac_checks.py ROOT/runs .`（A08 は先行納品の起点ファイルのキャッシュ場所を絶対パスで読む。環境に合わせて `base` を変更）。実効入力ダンプは `SPE_AC_OPTIONS_DUMP=/path/file.json` を付けた実行で得る（`Logs/Effective_Options_*.json`）。
5. UI: `python3 -I -B Code/Build_UI_AC.py UI/Comparison_AC_Standalone.html Results/UI_Data_AC.json`。実ブラウザ試験は `?selftest` を付けて開くと、タイトルが `SELFTEST PASS` になる。

生CSV（1実行あたり85件、約12MB）はリポジトリに格納していない。再生成は上記手順による。環境は補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）で固定Work環境ではない。

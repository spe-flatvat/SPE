# Reproduce

環境：M22パッケージ（chatgpt-m22-integrated-runtime-20261224、SHA256SUMS検証）＋e6e0b359累積差分（全追加候補OFF＝Business統合候補、M0=CR0で85/85一致を確認）＋本overlay。補完環境 Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1（固定Work環境3.12.16/2.3.5/2.2.3と異なる。Workとの数値比較は本納品に含まない）。
1. 累積差分適用済みステージのコピーに `bash Code/native_overlay/Apply_Overlay.sh <COPY>`（SHA検証→patch→SHA検証。新規コピーでバイト一致確認済）。
2. 逐次実行 `Code/native_overlay/Run_Case.sh ROOT TAG POLICY [ENV=…]`（ケース行 `X_TAG POLICY COMMON NONE 1 BOTH 0 0 2055 A`）：M0 SQ／SQL SQ LAW／SQL2（反復）／SQY SQ LAW_YEAR／F0 F／FL F LAW／FA F APR／FLA F LAW+APR／N30 N3／N3L N3 LAW／N3L2（反復）。各約2分。
3. `python3 -I -B Code/analyze.py RUNS_DIR Results` → `python3 -I -B Code/checks.py Results/Checks.csv`。
4. 単体：`python3 -I -B Code/tests_m23.py STAGE_DIR`（53/53）。
Raw CSVは外部保存せずローカルのみ。

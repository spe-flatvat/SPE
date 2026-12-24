# 再現手順（過去64段の再構築は不要）

1. M22固定パッケージ 9a968817 の `Setup.sh ROOT` で新規環境を構築（補完環境を使う場合は前回 ad9428fc の Reproduce と同じ。pypi.org拒否のため固定版依存は取得不可）。
2. 固定ステージを**複製**し、差分を適用する: `bash Code/native_overlay/Apply_Overlay.sh ROOT/stages/bank_cb`（原本ステージのSHAを確認してから patch、`expbank.py` を追加し、結果SHAも確認）。ROOT/stages/bank_cb が複製になるよう、別ROOTを作る（本納品では原本ROOTの stages 以外をリンクした別ROOTを使用）。
3. ケース実行は**1ケースずつ順に**: 
   - `bash Code/native_overlay/Run_Case.sh ROOT R0`（OFF）
   - `bash Code/native_overlay/Run_Case.sh ROOT E SPE_EXPECT_FORM=MEAN3`
   - `bash Code/native_overlay/Run_Case.sh ROOT A SPE_BANK_ALLOC=PRORATA`
   - `bash Code/native_overlay/Run_Case.sh ROOT EA SPE_EXPECT_FORM=MEAN3 SPE_BANK_ALLOC=PRORATA`
   各約2分。並列実行は fiscal-source.git の共有で失敗する（観測済み）。出力は ROOT/runs/X_<タグ>。
4. 試験・集計: `python3 -I -B Code/tests_eb.py`、`python3 -I -B Code/analyze.py ROOT/runs Results ROOT/runs/CM_ON`（前回M22のCM_ONがある場合のみ。ない場合は該当行が欠ける）、`python3 -I -B Code/checks.py ROOT/runs Results/Checks.csv`。
期待される結果: R0は原本ステージ実行と85/85バイト一致、EAの再実行は85/85バイト一致、各ケース2026–2055。

# Reproduce
1. 前提：M22直接起動ルート（9a968817）のコピーに累積オーバーレイ（…→d26200dc F還元接続）が適用済みの `stages/bank_cb`。
2. `bash Code/native_overlay/Apply_Overlay.sh <stage copy>`（SHA256検査付き）。
3. 単体：`python3 -I -B Code/tests_m23c.py <stage> <behavior_run.py>`（28件）、`python3 -I -B Code/tests_m23d.py <stage>`（11件）。
4. 実計算（逐次）：`Code/native_overlay/Run_Case.sh ROOT TAG POLICY [ENV=...]`。ケースとフラグは同スクリプト冒頭と `Logs/Run_Sequence.sh`。参照ケース（SQL・FL・N3L・FRX）は先行納品と同じ手順。
5. 診断：`python3 -I -B Code/diag.py <ROOT>/runs <OUT>`。
6. 環境：補完環境（3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。固定Work環境とは版が異なる。
7. 原本CSV（約12 MB/ケース）は外部に格納していない。再生成は約2分/ケース。

# Reproduce

1. 前提：M22直接起動ルート（固定9a968817）のコピーに、累積オーバーレイ（CR e6e0b359、M23税 54ac96cf、M23給付・地方移転 0e3b4ec4）が適用済みの`stages/bank_cb`。
2. `bash Code/native_overlay/Apply_Overlay.sh <stage copy>`：元ファイルのSHA256を確認し、`Overlay.patch`を適用、`NativeRebate.py`を追加、適用後SHA256を検査（`Original_SHA256.txt`、`Overlay_SHA256.txt`）。
3. 単体：`python3 -I -B Code/tests_m23c.py <stage>/ <engine behavior_run.py>`（28件、実行前に固定）。
4. 実計算（逐次、並列禁止）：`Code/native_overlay/Run_Case.sh ROOT TAG POLICY [ENV=...]`。ケースとフラグは同スクリプト冒頭に記載。TAX4_REFの参照は同環境で実行したSQL（SQ＋LAW）のTax_Sources.csv。
5. 集計・検査：`python3 -I -B Code/analyze.py <ROOT>/runs <OUT>`（`Results/*.csv`を生成）。
6. 環境：補完環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1）。固定Work環境とは版が異なる。固定環境との一致は主張しない。Business Workは固定環境で同手順を再実行して突合する。
7. 原本CSV（各実行85ファイル、約12 MB）は外部に格納していない。実行環境内のローカルのみ（`runs/X_<TAG>/`）。必要な場合は上記手順で再生成できる（約2分/ケース）。

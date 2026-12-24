# Reproduce
1. 基盤：M22直接起動ルート 9a968817＋累積オーバーレイ（→2d14a183）。`SPE_M23_FOOD_VAT=LAW`、代表ROW債なし2026–2055、約1.5〜2分/ケース、逐次。
2. OFF参照：SQL/FL/N3L（先行納品どおり）、OFF回帰：FLR（スイッチ未設定のFL再実行）。
3. ON：`SPE_ROW_CLR_LINEAGE_DIAG=ON` で ケース `SQN`(SQ)、`FLN`(F)、`N3N`(N3)、独立再実行 `FLN2`(F)。ケース行は `X_<TAG> <POLICY> COMMON NONE 1 BOTH 0 0 2055 A`。
4. `Code/NativeROW.py` を ステージ bank_cb の NativeROW.py と差し替える（変更前 SHA256 6ae137c6…を確認）。
5. 診断：`python3 -I -B Code/rowsettle.py <ROOT>/runs <OUT>`。
6. 環境：補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。固定Work環境とは版が異なり、一致は主張しない。原本CSV（約12 MB/ケース）は外部に格納していない。
実行時間：FLN 103s／SQN 91s／N3N 96s／FLR 106s／FLN2 88s。

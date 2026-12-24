# Reproduce
1. 基盤：M22直接起動ルート 9a968817＋累積オーバーレイ（→c7f4b62d。NativeROW診断はOFF）。`SPE_M23_FOOD_VAT=LAW`、ROW債なし2026–2055、約1.5〜2分/ケース、逐次。
2. `Code/NativeChoice.py` を bank_cb の NativeChoice.py と差し替え（変更前SHA 014ce446…を確認）。
3. ON：`SPE_EXT_HURDLE_WAIVER_DIAG=ON` で SQW(SQ)、FLW(F)、N3W(N3)、再実行 FLW2。OFF回帰 FLR2（未設定のFL）。ケース行 `X_<TAG> <POLICY> COMMON NONE 1 BOTH 0 0 2055 A`。
4. 診断：`python3 -I -B Code/extclaims.py <ROOT>/runs <OUT>`。
5. 環境：補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。固定Work環境とは異なる。原本CSVは外部未格納。

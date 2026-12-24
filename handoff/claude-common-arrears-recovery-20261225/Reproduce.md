# Reproduce
1. 参照ケース（SQL、FL、N3L）は先行納品の手順で再生成する（M22直接起動ルート 9a968817＋累積オーバーレイ…→2d14a183、`SPE_M23_FOOD_VAT=LAW`、代表ROW債なし 2026–2055、約2分/ケース、逐次）。
2. 診断：`python3 -I -B Code/arrears.py <ROOT>/runs <OUT>`。
3. 環境：補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。固定Work環境とは版が異なる。
4. 原本CSV（約12 MB/ケース）は外部に格納していない。

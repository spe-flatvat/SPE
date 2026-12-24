# Reproduce
1. 参照ケース9本は先行納品の手順で再生成（SQL/FL/N3L：2d14a183系、SQN/FLN/N3N：c7f4b62d、SQW/FLW/N3W：69710893、`SPE_M23_FOOD_VAT=LAW`、ROW債なし2026–2055、約1.5〜2分/ケース、逐次）。
2. `python3 -I -B Code/test_trade.py <STAGE_DIR> Results/Tests_NativeTrade.csv`。
3. `python3 -I -B Code/tradeform.py <ROOT>/runs <OUT>`。
4. 環境：補完環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5／scipy 1.18.1）。原本CSVは外部未格納。

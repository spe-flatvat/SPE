#!/bin/sh
# B12-4 固定ランナー再現の実行手順（本検算で実際に使った構成）。固定ランナー(Run_Consumption.py等)は無改変。
# 入力: ENGINE=B11-4(3357cf16…), F1=F1(876c7e14…), BASE=B11-5(15845e17…), B12=B12-2(ef855fca…), B123=B12-3(fbcab85d…), T=B12-4(0be49543…)
#       CACHE=固定バイトのキャッシュ, TREES=M20ソース(6ffd83bb/235d6e78)
# 環境適応: raw.githubusercontent.com が遮断されているため、curlを局所クローンのgit show(同一commit:path)へ向けるshimをPATHに置いた。入力バイトは固定SHAで照合される。
# 1並列。作業ディレクトリが既に在ると固定ランナーは失敗するので、毎回新規。Extract_CashのoutとAnalyze_Consumptionの--outは同一ディレクトリ（B12-4 Reproduce.mdどおり）。
COMMON="--engine $ENGINE --base $BASE --b12 $B12 --b123 $B123 --cache $CACHE"
export PATH=<shim>:$PATH
# 1) B11-5対照（介入なし、1系列・30年）と固定入力の抽出
python3 -B $T/Run_Consumption.py $COMMON --f1 $F1 --trees $TREES --work ref
python3 -B $T/Extract_Cash.py $COMMON --work ref --out ex
# 2) B12-4診断（固定現金、1系列・30年）を2回
python3 -B $T/Run_Consumption.py $COMMON --f1 $F1 --trees $TREES --work run  --fixed-cash ex/Fixed_Cash.csv
python3 -B $T/Run_Consumption.py $COMMON --f1 $F1 --trees $TREES --work run2 --fixed-cash ex/Fixed_Cash.csv
# 3) 固定分析の再生成（参照出力 ex/* を --out に置いてから実行）
mkdir out && cp ex/* out/
python3 -B $T/Analyze_Consumption.py $COMMON --work run --out out
# 4) 独立検算（自作）。IN_ROOT: T(B12-4) R1,R2(run,run2のnative/<job>) EX(ex) REGEN(out) B5(B11-5) T2(B12-2) T3(B12-3)
python3 -I Code/Check.py IN_ROOT Results

#!/bin/sh
# B12-3 固定ランナー再現の実行手順（本検算で実際に使った構成）。固定ランナー(Run_Expansion.py等)は無改変。
# 入力: IN/engine=B11-4(3357cf16…), IN/f1=F1(876c7e14…), IN/base=B11-5(15845e17…), IN/b12=B12-2(ef855fca…), cache=固定バイトのキャッシュ, trees=M20ソース(6ffd83bb/235d6e78)
# 環境適応: raw.githubusercontent.com が遮断されているため、curlを局所クローンのgit show(同一commit:path)へ向けるshimをPATHに置いた。入力バイトは固定SHAで照合される。
# 1並列、2回（run, run2）。作業ディレクトリが既に在ると固定ランナーは失敗するので、毎回新規。
PATH=<shim>:$PATH python3 -B T/Run_Expansion.py --engine IN/engine --base IN/base --b12 IN/b12 --f1 IN/f1 --cache IN/cache --trees IN/trees --work run
PATH=<shim>:$PATH python3 -B T/Analyze_Expansion.py --engine IN/engine --base IN/base --b12 IN/b12 --cache IN/cache --work run --out regen
python3 -I Code/Check.py IN_ROOT Results      # IN_ROOT: T(B12-3) B5(B11-5) T2(B12-2) R1 R2 REGEN ENGINE B105

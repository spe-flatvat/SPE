#!/bin/sh
# B12-2 固定ランナー再現の実行手順（本検算で実際に使った構成）。固定ランナー(Run_Zero.py等)は無改変。
# 前提: IN/engine=B11-4(3357cf16…)、IN/f1=F1(876c7e14…)、cache=固定バイトのキャッシュ、trees=M20ソース(6ffd83bb/235d6e78)。
# 環境適応: raw.githubusercontent.com が遮断されているため、curlを局所クローンのgit show(同一commit:path)へ向けるshimをPATHに置いた。入力バイトはFetch.pyの固定SHAで照合。
# 実行は1並列、3回（R1,R2,R3）。R3では実行中に3つの外生トレースが揃った最初の瞬間にコピーする監視を併走（trace_first）。
PATH=<shim>:$PATH python3 -B T/Run_Zero.py --engine IN/engine --f1 IN/f1 --cache IN/cache --trees IN/trees --work run3 --zero-supply-technology
python3 -B T/Capture_References.py trace_first External_Path_Trace.csv   # 最初の完全トレースから
python3 -B T/Analyze_Zero.py --engine IN/engine --baseline IN/B11-5 --audit IN/claude-b12-1 --cache IN/cache --work run3 --out REPRO   # REPROにはExternal_Path_Trace.csvを先に置く
python3 -I Code/Check.py IN_ROOT Results

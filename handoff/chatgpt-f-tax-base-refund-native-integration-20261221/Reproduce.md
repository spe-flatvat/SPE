# 再現

先行Workの再現手順でM21・履行発生統合・共通税政策までを用意する。今回の差分を先行Work最終ステージの AgentYear.py に適用し、FBroadening.py を同じディレクトリへ置く。既存の tax_policy.py、固定税診断CSV、ランチャー依存は先行Workと同じ。Code/Run.sh を作業ルートへコピーする。

```bash
patch --fuzz=0 -d stages/bank_cb -p1 < result/Code/AgentYear.patch
cp result/Code/FBroadening.py stages/bank_cb/
cp result/Code/Run.sh .
PYTHONPATH=stages/bank_cb python result/Code/Test.py
SPE_F_MED_DIAGNOSTIC=ON bash Run.sh F ON
SPE_F_MED_DIAGNOSTIC=ON bash Run.sh F REPEAT
SPE_F_MED_DIAGNOSTIC=OFF bash Run.sh F OFF
python result/Code/Collect.py runs /path/to/fixed/Results result/Results
```

固定対照の再利用元はInputs.md。OFFログ内の税額CSVは今回追加の診断列を持つため、先行版との実バイト比較では当該CSVを別扱い。HTMLは外部JSなし。

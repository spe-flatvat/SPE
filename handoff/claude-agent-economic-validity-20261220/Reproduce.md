# Reproduce
固定入力はgit fetchで取得: `79bda945ad7185318dd0a4c5e172609fa044a0e3`（Work）、`1ea9af04014035880e376cb9a547fa7916b0bb74`（比較）、`6d68061c02e6774647d1feda4aee35e91d0ce673`（一次統計）。SHA-256は`Data/Fixed_Dependencies.csv`。
```
W=<79bda945>/handoff/chatgpt-asset-linked-property-income-20261220 ; P=<1ea9af04>/handoff/chatgpt-primary-income-formation-20261220 ; X=<6d68061c>/handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted
python3 -I -B Code/analyze.py $W/Results $P/Results $W/Data $X Data Results
python3 -I -B Code/test_ext.py $W/Data Results/Functional_Tests.csv
python3 -I -B Code/check_vectors.py Data $W/Data
```
数秒で完了。`-B`でキャッシュを作らない。

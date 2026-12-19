# Reproduce（再現手順）

前提: Python 3（pandas・numpy）。固定入力はfixed SHAからgit fetchで取得（`raw.githubusercontent.com`は不可）:
```
git init --bare chk.git && cd chk.git
git fetch --no-tags https://github.com/spe-flatvat/SPE bfa7394ad572c3caf758cf5e01e5dd15619fbcab:refs/heads/on     # Work M21主体ON
git fetch --no-tags https://github.com/spe-flatvat/SPE 6d68061c02e6774647d1feda4aee35e91d0ce673:refs/heads/stats   # 一次統計抽出表
```
展開先を ON=…/handoff/chatgpt-native-agent-bidirectional-continuation-20261220/Results/ON、EXT=…/handoff/chatgpt-primary-statistics-acquisition-20261219/Data/Extracted とする（SHA-256は `Data/Fixed_Dependencies.csv` と照合）。本ディレクトリで:
```
python3 -I -B Code/build_ss_scheme_evidence.py $EXT Data            # 制度別証拠・シェア
python3 -I -B Code/run_fce.py $ON Data Results                       # 段階S0〜S4c、要因分解、整合、Run_Checks
python3 -I -B Code/make_tables.py $ON x $EXT Data Results            # 対応表・未識別台帳・医療・依存表
python3 -I -B Code/test_fce.py $ON Data Results/Functional_Tests.csv # 機能試験19
python3 -I -B Code/check_vectors.py Data                             # 契約ベクタ5
```
`make_tables.py` の第2引数はダミー。実行時間は数十秒。キャッシュ(`__pycache__`)は `-B` で作らない。`Results/` は上書きされる（引渡し済みの原本は別ディレクトリに保全）。

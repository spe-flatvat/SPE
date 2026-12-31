# 再現手順

基底は Claude固定納品 674e8a07 の実行用 `stages/`（先行の手順どおりに M22 固定パッケージから作る ROOT）。

1. `code/CapitalPrice.py` と `code/InitialAlign.py` を `stages/bank_cb/` に追加する。
2. `code/AgentYear.diff` と `code/NativeDebtRoll.diff` を適用する（`patch -p1`、`stages/bank_cb/` で実行）。
   `code/AgentYear.py`、`code/NativeDebtRoll.py` は適用後の全文で、照合に使える。
3. `settings/World_Growth_GS2022.csv` を ROOT の `inputs/` に置く（交差診断で使う）。
4. `settings/jobs/*.txt` を ROOT の `jobs/` に置き、パスを合わせる。
5. `code/run.sh <job名>`（中身は `Run_Cases.sh <PKG> <ROOT> <jobs> <inputs_ext> 2`）。
6. `code/analyze.py`、`code/build2.py` で集計と比較HTMLを作る。パスは作業環境に合わせて直す。

## jobの対応

| job | 内容 |
|---|---|
| m1 | 価格整合、両方（SQ・F・N3、2075まで） |
| m2 | 初期整合、内訳（消費性向だけ・輸入係数だけ） |
| m3 | 価格の感度、公共資本＋海外需要の交差 |
| m4 | 30年（2056まで） |
| m5、m6、m12 | 政策応答と余剰能力（SQ、F、N3） |
| mf | F修正版の本計算 |
| m7〜m10 | Work係数、海外需要、公共資本、収支為替 |
| m11 | ショックなしの再構成 |
| m13 | 検査用出力を除いたコードでのFの再実行（一致確認） |

m1・m2のF（P_F、I_F、PI_F）は修正前に停止した記録で、結果は mf の `*_F2` を使う。
実行名は `X_<タグ>`。T_* は短期の確認実行。

## 原本

`Raw_Index.csv` は各実行フォルダ直下の原本の大きさとSHA-256。原本は作業環境に保持しており、GitHubへの全量格納は未実施。

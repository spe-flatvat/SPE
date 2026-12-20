# 再現

1. 固定依頼書b1bbc84、最新L3 44944fd、Claude dc73a5b、E f52600d、R e5bb020を取得する。固定依存一覧は `Data/Verified_Inputs.csv` を参照。作業ルートに固定入力のGitリポジトリを `source`、Claude入力を `inputs/handoff`、本納品を `delivery` として展開する。
2. 先行企業利益固定納品の再現手順で、資金循環統合の `Prepare.sh` と固定M21台帳を使って `workspace` を準備する。Git依存オブジェクトを `fiscal-source.git` から参照可能にする。
3. `bash delivery/Code/Stage.sh source/handoff stages`。
4. `SPE_EXT_NATIVE=E2 SPE_REPAYMENT=R2 SPE_NATIVE_FIN=STANDARD SPE_NATIVE_ASSET=L3` をexport。 `SPE_FIN_BOJ` に先行FIN統合 `Integration/Data/BOJ_Heterogeneity_2026Q1.csv` の絶対パスを設定する。
5. 例として `SPE_CREDIT_CHOICE=C2 bash delivery/Code/Run.sh "$PWD" DIV runs/C2`。C1・C3・C4も同様。空文字で `runs/OFF`、C2の再実行を `runs/REPEAT` に生成する。法人課税は公認の既存式を用いる。各出力は新規ディレクトリを使う。
6. `python3 -B delivery/Code/Audit.py`、`python3 -I -B delivery/Code/tests.py`、`PYTHONPATH=delivery/Code python3 -B delivery/Code/TestNative.py`。計算残差は既定1e-8兆円、価格1e-12。

Manifest.csv は自身と SHA256SUMS.txt を除外する。SHA256SUMS.txt は自身を除外する。事後取得では両目録を含め全ファイルを照合する。

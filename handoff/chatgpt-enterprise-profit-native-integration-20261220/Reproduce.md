# 再現手順

固定依頼書5a2c967、最新先行95002c9、Claude利益形成ba794b10、Claude原本の固定先行79bda945および一次統計6d68061を取得する。完全な参照は `Data/Verified_Inputs.csv` と先行M21の依存台帳を参照。

1. 作業ルートに固定入力のGitリポジトリ `source`、実行用 `workspace`、この納品を展開した `delivery` を置く。最新WorkとClaudeの固定原本を `inputs/handoff` に展開し、両原本のSHA-256目録を確認する。
2. 資金循環統合納品の `Code/Prepare.sh` を先行手順どおり実行する。固定M21の `engine/rp024/storage/Fixed_Dependencies.csv` の全 source_commit を取得し、`Retrieve_Fixed.py` で抽出する。先行 `Prepare.sh` が指定する追加ツリーと manifest も展開する。作業ルートの `fiscal-source.git` は取得したリポジトリのGitオブジェクトを参照する。
3. `bash delivery/Code/Stage.sh source/handoff inputs/handoff/chatgpt-claude-property-income-native-integration-20261220 stages` で先行から企業利益ステージまで構成する。
4. `bash delivery/Code/Run.sh "$PWD" JOINT runs/JOINT`。CONTROL、PROFIT、DIV、TAX、WIDEも実行する。反復照合は JOINT を `runs/REPEAT` に再実行する。各出力パスは新規に用意する。
5. `python3 -B delivery/Code/Audit.py "$PWD"` で年次・累計比較、残差・照合を出力する。既存収束閾値は1e-8兆円、価格1e-12。Claude試験では固定原本の `test_bridge.py` と `check_vectors.py` を使用する。
6. 独立決済例は `SPE_FCE_ROOT`、`SPE_PROFIT_SNA`、`PYTHONPATH=stages/enterprise` を設定し `python3 -B delivery/Code/TestNative.py` を実行する。

Manifest.csv は自身と SHA256SUMS.txt を除外する。SHA256SUMS.txt は自身を除外する。納品保全は両目録を含む個別原本を比較する。

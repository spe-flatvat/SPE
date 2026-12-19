# 限定実行の再現

Python 3、pandas、NumPy、openpyxl、Gitを使用。固定コミットを取得済みのbareリポジトリ `../fiscal-source.git` と、納品ディレクトリの絶対パス `D` を用意する。既存の結果を上書きしないよう新規作業ディレクトリで実行。必要な固定納品は `Data/Fixed_Deliveries.csv` に記載し、M21の補助依存は固定M21の依存台帳を使用する。

```bash
bash "$D/Code/Prepare.sh" "$D"
PRIOR=handoff/chatgpt-native-agent-bidirectional-continuation-20261220/Results/ON
BASE=handoff/rp024-b12-12-integrated-full-series-20261219
export SPE_FCE_ROOT="$PWD/handoff/claude-fiscal-agent-funds-circulation-20261220"
export SPE_FISCAL_CASH=ON
bash "$D/Code/Run.sh" "$D/Code" integrated
python3 -B "$D/Code/VerifyRun.py" integrated
python3 -B "$D/Code/Summarize.py" integrated "$PRIOR" "$BASE" summaries
```

`SPE_FISCAL_CASH` を解除すると同じ主体ONの旧決済経路を選択する。M21 OFFは固定M21の既存ランナーで使用できる。 `Run.sh` の `--firm-test` は2027年の企業投資承認を45%減額する感度試験で、2028年で終了する。実行ステージ、キャッシュ、一時作業ツリーは納品に含めない。

Manifestは自身とSHA256SUMSを除外し、SHA256SUMSはManifestを含め自身を除外する。固定納品コミットからの事後照合は両目録自身も含める。

# 再現

固定依頼は `1436f44dc580c8c1c1fbc1ad660e5f393ff32d53`、Work は `d3805ddb3eca837392de310d5c6a5d552a6eadd4`、Claude は `3b4834bfd89ef4527e85537741b80e93009fd5c3`。

1. 固定版から先行Workの `Reproduce.md` に従って、既存M21依存、固定価格系列、bank_cb、候補A・ROW識別決済・S1を準備する。既存ステージを再利用する場合、先行ROW版へWorkの AgentYear・CashBridge パッチを別途適用し、現物と比較する。今回再利用したステージと依存Blobは Logs に照合記録を収録した。
2. `patch --fuzz=0 -p1 -d "$root/stages/bank_cb" < Code/AgentYear.patch` を実行し、`Code/{NativeHHAsset,hhasset}.py` を同ステージへコピーする。ステージと実行先は分け、既存生CSVを上書きしない。
3. 固定Claudeの `Code/tests_*.py` 13本と `python -B Tests/Test_NativeHHAsset.py` を実行する。
4. `bash Code/Run.sh "$root" OFF Code/Off.txt` と `bash Code/Run.sh "$root" ON Code/Representative.txt` を実行する。先行Workの再現生CSVを保持したルートを `fixed_runs`、先行Work納品ディレクトリを `fixed_delivery` として、下の代表検査を実施する。
5. 代表検査が通過した後、政策横断実行を行う。数値未収束のケースではランナーの終了コードが非ゼロになるため、各条件のログと最終確定年を個別に確認する。

```bash
python -B Code/Collect.py "$root/runs" "$fixed_runs" Results --representative
bash Code/Run.sh "$root" ON Code/Comparison_Cases.txt
python -B Code/Collect.py "$root/runs" "$fixed_runs" Results
python -B Code/Sensitivity.py Results/Annual.csv Results/Artificial_Demand_Sensitivity.csv
python -B Code/Summarize.py Results "$fixed_delivery/Results"
python -B Code/Stop_Comparison.py "$root/runs" "$fixed_runs" Results/Stop_Comparison.csv
```

`Code/Manifest.py` は納品ファイルのサイズとSHA-256を生成する。`Code/Verify_Custody.py` に新規空bareへ取得したGitディレクトリ、固定納品Commit、リポジトリ内納品パス、作業原本ディレクトリをこの順で渡す。

生CSVの比較対象は各ケース出力直下のCSV一式。OFFは先行WorkのSSQ、ON再実行は同じ条件の別実行先との完全一致を照合する。計算時は先行Workのモデル閾値を維持する。

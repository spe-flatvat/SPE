# 再現手順

固定依頼 7a63f1cd84ac282d16a09ce8866846dc62427ed9、Work aad5bb0c677e5d7d1c00450ae68fc547a7e73334、Claude 87e568c7c77ce87f8f3e25fc69461114f9359ef8。固定納品のSHA256SUMSを照合する。

既存のM21依存、企業資金計画まで適用済みの実行域と bank_cb を別の実行先に複製する。欠落がある場合は固定企業資金計画・先行財政納品の Reproduce.md と Prepare.sh を用いて既存依存を復元する。継続ステージに Code/Restore_Stage.sh を渡す。第1引数は企業資金計画まで適用済みの bank_cb、第2引数は固定依頼コミットの handoff。家計資産選択まで適用済みなら Code/NativeGov.patch と2モジュールのみを置く。使用ステージの原本照合には Logs/Stage_SHA256SUMS.txt を参照する。

PYTHONPATH にステージを指定し Code/Test_NativeCommonMarket.py を実行。先行Workの Code/Run.sh に実行ルート、ON、Code/OFF.txt を渡してOFFを起動する。共通市場ONでは SPE_COMMON_FINANCIAL_MARKET=ON を設定し Code/ON.txt を使用する。Fは同じスイッチで Code/F_Probe.txt を使用する。先行Workの家計資産選択は全ケースON。出力先の実行名は空にして起動する。

Code/Collect.py に新規runs、先行Work固定Results、納品先Resultsを渡す。保全は空bareを作り納品Commitを取得し、先行Work Code/Verify_Custody.py に bare、commit、納品リポジトリ内パス、納品ローカルパスを渡す。

納品の Stage/bank_cb は今回の実行に用いた完成ステージのPython・JSON個別原本。固定M21ランタイムを準備できる環境ではこのディレクトリを実行ルートの stages/bank_cb に複製し、差分の再適用を省く。Code/Restore_Stage.sh は段階ごとの差分を復元する場合に使用する。stageの依存となるM21キャッシュの対応は固定M21依存台帳を使う。作業中間物、キャッシュ、バックアップの .orig は不要。

実行ルートの Run.sh が欠けている場合は Code/Native_Launch.sh をその名前で配置する。今回の実行コマンドは以下。workは固定家計納品、rootは上の実行ルート、deliveryは当納品を指す。

```bash
bash "$work/Code/Run.sh" "$root" ON "$delivery/Code/OFF.txt"
SPE_COMMON_FINANCIAL_MARKET=ON bash "$work/Code/Run.sh" "$root" ON "$delivery/Code/ON.txt"
SPE_COMMON_FINANCIAL_MARKET=ON bash "$work/Code/Run.sh" "$root" ON "$delivery/Code/F_Probe.txt"
python -B "$delivery/Code/Collect_F.py" "$root/runs/CM_F" "$work/Results" "$delivery/Results"
```

# Engine v7 統合候補の再実行

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。Git、Bash、GNU patch が必要です。固定依存と並列実行用に数GBの空き領域を用意します。run.sh の第2引数は新規ディレクトリです。

```bash
git fetch --depth=1 origin 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
git worktree add --detach "$base" 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
(cd "$candidate" && sha256sum -c SHA256SUMS.txt)
bash "$candidate/run.sh" "$base/engine/m24_v1" "$runtime" 2
python "$candidate/code/Publish.py" "$runtime"
```

`candidate` はこのフォルダを取り出した作業複製です。最初に正式M24のランナーが固定依存437件を取得・照合し、候補差分を実行時ステージに適用します。6ケースは `config/Representative.txt` を参照。2026年度は固定起点、2027–2055年度は29実行期です。バッチの終了値、ドライバログ、末年を確認してください。Fの停止を含む場合、run.sh は非ゼロを返します。個別の結果と Batch.log を確認してから Publish.py を実行してください。

成長率は比率で指定します。例えば `SPE_CANDIDATE_GROWTH=0.005 bash …` は+0.5%の3政策を新しい実行領域で再計算します。この指定を使った出力は、固定6ケースを対象とする公開集計コマンドとは別に扱います。

## Claude独立検算

1. 配布コミットの `SHA256SUMS.txt` でコード、設定、期待値を照合し、別の作業領域で上記を実行します。
2. `Run_Status.csv` の終了値・末年を確認し、受理したケースごとに、再生成した年次の `Annual.csv` を `growth,policy,year` で照合します。固定結果の丸め前の値を使います。
3. 生CSVから別に名目GDP、実質GDP、家計発生主義可処分所得、実質企業投資、対外未収、信用の残高とフローを取り直し、2026年初期会計と2027〜2055年の会計・数量・資本・信用照合を検算します。実行時環境が同じ場合は `Raw_Index.csv` の個別サイズ・SHA-256も比較します。
4. Fで追加償還の照合停止が出た場合は、年、予定、実行、差額、元CSVまたは停止ログを記録します。 `SPE_F_REPAY_FUNDABLE=LEDGER` を使う場合は別研究条件として記録してください。
5. N3について輸出未収繰越、信用実行・期首延滞・貸倒および投資推移を確認します。政策順位は条件ごとに確認してください。自己検査の結果は `Checks.csv` にあります。

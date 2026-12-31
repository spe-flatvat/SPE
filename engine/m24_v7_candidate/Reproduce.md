# 代表6ケース再現・Claude独立検算

正式基底M24は 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 の engine/m24_v1。Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。実行先には新規の絶対パスを指定し、固定依存と並列用に数GBの空きを確保する。

```bash
(cd "$candidate" && if [[ -f SHA256SUMS.txt ]]; then sha256sum -c SHA256SUMS.txt; else sha256sum -c Main_Install_SHA256SUMS.txt; fi)
bash "$candidate/run.sh" "$m24" "$new_runtime" 2
PYTHONDONTWRITEBYTECODE=1 python "$candidate/code/Publish.py" "$new_runtime"
```

再生成は実行用複製に限定する。Publish.pyは候補時点の既存出力を再生成する。確定UIと実質所得列は本納品の公開用資材を参照する。

追加検査は python -B "$candidate/code/Check_Final.py" "$candidate" "$new_runtime"、HTMLと既存UIデータの検査は node "$candidate/code/Check_Comparison.cjs" "$candidate" で実行（確定UIのコピーを指定）。

候補の再実行は書込み可能な複製で実施する。基底のセットアップが437固定依存を照合。差分を順に適用し、Runtime_SHA256SUMS.txt で組立を照合する。2026年度がモデル起点、2027〜2055年度が29実行期。生CSVの参照はdata/Raw_Index.csv。再利用4ケースはe2a357dcb0527fd9b821ab1b39614cc86d5b2227、Fの再実行原本はファイル単位で旧研究固定版との実バイト同一性を確認する。同一の場合は旧研究固定版、差分がある場合は今回の原本保全コミットを参照する。取得元は索引のsource_commitとsource_pathを使用する。

独立検算では実行環境、ケース終了値、対象年次、年次集計の全キーをまず照合。名目GDP・発生主義名目家計可処分所得はKernel_ON_Annual、固定価格GDPはVolume_Measure_Annual、Fの追加償還・還付・源泉別繰延はF_Rebate_AnnualとF_Defer_Ledgerから独立集計する。Government_Marketで政府預金、Debt_Roll_AnnualとDebt_Roll_Entriesで実際の債務・相手方、Credit_Annualで信用制約を検算。Fで F_REPAY_MEMO_REALLOCATION_REQUIRED が生じたときは年、予定、確認期首資金、繰延台帳を保全し、ガード付き候補の不一致として報告する。公開年次と期待値はdata/Annual.csv、補助検査はdata/Checks.csvとdata/F_Checks.csv。照合結果は既存自己検査と区別する。

SHA256SUMS.txtは最終成果コミットの軽量・実行原本一式に対応。個別生CSVのSHA-256はRaw_Index.csvを使用する。

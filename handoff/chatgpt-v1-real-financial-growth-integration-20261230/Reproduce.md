# SPE 統合研究の再現

Python 3.12系、正式V1の依存版および既存ランナーを使用した。許容差は10⁻⁸。各作業領域の計算コード・入力・補助パッチの対応は config/Run_Map.csv に記録した。研究ランは正式ステージを複製して実行する。

| 入力 | 固定Commit |
| --- | --- |
| 正式V1 | `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` |
| 先行金融循環と市場計算 | `9a01b68999bcad9a0da7094c6552f47bdbe030d5` |
| Business研究開始点 | `246d551cc52ef11cb5b3108d70b392b00cdf1c94` |
| Plus研究依頼 | `a7e40e36dd1946aacb3e5a75d5e69e3b04c197d2` |
| Plus研究途中成果 | `b72111654ffdf5cc640922974423a26eb7259375` |

先行金融循環の固定版の Reproduce.md に従い、正式パッケージ `engine/m24_v1` のセットアップと `Prepare.sh` まで進める。前回完走版の年次表を再利用する。入力とソースのチェックを既存ランナーで行う。下記の `$here` は今回納品フォルダ、`$pkg` は正式パッケージ、`$inputs` は先行金融循環の入力、ランタイムの変数は互いに別の実行領域を指す。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for runtime in "$rc" "$timing" "$exact" "$fiscal" "$routed"; do
  python -B "$here/code/Continuation_Patch.py" "$runtime/stages/bank_cb"
done
for runtime in "$timing" "$exact"; do
  python -B "$here/code/FX_Timing_Patch.py" "$runtime/stages/bank_cb"
done
python -B "$here/code/FX_Restriction_Patch.py" "$exact/stages/bank_cb"
python -B "$here/code/Capital_Probe.py" "$growth/stages/bank_cb"
for runtime in "$growth" "$fiscal" "$routed"; do
  python -B "$here/code/Fiscal_Probe.py" "$runtime/stages/bank_cb"
done
python -B "$here/code/Income_Routing_Patch.py" "$routed/stages/bank_cb"

run_cases() { bash "$pkg/Run_Cases.sh" "$pkg/M22" "$1" "$here/config/$2" "$inputs" "$3"; }
run_cases "$rc" Jobs30.txt 3
run_cases "$rc" Jobs.txt 3
run_cases "$timing" Timing.txt 1
run_cases "$exact" Exact.txt 1
run_cases "$exact" Exact50.txt 1
run_cases "$growth" Plus_Resume_Jobs.txt 2
run_cases "$fiscal" Integrated_Fiscal_Jobs.txt 2
run_cases "$routed" Routed_Income_Jobs.txt 1
```

継続実行時は、終了ログと所定年までの原本がそろうケースを再利用し、実行リストの未完了行だけを取り出す。本作業ではBusinessの再開分を business と exact、Plus未完了分を growth、統合財政試験を integrated と routed の実行ルートに分けた。初回の統合財政20年ケースは既存の終点制約により停止した。終点2055年度で完走を確認する手順に修正した。

集計用入力CSVは config/Run_Map.csv の source と run を各実行先の `runs/` 配下の実パスへ解決し、`run_path` 列を追加する。対応するランナーのログは各実行ルートの `logs/` 配下。同年度まで受理・検証したケースのみ採録する。先行金融循環の Annual.csv とPlus固定納品フォルダを集計に渡す。

```bash
python -B "$here/code/Integrate.py" "$run_paths_csv" "$prior/Annual.csv" "$plus_fixed" "$here"
```

能力分解と金融循環の照合は source/Business_Reproduce.md に記載した Decompose.py と Summarize.py を使用する。回収原本と再開原本のシンボリックリンクをケース単位で集めて共通ルートを用意する。Capacity_Checks.csv・Capacity_Decomposition.csv・Financing_Trace.csv・Circulation_Checks.csv・Circulation_Period_Check.csv はその出力。Build_Integration_Report.py はこれらと統合集計から Report.md を作る。

Raw_Index.csv はファイル単位の実バイトサイズとSHA-256、元のルート名と相対位置を記載している。以前のPlus完走2件の生CSVはPlus固定版の Raw_Index.csv を参照する。先行完走CSVは実行領域と固定保全分を再利用した。全量保全は後続工程。

# 再現手順

代替環境：Python 3.13.18 / NumPy 2.5.3 / pandas 3.0.5 / SciPy 1.18.1。

1. 正式v7.0の実行コード（d8ccf8cd の `engine/m24_v7_candidate/Runtime/bank_cb`）を写し、`patch -d <写し> -p1 -i code/SPE_v7.0_to_M26j_integrated.patch`。
2. 実行：`bash code/batch.sh <統合版> <runs> <絶対パスの settings/jobs_p.txt> settings/jobs_wvt.txt`（基盤の実行器と入力は正式版のもの。batch.sh 内のパスは環境に合わせる）。
3. 原本の復元：`python3 -I code/restore_generations.py <git clone> <prior> r/DF_M05_SQ r/DF_ZERO_N3 w/DF_M05_SQ w/DF_M05_F w/DF_ZERO_N3 wvt/DF_M05_SQ`。診断用は `DIAG=1` を付けて別フォルダへ。
4. 比較データ：`python3 -I code/build_data.py <prior> <runs> <formal.js> <candidate.js> <Fixed_Population.csv> data <prior_diag>`。formal.js・candidate.js・Fixed_Population.csv は 3cdaa021 の固定納品にあります。
5. 対照の所在：`python3 -I code/control_references.py <git clone> data/Control_References.csv`。
6. 検査：`code/analyze.py`、`code/checks_strict.py <runs> <out> settings/jobs_p.txt`、`code/checks_m26e.py`、`code/price_identity.py <out> P_…=<run>|0.26|`、回帰は `code/regress.py <a> <b>`。
7. 設定表：`python3 -I code/settings_table.py <統合版> settings/jobs_off_int.txt settings/jobs_p.txt <out>`。

実行原本は `Raw_Index.csv`。`stored_path` があるものは本納品内、`ref_commit`・`ref_path` があるものは固定原本を参照します（同一内容は複写していません）。

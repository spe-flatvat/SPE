# 再現手順

固定依頼 15ad4555f1b2c37b63f2d5d1d9c118ebab9d97f7 と先行実行・成果 9a01b68999bcad9a0da7094c6552f47bdbe030d5 を使用する。先行Reproduce.mdの手順でキャッシュおよびランタイムを作り、先行のMarket_Patch.pyまで順に適用したステージを複製する。先行ケースを再計算する必要はない。

Python 3.12.16 と正式V1の依存バージョンを使用。シェル変数は絶対パス。common_work は先行統合固定 3ced21b989e3b4c4ef9696d0be7726ad540730d2、baseline は先行固定納品、previous は先行ステージの実行ルート、demo は固定人口入力CSV。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python -B "$out/code/Continuation_Patch.py" "$runtime/stages/bank_cb"
python -B "$out/code/Continuation_Patch.py" "$timing/stages/bank_cb"
python -B "$out/code/FX_Timing_Patch.py" "$timing/stages/bank_cb"
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$out/config/Jobs.txt" "$inputs" 3
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$runtime" "$out/config/Jobs30.txt" "$inputs" 3
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$timing" "$out/config/Timing.txt" "$inputs" 1
python -B "$out/code/Decompose.py" "$previous/runs" "$runtime/runs" "$demo" "$out" --timing "$timing/runs"
python -B "$out/code/Summarize.py" "$common_work" "$baseline" "$runtime" "$timing" "$out"
python -B "$out/code/Report.py" "$out"
```

人口入力は 9dcf953e949593e773bab906eb72577f0efec73e の handoff/chatgpt-common-macro-demography-labor-productivity-diagnostic-20261123/SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv。実行ステージでは先行Extend.pyが2056年度以降を延長する。報告用分解では同じ年齢別傾向を適用し、台帳上の労働量を使用する。30年ケースは2055年度、50年ケースと還流順序感度は2075年度まで。2026年度は固定基準年。

原本索引のrootは各実行領域の末尾名、pathはその配下の相対パス。GitHubの生原本全量保全は別工程。

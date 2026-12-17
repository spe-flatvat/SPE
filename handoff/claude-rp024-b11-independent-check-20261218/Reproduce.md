# 再現手順（B11 独立検算）

前提：Python 3（pandas, numpy, openpyxl）、UI検証のみ Playwright と Google Chrome（検証時は 153.0.8010.12）。ネットワークから raw.githubusercontent.com が到達可能であれば環境シムは不要です。

1. 固定ランナー再実行（対象フォルダ `handoff/rp024-b11-4-integrated-full-series-20261218/` を別作業域へ `git archive` で抽出し、**無改変**で `Run.py` を実行。2並列、約930秒）。
   - raw.githubusercontent.com が遮断される環境では、`Code/Env_populate_cache.py`（固定バイトキャッシュをローカル完全クローンから事前投入。Fetch.pyは無改変）と `Code/Env_curl_shim.sh`（PATHの`curl`として配置。`/usr/bin/git`固定）を使用。
   - 固定ランナーが再実行を省く再利用15系列（5ジョブ）は `Code/Rerun_Reused15.py`（固定Run.pyをimportして実行）。約320秒。
2. 検算一式：
   `sh Code/Run_All_Checks_B11.sh REPO WORK WORK2 OUT`
   - REPO＝全コミットを含む完全クローン、WORK＝手順1の主再実行、WORK2＝再利用15系列の再実行、OUT＝出力先。環境変数 `CACHE` に固定バイトキャッシュ。
   - 固定入力照合→part1〜8→再実行比較→固定Analyze/Integrate/UI再生成とバイト比較→実ブラウザ検証→`Merge_Checks_B11.py`の順（約150秒）。
3. 結果：`Results/Checks_B11_All.csv`（248件。PASS 208／INFO 40／FAIL 0／未検証 0）、`Checks_B11_All_summary.json`。再現側は `Checks_B11_rerun.csv`・`Checks_B11_regen.csv`（28件）、独立検算側はそれ以外（220件）。
4. 許容誤差：絶対1e-6＋相対1e-9（再現比較は1e-9/1e-12）。検算コードは固定の Run/Analyze/Integrate を import しない（`Rerun_Reused15.py` と `Regenerate_And_Compare_B11.py` は再現側で、固定コードを意図的に実行する）。
5. 保存確認：`SHA256SUMS.txt` は `Manifest.csv` を含み自身を含まない。`Manifest.csv` は自身とSHA256SUMS.txtを含まない。固定Commitを空のbareリポジトリへ `git fetch` し、全ファイルのSHA-256とサイズを比較。

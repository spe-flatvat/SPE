# 再現手順（B11 F1限定修正 独立検算）

前提：Python 3、git、tar、curl。固定B11-4の再現で作った固定バイトキャッシュと2つの固定作業木（pin `6ffd83bb…`、`235d6e78…`）を再利用できる。raw.githubusercontent.com が遮断される環境では `Code/Env_populate_cache.py`（Fetch.pyを無改変のまま、同一Commit:pathのバイトを完全クローンから投入）と `Code/Env_curl_shim.sh`（`curl` として配置、`/usr/bin/git` を絶対パスで呼ぶ）を使う。**並列は1。**

1. 固定入力の抽出：`git archive` で F1成果（`876c7e14…`）、B11-4（`3357cf16…`）、原因解析（`7d3ff905…`）、B10-5（`e841d10f…`）を別ディレクトリへ。
2. 固定ランナーの再実行（無改変）：
   `python3 -B F/Run_F1.py --engine ENGINE --cache CACHE --trees TREES --work WORK`（A/N3 の2方式を直列実行。約6.4分＋5.2分）。出力ディレクトリは新規・空。
3. 検算一式：`sh Code/Run_All_Checks_F1.sh REPO WORK OUT`（環境変数 `CACHE`。約10秒）。part1 保存・静的確認／part2 F1・F2・F3・前後再集計／part3 再現・非影響／part4 統合影響／part5 B10-5連続性／固定 `Compare.py` の無改変再実行とバイト比較／マージ。
4. 結果：`Results/Checks_F1_All.csv`（108件：PASS 96／INFO 12／FAIL 0／未検証 0）。再現側（`RP*`、`RG*`）10件、独立検算側98件。`Checks_F1_All_summary.json`。
5. 許容誤差：絶対1e-6＋相対1e-9（再現比較は文字列一致、非影響は1e-9/1e-12）。検算コードは固定の Run_F1／Compare／Analyze を import しない（`Regenerate_Compare_F1.py` は再現側で固定 `Compare.py` を意図的に実行する）。
6. 保存確認：`SHA256SUMS.txt` は `Manifest.csv` を含み自身を含まない。`Manifest.csv` は自身と `SHA256SUMS.txt` を含まない。固定Commitを空のbareリポジトリへ `git fetch` し、全ファイルのSHA-256とサイズを比較する。

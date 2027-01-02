# 再現手順

前提: M-26a の固定成果(Commit `1a89e7facf4f6cbb3e7a6d77c5b38fd7617788f2`)と同じ基準ステージ。

1. 基準ステージ: M24系の `build.sh` で構築し、`apply_divbracket.py` を適用(M-26a と同じ。実行環境側のパスを使うため、このフォルダだけでは完結しません)。
2. 研究スイッチ: `python3 code/apply_m26b.py <stage>`。差分は `code/Stage_Diff.patch`。
3. 設定: `settings/jobs_*.txt`(各行がケース名と環境変数)。生成は `code/jobs.py`。実行は `code/batch26b.sh <stage> <jobs>`(正式ステージを実行後に復元)。
4. 対照: `results/Base_Reference.csv` の固定原本を `X_<case>/` に配置します。再計算しません。
5. 分解と比較(`code/` で実行):
   - `python3 decompose_unid.py <fixed> <out.csv> <12ケース>`
   - `python3 unid_balance.py <fixed> <out.csv> <12ケース>`
   - `python3 check_links.py <runs> <out.csv> <接続ケース>`
   - `python3 compare.py <runs> <fixed> <outdir>` → `python3 write_comparison.py <outdir> Comparison.md`
6. 原本: `Raw_Index.csv` が各実行の全CSVを列挙します。`ref_commit` がある行は固定原本と同一バイト、それ以外は `raw/` にあります。

`code/shares.py` は構成比を固定原本から読み直して確認するためのもので、パスは実行環境のものです。`M26B.py` の定数は同じ値です。

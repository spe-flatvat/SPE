# 再現手順（静的分析のみ。モデルは実行しない）

前提：Python 3（3.13で実施）、pandas、numpy、Git。ネットワークは `git fetch` のみ使用。

1. 固定B12-12納品（Commit `2812582f56f0e9e2cf564cf3c00732934c14c6db`）の `handoff/rp024-b12-12-integrated-full-series-20261219/` を取得して展開する（空bareに `git fetch --no-tags https://github.com/spe-flatvat/SPE 2812582f56f0e9e2cf564cf3c00732934c14c6db` 後、`git archive` 等）。raw.githubusercontent.com は使わない。
2. 入力の同一性：`python3 -I -B Code/Check_Inputs.py <展開先> <Gitリポジトリ> 2812582f56f0e9e2cf564cf3c00732934c14c6db Logs/Input_Identity.csv`（11ファイルのGit blob・固定Manifest照合。出力 True を確認）。
3. 定量分析：`python3 -I -B Code/Analyze_Curves.py <展開先> Results`（19 CSV。`Results/Static_Checks.csv` に45件のPASS）。
4. コード根拠の行抽出：`python3 -I -B Code/Extract_Evidence.py <固定コミットのキャッシュ> <6ffd83bb…のhandoff> Logs/Code_Evidence.txt`。キャッシュは M21-3 の取得手順（`engine/rp024/storage/Code/Retrieve_Fixed.py`）で作る固定コミット群。参照した原本は `Logs/Code_Evidence.txt` 見出しのパスと sha256 を参照。
5. 対応表 `SQ_Policy_Implementation_Map.csv` と `Policy_Transmission_Map.md`、`Report.md` は上記の結果と固定原本の読解に基づく手作成物。数値は `Results/` に再現できる。

出力は丸め誤差以外で一致する（許容差：恒等式 相対1e-9／絶対1e-6、事前宣言）。

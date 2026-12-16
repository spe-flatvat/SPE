# 再現手順（RP-024 B10統合成果 独立検算）

固定Commit：依頼 `dd76ec4c…`、対象 `e841d10f4fe7cec66b3bd996be29101a9c3ab445`。固定ランナーは改変しない。

1. 全ブランチ・タグを含むクローンを作る（固定ランナーがB10-4等のピン留めCommitをblobで参照するため必須）：
   `git clone https://github.com/spe-flatvat/spe.git repo && cd repo && git fetch origin '+refs/heads/*:refs/remotes/origin/*' --tags`
   （最初の試行は、ピン留めCommit `78572e96…` がクローンに無く全9実行がrc=1で失敗した。上記fetchで解消し、最初からやり直した。）
2. 固定フォルダを展開（`git archive <commit> <path> | tar -x`）。対象は `e841d10f…` の `handoff/rp024-b10-5-integrated-full-series-20261216` ほか。コミットとパスは `Code/Run_All_Checks.sh` 冒頭に記載。
3. 固定ランナーの再実行（`Code/Rerun_Fixed_Runners.sh`。パスは作業環境固定なので書き換えて使う）：
   - B10-4代表9系列：`python3 -B <B10-4>/Run.py --repo . --scratch <W>/cache --out <W>/representative/{OFF,ON} --mode {OFF,ON}`
   - B10-5：`python3 -B <B10-5>/Run.py --repo . --scratch <W>/cache --path {A_NEGATIVE_M05,C_NEGATIVE_M05,C_BASE_1PCT} --mode {OFF,ON} --out <W>/runs/<path>_<mode>`
   - F VAT_OFF：同上に `--mode OFF --vat-off`
   - 2コアで2系統並列。所要時間は `Logs/Rerun/times.log`（並列のため単独実行より長い）。全てrc=0。
   - その後、固定の `Build.py`、`Extras.py`、`UI.py` を実行して再生成し、固定版とバイト比較（`Results/Regeneration_Byte_Comparison.csv`）。
4. 独立検算：`sh Code/Run_All_Checks.sh <repo> <W> <OUT>`。パート1〜7、ブラウザ検証（Playwright＋`/usr/bin/google-chrome`が必要）、再実行比較、結果統合（`Merge_Checks.py`）を実行し、`Results/Checks_B10_All.csv` を出力。
5. 許容誤差：絶対1e-6＋相対1e-9（固定出力との同一性は絶対1e-9）。実行前に宣言し、変更していない。
6. 最終結果：639項目、PASS 588／INFO 51／FAIL 0／未検証 0。

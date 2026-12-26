# M24ae 再現手順

1. 固定納品 M24ad（`e3745d54406758f0d7a4fb4966557a7ef10dc1e7`）と同じ実行系・段階（Overlayを含む）を用意する。
2. `Overlay/AgentYear.py` を段階の `AgentYear.py` に置く（差分は `Code/Diff.patch`）。
3. `Config/Jobs.txt` の各行（TAG 施策 環境変数…）を `Code/seqae.sh <jobsの絶対パス> 2` で実行する。パスはこの実行環境のもの（`/home/claude/...`）なので、環境に合わせて読み替える。
4. 固定 `9dcf953e949593e773bab906eb72577f0efec73e` の `SQ_Age_Sex_Employment_Cells_2026_2055.csv` を `cells.csv`、`SQ_Annual_Population_Labor_A_Core_GDP_2026_2055.csv` を `demo.csv` として同じフォルダーに置く。
5. `python3 -I -B Code/analyze.py <runs> <そのフォルダー> <out>`、続けて `python3 -I -B Code/checks.py <runs> <jobs> <out> <out>/Results/Guard_SQ_Execution_Tail.log`。`<jobs>` には M24ae の `first.txt`／`rest.txt`（`Config/Jobs.txt` を2本目までと残りに分けたもの）を置き、OFF回帰の比較相手として M24ad の `X_AD_SQ`／`X_AD_SF`／`X_AD_SN` が必要。

生CSVは容量のため格納していない。実行ごとのファイル別SHA-256とサイズは `Results/Raw_Run_Hashes.csv`。

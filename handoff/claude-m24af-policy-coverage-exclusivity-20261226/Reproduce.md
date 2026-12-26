# 再現手順

前提：M24ae までの実行環境（stage `run-x/stages/bank_cb`、`runcase.sh`、Run.sh）。ソースコードの変更はない。
1. `Config/Common_Base_Input_IO2020_M24e.csv` を配置し、`Config/Jobs.txt` 内のパス（/home/claude/m24af/input/）を合わせる。
2. `bash Code/seqaf.sh <jobs絶対パス> 2`（1本約80–100秒）。job行は `TAG POLICY ENV=VAL ... [TAXCOL=BOTH|HALF]`。
3. 基準 AE_SQV／AE_SFV／AE_SNV は M24ae の Jobs で再生成できる。
4. `python3 -I -B Code/analyze.py <runs> <out>`。
生CSVは格納せず、`Results/Raw_Run_Hashes.csv`（バイト数・SHA-256）で照合する。排他試験の実行ディレクトリは結果記録後に削除した。

# 再現手順

環境：代償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）ではなく、固定成果とのバイト一致は主張しません。

1. M24r納品（30dae1e3）までのOverlayを適用した実行段（stages/bank_cb）に、`Overlay/` の AgentYear.py・CashBridge.py・NativeSSBasis.py を置く。
2. `Config/Jobs.txt`（24本）を `Code/seq24s.sh <Jobsの絶対パス> 2` で実行。作業パスは本環境のもの（/home/claude/m22w）なので、別環境では読み替える。
3. 納品ルートで実行（いずれも `python3 -I -B`）：
   - `Code/bridge.py <SS_Scheme_Evidence_Cells.csv> <Source_Bridge.csv> Data`
   - `Code/analyze.py <RUNS>`
   - `Code/checks.py <RUNS> <stages/bank_cb> <sq-fiscal-completionのフォルダ> <claude-fiscal-agent-funds-circulation-20261220>`
   - `Code/raw_hashes.py <RUNS> Data/Raw_CSV_Hashes_M24s.csv`
4. 再利用した固定結果：PBX*（全OFF）、HPD*（年金国内債券引出し）、SBL*（同＋M24r給付制度別配分）。生CSVのハッシュは Raw_CSV_Hashes_M24s.csv。

失敗の記録：代表試走の初回から3本は、実行時の作業木に参照CSVがなく停止しました（`Logs/Trial_Failure_Exec.log`）。定数化して出典を記載し、検査 K1 で出典値との一致を確認しています。

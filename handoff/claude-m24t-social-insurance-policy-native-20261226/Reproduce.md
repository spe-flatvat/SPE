# 再現手順

環境：代償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）ではなく、固定成果とのバイト一致は主張しません。

1. M24s納品（eac82f49）までのOverlayを適用した実行段（stages/bank_cb）に、`Overlay/` の NativeSSPolicy.py・AgentYear.py・NativeSSBasis.py・NativeSSFinance.py を置く（差分は *.diff）。
2. `Config/Jobs.txt`（28本）を `Code/seq24t.sh <Jobsの絶対パス> 2` で実行。作業パスは本環境のもの（/home/claude/m22w）なので、別環境では読み替える。
3. 納品ルートで実行（いずれも `python3 -I -B`）：
   - `Code/analyze.py <RUNS>`
   - `Code/checks.py <RUNS> <stages/bank_cb> <chatgpt-sq-fiscal-completion-20261126> <claude-fiscal-agent-funds-circulation-20261220>`
   - `Code/curves.py`
   - `Code/raw_hashes.py <RUNS> Data/Raw_CSV_Hashes_M24t.csv`
4. 再利用した固定結果：PBX*（全OFF）、SI*（M24s統合）、SR*（M24s感応度R）。生CSVは格納せず、ハッシュだけを記録。

失敗の記録：`Logs/Expectations.md` の追記と `Logs/Trial_Failure_Exec.log`。

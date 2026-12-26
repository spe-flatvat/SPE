# 再現手順

環境：代償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）ではありません。

1. M24t納品（a5cb11e3）までのOverlayを適用した実行段（stages/bank_cb）に、`Overlay/` の NativeSSBurden.py・AgentYear.py・NativeSSFinance.py・NativeSSPolicy.py を置く（差分は *.diff）。
2. `Config/Jobs.txt`（41本）を `Code/seq24u.sh <Jobsの絶対パス> 2` で実行。作業パスは本環境のもの（/home/claude/m22w）なので、別環境では読み替える。
3. 納品ルートで実行（いずれも `python3 -I -B`）：
   - `Code/analyze.py <RUNS>`
   - `Code/checks.py <RUNS> <stages/bank_cb> <chatgpt-sq-fiscal-completion-20261126> <claude-fiscal-agent-funds-circulation-20261220>`
   - `Code/curves.py`
   - `Code/raw_hashes.py <RUNS> Data/Raw_CSV_Hashes_M24u.csv`
4. 再利用した固定結果：TSQ・TSF・TSN・TAT4F・TAT3F・TN7N（M24t）、PBX*（全OFF）。生CSVは格納せず、ハッシュだけを記録。

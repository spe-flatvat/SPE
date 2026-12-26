# 再現手順

環境：代償環境（Python 3.13.18 / numpy 2.5.3 / pandas 3.0.5）。固定Work環境（3.12.16）ではありません。固定原本とのバイト一致は主張しません。

1. M24u納品（0c95667e）の実行段（stages/bank_cb）に、`Overlay/` の AgentYear.py・NativeROW.py・NativeSSBurden.py・NativeSSBasis.py を置く（差分は *.diff）。
2. `Config/Jobs.txt`（56本）を `Code/seq24v.sh <Jobsの絶対パス> 2` で実行する。作業パスは本環境のもの（/home/claude/m22w）なので、別環境では読み替える。原因追跡の追加2本（`Config/Jobs_Diagnostic.txt`）も同じ方法。
3. 納品ルートで実行する（いずれも `python3 -I -B`）：
   - `Code/analyze.py <RUNS>`
   - `Code/checks.py <RUNS> <stages/bank_cb> <chatgpt-sq-fiscal-completion-20261126> <claude-fiscal-agent-funds-circulation-20261220>`
   - `Code/build_ui.py <リポジトリのルート>`（analyze.py の後。以前の納品の累積CSVも読む）
   - `Code/ui_check.js`（`node`。Playwright と Chrome が必要）
   - `Code/raw_hashes.py <RUNS> Data/Raw_CSV_Hashes_M24v.csv`
4. 再利用した固定結果：TAT3F・TAT4F（軽減率の照合、M24t）、URPQ・WRPF・WRPN・TSQ・TSF・ROQ（回帰と現行順の対照、M24u）。生CSVは格納せず、ハッシュだけを記録する。

## スイッチ（すべて既定OFF・未採用）

| 変数 | 値 | 内容 |
|---|---|---|
| SPE_ROW_OLD_ALLOC | PRO_RATA | 海外の旧債権の支払を、同じ発生年の中で残高比に按分（古い年が先は不変） |
| SPE_SS_INKIND_ID | REL / GRW | 未識別の現物給付13.8兆円。REL=区分と窓口負担の対象額のみ、GRW=医療・介護の伸びも適用 |
| SPE_SS_PENSION_REVISION | CASH / ACCR | 年金・その他の上乗せ保険料（診断）。SPE_SS_PREMIUM_REVISION と併用 |

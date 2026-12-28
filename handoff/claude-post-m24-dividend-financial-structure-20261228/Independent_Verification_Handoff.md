# Business Work 向け独立検算引継ぎ

自己検査は独立検算ではありません。固定コミットは納品時の通知と `Post_Fetch_Verification.md` を参照してください。

## 最小再現（推奨順）

| # | 目的 | ジョブ行（`Config/`） | 期待 |
|---|---|---|---|
| 1 | OFF回帰 | M24at `Config/Jobs.txt` の GM_CP_P_SQ を `Runtime/bank_cb` で実行 | M24at原本と106 CSV一致（同一環境の場合） |
| 2 | N3の配当仮定 | `Jobs_Stage3.txt`／`Jobs_Stage1.txt` の C3_GM_CP_P_N3、`Jobs_Stage4_floor.txt` の C3NF_GM_CP_P_N3 | 2055実質GDP 420.7／398.4 |
| 3 | 流動性定義 | `Jobs_Stage1.txt` の C3_GM_CP_P_SQ、`Jobs_Stage2.txt` の C3P／C3R_GM_CP_P_SQ | 430.0／428.9／405.9 |
| 4 | 反復超過 | `Jobs_Stage3.txt` の C3_GM_NA_P_SQ | C13Y 17,131（Claude環境） |

実行：`Code/run_batch.sh PKG ROOT M24AT_DELIVERY OUT JOBS`。
PKG は `handoff/chatgpt-m22-integrated-runtime-20261224`、ROOT はその `Setup.sh` の出力で `stages/bank_cb` を本納品の `Runtime/bank_cb` に置換したものです。`run_batch.sh` はケースごとに commit と push を行うので、検算側では `Code/persist.sh` を無効にしてください。

## 重点確認

1. `NativePayPolicy.lintner_plan`：前年値のみ使用、支払可能額の定義、2027年の据置き。
2. `Enterprise.accrue`：超過配当の受取人配分と、減少時の非対称（清算勘定の未割当が先に吸収）。
3. `fin_credit.py`：国債を流動資産に加える箇所。配当制限と中銀貸付以外に同じ式を使う箇所の漏れ。
4. `NativeChoice.py`：C3P（政府は旧基準）、C3R（金利リスク上限）の実装。
5. `Evidence_Ledger.md` の目標性向0.60の算式と、各資料の読取り。
6. C13Yの超過が結果に与える影響（許容差は緩和していません）。

## 再利用原本

`Reuse_Register.csv`（パス・固定コミット・サイズ・SHA-256）。

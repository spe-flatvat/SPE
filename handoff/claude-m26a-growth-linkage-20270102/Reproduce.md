# M-26a 再現手順

## 依存関係

- 固定基準：M-25最終DF（`b37a1c501dbd2e2af0c27acedc6cfda52ad08c50`）＋解法修正（`2d99a77534f311f0a64f007415d6da88bebdd168`、`SPE_M25F_DIVBRACKET=1`）。
- 依頼書：`b40ed289f2c037e536e8037c2178223273705117`。
- 実行環境：Python 3.13.18、NumPy 2.5.3、pandas 3.0.5、SciPy 1.18.1。正式環境（Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0）では未実行。

## 手順

1. 上の固定Commitの`code/`と`settings/`から基準stageを組み立てる（M-25fの`Reproduce.md`と同じ。DF版のbuildの後、`apply_divbracket.py`を当てる）。
2. `python3 -I -B code/apply_m26a.py <stage>` で研究フックを追加する（`code/M26A.py`を同じ場所に置く）。全スイッチ未設定なら基準と同じ。差分は`code/Stage_Diff.patch`。
3. `settings/`のジョブファイルを固定ランナーで実行する。`code/batch26.sh`は今回の作業環境用で、絶対パスは環境に合わせて直す。
4. 集計：
   - `decompose.py <runs> <out.csv>`（拡張ゼロの分解）
   - `analyze.py`（M-25fの既存スクリプト、基準と候補の検査）
   - `shocks.py <診断runs> <基準> <out>`
   - `compare.py <runs> <基準> <out>`、`write_comparison.py <out> Comparison.md`
   - `checks_all.py <正式code> <runs> <out.csv>`（既存Checks.collectの15項目）
   - `offcmp.py <runs> <基準> 実行名=ケース名 …`（バイト照合）

## 実行名

| 接頭辞 | 内容 | 格納 |
|---|---|---|
| AL | TARGET_ALPHA 12ケース | raw |
| S_GOVP / GOVM / ORD / TFP / EXPD / INC / CRB / OWNB / OWNBCRB / OWNI / TRF | 単独ショック26件 | raw |
| OFF6 / OFF7 / OFF8 | OFF回帰（基準と一致） | 原本参照のみ |
| AL7、S_OWNB2 | 最終コードでの再実行（一致） | 格納なし |
| S_CRH、S_OWNBCR0 | 入れ方が不完全な初回の信用試験（無効） | 格納なし |
| S_OWN0 | OWNIの初回実行（OWNIと一致） | 格納なし |

AL・OFF6と最初のショックは、後で`OWNCASH`・`CREDIT`の入口を直す前のコードで実行した。直した部分は未設定時と`TARGET_ALPHA`に影響しない（AL7とOFF8のバイト一致で確認）。

## 原本

基準12ケースの生CSVは複製せず、`results/Base_Reference.csv`の固定Commit・パス・SHA256を参照する。`Raw_Index.csv`の`stored_path`が空でない行はこの納品内、それ以外は`ref_commit`と`ref_path`。同一内容は1回だけ格納した。

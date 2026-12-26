# M24y 再現手順

1. 基準はM24x固定納品 `75acd0bd39e220a1a725ad477385090d467da234` の実行段（銀行・日銀段）。
2. `Overlay/` の4ファイルをその段へ上書きする。変更点は `Code/Diff.patch`。新しい切替はすべて既定OFF。
3. `Config/Jobs.txt`（1行＝ TAG 政策 環境変数）を `Code/seq24y.sh <jobsの絶対パス> 2` で実行する。ランナー内のパスは本実行環境のもの。
4. 納品ディレクトリ直下で、順に実行する。

       python3 -I -B Code/analyze.py <runs>
       python3 -I -B Code/checks.py <runs>
       python3 -I -B Code/raw_hashes.py <runs> <出力CSV>

切替（いずれも政策条件を持たない）

| 切替 | 内容 |
|---|---|
| `SPE_BANK_CFC=NET` | 銀行自己資本の留保から固定資本減耗を控除 |
| `SPE_BANK_BOOK=BANK_ONLY` | 資本枠の資産から日銀・保険の国債を除き、買取った年金資産を加える |
| `SPE_BANK_RECV=EXCLUDE` | 現金の入らない収益を自己資本から除く（評価の下限。感度） |
| `SPE_BANK_REFI=VIABLE` | 返済能力のある場合に延滞元本を借換（現金移動なし。感度） |
| `SPE_BANK_PARTIAL=MAINTENANCE` | 当年返済元本と維持投資需要の小さい方まで再借入を認める（感度） |

- `Config/Cases.csv`：比較ケース。role＝baseline／m24y_contrast／reused_sensitivity（M24w・M24xの既存出力）。
- 回帰：`YRG2`↔`TRQ2`、`XRGY`↔`X0Q`、`Y0QR`↔`Y0Q`。
- 実行環境は補償環境（Python 3.13.18／numpy 2.5.3／pandas 3.0.5）。固定Work環境3.12.16との一致は主張しない。
- 生の実行CSVは格納しない。ハッシュは `Results/Raw_Run_Hashes.csv`。

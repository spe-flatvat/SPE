# 再現手順（B3独立検算）

前提：Python 3標準＋Playwright（実ブラウザ確認のみ）、Git、対象リポジトリのclone（固定Commitを全て含むもの）。以下のパスは例。

1. 固定対象の取得：`git archive a2a1e5956041482a1c015b6623b063c78bd98061 handoff/rp024-b3-integration-20261215 | tar -x -C /work/t`
2. 独立数値検算：`python3 -I Code/Check_B3.py /work/t/handoff/rp024-b3-integration-20261215 /path/to/SPE /work/out`
   → Check_B3.json／Check_B3_Summary.csv／Cumulative_Crisis_Difference_Recomputed.csv／A_Condition_Facility_Note.json（B3のRun.py/Build.pyは読み込まない。依存はgit cat-fileで固定Commitから読む）
3. ネイティブ再実行（B3のRun.pyを無改変で使用。Code/Rerun_Run_UNMODIFIED_copy.py は固定原本と同一）：`Code/Rerun_Commands.sh` 参照。モデルごとに
   `python3 -B Run.py --repo /path/to/SPE --scratch /work/scr --out /work/raw/<MODEL> --model <BASE|FACILITY|FEEDBACK>`
   （所要：BASE約1.6分、FACILITY約5.4分、FEEDBACK約4.4分、2コア）
4. 比較：`python3 -I Code/Compare_Rerun.py /work/t/handoff/rp024-b3-integration-20261215 /work/raw /work/out`（許容：絶対1e-6＋相対1e-9）
5. UI：`python3 -I Code/Browser_Check_B3.py /work/t/handoff/rp024-b3-integration-20261215 /work/ui`（Chromeのパスはコード中の `/usr/bin/google-chrome`。実環境に合わせて変更）
6. 保全照合：Manifest.csv／SHA256SUMS.txt を固定Commitの実バイトと突き合わせる。

`Rerun_Raw/` は私の再実行で得た生の年次出力（比較に用いた原本）。再実行はB3と同一ランナーのため独立実装ではない。

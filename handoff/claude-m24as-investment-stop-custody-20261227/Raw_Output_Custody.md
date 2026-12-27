# M24ar 生出力の保全（M24as）

## 原本の状況

- **M24arの生出力原本は残っていない。**
- M24arの実行スクリプト `Repro_Code/run_batch.sh` は、1本ごとに集計と検査をした直後に実行ディレクトリを削除する作りだった。作業用の一時領域もその後に消えている。
- 残っていたのは、削減した表と検査結果（作業環境内、約5.5MB）と、`Results/Raw_Run_Hashes.csv` の全ファイルのハッシュである。
- M24ar報告書の「格納していない」という記述は、削除済みであることを伝えていなかった。同報告書の「約0.9GB」も誤りで、記録された合計は約603MB（8,467ファイル）である。

## 再生成（原本の回収ではない）

- コードと入力：M24ar固定納品 `f3bdfe37b500424b39c769cb84410a768531dd45` の `Runtime/bank_cb`・`Config`、固定パッケージ `9a96881749a195dc739e938c9da17b8ba026c015`。
- 手順：`Code/regen.sh`、照合は `Code/verify_one.py`。コード、政策値、許容差は変えていない。
- 照合：完走80本の8,467ファイルすべてで、サイズと SHA-256 が M24ar の記録と一致した（`Raw_Custody_Ledger.csv`）。
- 途中でメモリ不足により再生成が一度停止し、影響した実行はやり直した。
- STOPの GM_PZ_PS4_N3 は対象外（M24arのハッシュ一覧に含まれない）。停止時のログは M24ar の `Logs` にある。
- 診断実行の生出力は格納していない（表は `Data`、切替は `Diagnostics/Diagnostic_Switches.diff`）。

## 保存先

- リポジトリ `spe-flatvat/SPE`、ブランチ `work/claude-handoff`。
- `handoff/claude-m24as-investment-stop-custody-20261227/Raw/<実行名>/<ファイル名>.csv`。個別ファイルのままで、ZIPはない。
- ブランチは書換え可能なので、固定Commitの SHA で参照する（タグは作成していない）。

## 独立検算側の取得手順

約600MBを取得する。`<固定SHA>` は納品報告の Commit。

```bash
git clone --filter=blob:none --no-checkout https://github.com/spe-flatvat/SPE.git spe && cd spe
git sparse-checkout set handoff/claude-m24as-investment-stop-custody-20261227
git checkout <固定SHA>
cd handoff/claude-m24as-investment-stop-custody-20261227
sha256sum -c SHA256SUMS | grep -v ': OK$'     # 出力がなければ全件一致
```

特定の実行だけなら、`git sparse-checkout set …/Raw/GM_PZ_P_N3` のように指定する。

## CUSTODY の範囲

CUSTODY PASS とするのは、固定Commitから取り直して実バイトが一致したファイルに限る。結果は納品報告に記す。M24arの199件の格納物とは別の保全である。

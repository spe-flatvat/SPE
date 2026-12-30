# 再現手順

## 環境

Python 3.13.18、2コア。`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1`。
反復評価の回数と浮動小数点の端の挙動は環境で変わります。

## 固定参照

- 正式コード: main `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1` の `engine/m24_v1`
- Workの統合ステージ: `3ced21b989e3b4c4ef9696d0be7726ad540730d2` の `handoff/chatgpt-v1-common-circulation-integration-20261229/`
- 最新Workの接続コード: `6425ecb88671aad50f273a4cdfcbd05e7c72ce49`（`Connect.py`、`Connect_Household.py` を `code/` に同梱）

## ステージの作り方

1. Workの手順で統合ステージを作る（前回納品 `handoff/claude-v1-credit-recovery-research-20261230/Reproduce.md` の手順1）。
2. その複製に、順に適用する。

        python3 -I -B code/Recovery_Patch.py   <stage>/stages/bank_cb
        python3 -I -B code/Connect.py           <stage>/stages/bank_cb
        python3 -I -B code/Connect_Household.py <stage>/stages/bank_cb

   ここまでが最新SAFE（s0）です。この手順で作り直したコードは、実行に使ったs0と一致しました。
3. 今回版は、続けて `python3 -I -B code/Closure_Patch.py <stage>/stages/bank_cb`。作り直したコードはs7と一致しました。
   s6との違いは `CashBridge.py` の家計利回り反応（既定オフ、s6の本では不使用）だけです。

途中段階のコードは、s0との差分を `code/stage_diffs/s<番号>.patch` に保存しています。`<stage>/stages` で `patch -p0 < s<番号>.patch`。

| ステージ | 内容 | 設定ファイル |
|---|---|---|
| s0 | 最新SAFE | `s0_safe.txt` |
| s1 | 融資審査だけ国債を算入 | `s1_h.txt` |
| s2 | ＋金利、輸入の外貨決済、金利リスク | `s2_mainb.txt`、`s2_sensb.txt`（`*_failed` は初版の失敗分） |
| s3 | ＋配当の制限条項 | `s3_cov.txt` |
| s4 | GOVRATE診断（表示を追加しただけで検査は同じ） | `s4_g.txt` |
| s5 | 銀行増資の初版（N3が失敗） | `s6_bi.txt` と同じ設定 |
| s6 | 今回版、30年、金利感度 | `s6_bi.txt`、`s6_y30.txt`、`s6_extra*.txt` |
| s7 | 上限5年＋2%＋家計反応 | `s7_y.txt` |

## 実行

ステージのルートを作業ディレクトリにします。

    bash <pkg>/Run_Cases.sh <pkg>/M22 <stageの絶対パス> jobs/<設定>.txt <inputs> 2

`<pkg>` は正式コードの `engine/m24_v1`。`<inputs>` は前回納品と同じ拡張入力（2075年まで）です。同じタグの実行ディレクトリがあると拒否されます。

## 集計と検査

- `code/build2.py` と `code/page2.html`: `data/` と `Comparison.html` を作ります。先頭の作業パスは置き換えてください。
- `code/verify_all.py <実行ディレクトリ...>`: 恒等式と受理残差の検査（`data/Verification.csv`）。Workの `Results.py` を使います。

## 生出力

生CSVの本体は納品していません。`Raw_Index.csv` にパス、サイズ、SHA-256を記録しました（失敗した本の出力を含みます）。
原本は今回の作業環境にだけあり、保持期間（最長30日程度）を過ぎると失われます。回収が必要な場合は早めに指示してください。失われた場合は上の手順で再生成します。

# 再現手順（研究専用の新しい作業領域で実行）

正式V1の固定コミットは 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1。今回の実行環境は Python 3.13。

## 1. 計算ステージの作り方

次の順で当てる。`D` は本フォルダ、`S` は `<root>/stages/bank_cb`。

### 経路A：Business Workの納品物から組む

正式V1の研究複製を作る（engine/m24_v1 の `run.sh setup`。Python 3.12.16を要求する。3.13では同スクリプトの版確認より後の行を手で実行した）。続けて：

```bash
W=<work/chatgpt-handoff ddfedbf4 の handoff/chatgpt-v1-demand-investment-calibration-20261231>
patch --batch --forward -d "$S" -p1 < "$W/code/Work_Stage.patch"
python3 -I -B "$W/code/Structural_Patch.py" "$S"
cp "$W/code/InvestmentResponse.py" "$S/"
python3 -I -B "$W/code/Investment_Patch.py" "$S"
python3 -I -B "$D/code/Growth_Patch.py" "$S"
python3 -I -B "$D/code/Wage_Patch.py" "$S"
```

この経路で作ったステージは、当方の修正後ステージとフォルダ全体が一致した。

### 経路B：Claude前回版から組む

前回版（d47e0edbc5d2e85ae29d96f9c313032442d0ba11）の構造改善ステージの複製に、`code/InvestmentResponse.py` を置き、`Investment_Patch.py`、`Growth_Patch.py`、`Wage_Patch.py` の順で当てる。

`InvestmentResponse.py` と `Investment_Patch.py` は Business Work の実装（a776e5061426e73a40b69e9bb31507d6ff0fff72）の写しで、変更していない。

## 2. 実行

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
bash "$pkg/Run_Cases.sh" "$pkg/M22" "$root" "$D/config/st__main.txt" <inputs> 2
```

- `pkg` は固定版の engine/m24_v1。
- `inputs` は共通ベース入力と、2075年度まで延ばした輸出入力（前回研究と同じ）。2055年度以降の輸出注文は据え置きの研究入力で、予測ではない。
- 設定ファイル名の接頭辞はステージを示す。`st__` は本体と感度、`st2__` は信用診断を直したステージ、`st_w__` は賃金感度、`st_slack__` は `Slack_Patch.py` を当てた別複製。
- `st__credit.txt` のC系と `st__shock.txt` のK系は、直す前のステージで走らせたもので使わない。同じ行を `st2__diag2.txt` で実行した。`C_LOCKDBL` と `X_WEALTH` は効かない設定。
- 各ケースの終了コードと最終年は `logs/` で確認する。`Run_Cases.sh` 自体の終了コードだけでは判定しない。

## 3. 集計とHTML

`code/analyze.py` が `data/` の表を、`code/build.py` と `code/page.html` が `Comparison.html` を作る。両スクリプトは当方の作業パス（`/home/claude/h8`）を前提にしているので、先頭の `H`、`H6`、`H5` を書き換える。旧V1・Work前回の系列は前回までの固定集計を読む。

## 4. スイッチ一覧（未設定なら数値は変わらない）

| 変数 | 用途 |
|---|---|
| `SPE_DEMAND_INVESTMENT_WEIGHT` | 受注の投資反映（今回版0.5） |
| `SPE_IMPORT_ELAST` | 輸入の価格反応（今回版0.5） |
| `SPE_WAGE_PRODUCTIVITY_ELAST` | 賃金の生産性連動（研究感度） |
| `SPE_DIAG_GOV_SCALE`・`SPE_DIAG_EXPORT_SCALE`=CAPACITY | 原因診断 |
| `SPE_DIAG_CREDIT`=OFF | 新規の企業信用を停止（診断） |
| `SPE_DIAG_LIQUIDITY`=LOCKED | 企業の預金を使えなくする（診断） |
| `SPE_DIAG_INVEST`=DEMAND_ONLY | 採算条件なしの投資（診断） |
| `SPE_DIAG_WEALTH`=OFF | この構成では効かない |

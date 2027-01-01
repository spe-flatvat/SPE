# M-25b 再現手順

## 固定入力

- 正式 Engine v7.0：`d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74` / `engine/m24_v7_candidate/`（組み立て方法と実行入力は M-25a の Reproduce.md と同じ）
- 代表6ケース設定：`chatgpt-v7-final-execution-20261231/config/Representative.txt`
- 正式出力：同依頼の生CSV（Raw_Index の SHA-256 で照合したもの）

## 実行環境

Python 3.13 / numpy 2.5.3（正式は Python 3.12.16 / numpy 2.3.5）。数値ライブラリは1スレッド、`PYTHONDONTWRITEBYTECODE=1`。

## 手順

1. 組み立て済みの `stages/bank_cb` の写しに `code/apply_m25b.py <bank_cb>` を適用する（`M25B.py` が複写される）。差分は `code/M25B.patch`。
2. `code/jobs.py <Representative.txt> <群CSV出力先> <jobs.txt>` でジョブ表を作る。実行した行は `code/jobs_all.txt`。
3. `bash code/run.sh <jobs.txt> 2`。
4. 対照（`CTRL_*`）は、改造前の `bank_cb` で `V0_*` と同じ行を実行する。
5. `python3 -I -B code/compare.py <正式Checks.pyのあるdir> <正式生CSV> <実行出力> <群CSV> <表の出力先>`。
6. 非影響確認は `code/v0check.py`。

## 研究スイッチ（すべて既定OFF）

| 変数 | 内容 |
|---|---|
| `SPE_M25B_SPLIT=1` | 企業を借入依存群D・資金余剰群Sに分ける |
| `SPE_M25B_MATURITY=7` | 既存借入に満期を設定し借換えを審査 |
| `SPE_M25B_COVENANT_NET=1` | 配当制限の元本控除を借換え分だけ減らす |
| `SPE_M25B_INTEREST=1` | 群の利息を借入・預金残高比で配分 |
| `SPE_M25B_ROLL_WAIVER=1` | 営業収支が0以下でも借換えを拒否しない |
| `SPE_M25B_SWEEP=1` | S群が余剰預金で満期分を返済 |
| `SPE_M25B_HARD_FLOOR=1` | 現金目標を絶対下限にする（比較用） |
| `SPE_M25B_CAL="l,d,w,k"` | D群の借入・預金・営業収支・投資の配分 |
| `SPE_M25B_OUT=<csv>` | 群別年次表の出力先 |

パス名は実行した環境のもの。別環境では `code/run.sh` の先頭を書き換える。

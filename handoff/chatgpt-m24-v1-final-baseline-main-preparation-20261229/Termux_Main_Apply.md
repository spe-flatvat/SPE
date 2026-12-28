# Owner用 Termux main格納

対象は `spe-flatvat/SPE` の既存clone。必要コマンドは Git、Bash、Python 3。main読取基点は `2d168a8bc17e6879d3fa1614e0159568514729c6`、検証済み候補は `5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1`。格納先は `origin/main`。

既存SPE cloneのルートで次を実行する。候補を第二親に持つ納品コミットを特定し、同一固定コミットの適用スクリプトを実行する。納品時に提示された固定コミットを変数 `delivery` に直接設定してもよい。

```bash
(
  set -euo pipefail
  candidate=5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
  dir=handoff/chatgpt-m24-v1-final-baseline-main-preparation-20261229
  git fetch --no-tags origin refs/heads/work/chatgpt-handoff
  delivery=$(git log --first-parent --format='%H %P' FETCH_HEAD |
    awk -v candidate="$candidate" '$3 == candidate && NF == 3 && !match_found { print $1; match_found=1 }')
  test -n "$delivery"
  script=$(mktemp)
  trap 'rm -f "$script"' EXIT
  git show "$delivery:$dir/Apply_Main.sh" > "$script"
  bash "$script" --check "$delivery"
)
```

検査出力を確認後、同じコマンドの最終行を `bash "$script" --push "$delivery"` として実行する。スクリプトは作業ツリーの清浄性とfetch/push先、mainの基点、候補の唯一の親、限定差分、原本マニフェストと152ファイルのSHA-256・サイズを照合する。既に作成済みの候補コミットを通常pushするため、ファイル選別・ローカルcommit・checkoutは不要。検査不一致やmain移動時は停止する。push後はorigin/mainを再取得し、固定SHA・対象ファイルを再照合する。

Work実施済みは候補生成、固定入力setup、候補の固定版再取得・差分・原本検査。Owner操作はTermuxでの最終確認・通常push・remote main事後照合。

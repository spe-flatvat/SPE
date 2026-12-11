# SQ / F / N3 共通統合ランナー

Python 3.11以上、Git、openpyxlを使用します。指定handoffブランチ、Claude handoffブランチ、M20保持タグを取得したリポジトリを入力とします。作業出力はリポジトリの外に置きます。

```bash
set -o pipefail
python -B Run.py --repo /path/to/SPE --scratch /path/to/work \
  --output /path/to/fresh-results --stage B --parallel 2 2>&1 | tee /path/to/run.log
python -B Collect.py --stage B --generated /path/to/fresh-results \
  --log /path/to/run.log --package /path/to/new-handoff --repo /path/to/SPE
```

段階Aは `--stage A` で実行します。再実行では同じscratchと新しいoutputを指定すると、実バイト照合に通ったジョブ単位のチェックポイントを使用します。段階Bには候補36系列と代表経路の感度が含まれます。

Colabでは、このhandoffを含む固定コミットSHAをセル冒頭に指定します。Driveは既定で無効です。セルは当該実行専用のディレクトリを作り、完了後に指定GitHub格納候補のパスを表示します。指定先へ権限ある実行者がpushした後、別のGit取得元で次を実行します。

```bash
git -C /path/to/fresh/SPE fetch origin work/chatgpt-handoff
python Collect.py --repo /path/to/fresh/SPE --commit '<fixed-output-commit>' \
  --prefix 'handoff/chatgpt-common-integrated-runner-20261211/Stage_B' \
  --package /path/to/new-handoff
```

年次キーは scenario, condition, path, risk_case, policy, year。Fiscalはscope、Cellsはcellを追加します。nominalは名目額、realは実質額、金額列は原則として兆円です。欠損は空欄です。

# 再現手順（独立検算 B9）

前提：Python 3.11以降（検証は3.13.18）、pandas、numpy、Git、Playwright（UI検査のみ）、Google Chrome。指定成果Commitを含むSPEのクローンが必要。

```sh
# 0) 固定成果の取得（B9・B3の原本を別ディレクトリへ）
git clone https://github.com/spe-flatvat/spe SPE && cd SPE
git fetch origin work/chatgpt-handoff work/claude-handoff
mkdir -p /tmp/b9 /tmp/b3
git archive 9ce5e961a153a96f6ee30fc6cec694d63d44e377 handoff/rp024-b9-integrated-full-series-20261216 | tar -x -C /tmp/b9
git archive a2a1e5956041482a1c015b6623b063c78bd98061 handoff/rp024-b3-integration-20261215 | tar -x -C /tmp/b3
B9=/tmp/b9/handoff/rp024-b9-integrated-full-series-20261216
B3=/tmp/b3/handoff/rp024-b3-integration-20261215

# 1) 固定ランナーの再現（コードは変更しない）。出力は新規ディレクトリへ
python -B $B9/Run.py --repo . --scratch /tmp/sa --out /tmp/raw/A --family A
python -B $B9/Run.py --repo . --scratch /tmp/sc --out /tmp/raw/C --family C
python -B $B9/Build.py --repo . --out /tmp/rebuild --a /tmp/raw/A --c /tmp/raw/C   # 原本フォルダへは書き込まない

# 2) 独自式による検算・UI検査（本フォルダ Code/ を使用）
D=handoff/claude-rp024-b9-independent-check-20261216
sh $D/Code/Run_All_Checks.sh . $B9 $B3 /tmp/check /tmp/raw /tmp/rebuild /usr/bin/google-chrome
```

- `Run_All_Checks.sh` は固定入力照合、各フォルダの台帳照合、再実行比較、検算（part1～3）、UI検査を順に実行する。結果は `OUT/Results`、`OUT/Logs`、`OUT/UI`。
- 検算コードは B9 の `Run.py`／`Build.py` を読み込まない（固定CSV・Gitオブジェクト・設定値のみを使用）。固定ランナーの再現は `Run.py`／`Build.py` の再実行であり、独立検算とは区別される。
- 実行所要時間の目安：固定ランナー（A・C並行）約11分、検算とUI検査は数分。
- 保全の確認：引渡しCommitを別の空のベアリポジトリへ取得し、全ファイルのSHA-256とサイズを元ファイルと比較する。

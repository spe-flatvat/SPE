# M22 新規環境での直接起動

Linux x86-64、Bash、Git、GNU tar/coreutils、CPython 3.12を使用する。採用したPythonは3.12.16。GitHubの固定コミット取得と、固定版のPythonホイールを提供するパッケージ索引へのアクセスを用意する。プロキシ環境のCAは通常のGit設定で指定する。

納品コミットを引継ぎ本文から環境変数 M22_COMMIT に設定し、空の作業先で実行する。

```bash
git init m22-source
git -C m22-source fetch --depth=1 https://github.com/spe-flatvat/SPE.git "$M22_COMMIT"
git -C m22-source checkout --detach FETCH_HEAD
p=m22-source/handoff/chatgpt-m22-integrated-runtime-20261224
(cd "$p" && sha256sum -c SHA256SUMS.txt)
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --only-binary=:all: -r "$p/requirements.txt"
bash "$p/Setup.sh" run-m22
bash "$p/Run.sh" run-m22
python -B "$p/Compare.py" run-m22 run-m22/runs/CM_ON m22-comparison.csv
```

Setup.shの引数は存在しない作成先。Run.shの第2引数で既存形式の別条件ファイルを指定できる。各行は実行名、政策、個人税条件、ROW条件、初期倍率、運転資金モード、数値診断設定2列、最終年、企業優先条件の順。固定Workの Code/ON.txt と Code/F_Probe.txt に例がある。再実行は別名または別ルートを使用する。

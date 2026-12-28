# SPE Version 1.0 計算再現

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0。GNU Bash、Git、patch、tar、coreutils、findutils を用いる。依存は次のように隔離環境へ導入する。

```sh
python -m venv /path/to/spe-v1-venv
. /path/to/spe-v1-venv/bin/activate
python -m pip install -r engine/m24_v1/requirements.txt
bash engine/m24_v1/run.sh setup /path/to/new-smoke-runtime
bash engine/m24_v1/run.sh main /path/to/new-main-runtime 4
bash engine/m24_v1/run.sh sensitivity /path/to/new-sensitivity-runtime 2
```

各実行は新規ディレクトリを使う。`setup` は固定依存を検証し、M22の固定入力を取得、M24ランタイムを配置して担保パッチを適用する。`main` は24条件、`sensitivity` は6条件を同じ固定環境で実行する。出力は実行先の `runs/` と `logs/` に生成する。再現の起動にGitHubの固定依存への読取アクセスが必要。固定SHAの一覧は `M22/Pins.txt`、固定ソース・入力の説明は `M22/Fixed_Dependencies.csv`。

`Data/Annual_Comparison.csv` は2026–2055年のB0対照24、本線24、100%感度6の固定計算出力。政府需要算入感度は公開計算構成の集計から外している。`Data/Cases.csv` は条件・固定出所の対応表。2026年は共通起点。平時=PZ、台湾=TW、南海=NA、複合=CP。B0は既計算の固定対照。

本線50%は既存割当を超える追加需要への支払仮定。F50:50は自由資金発生時に還付・追加償還し、不足時に繰延。担保借入の集計には `cb_*` を用いる。3.71%は総資産ベースのモデル仮定。自己資本制約で貸出・投資が急停止する条件がある。期間累計と供給能力・資本制約を併読する。中銀貸付は年次近似で、資金代替は一般に可能だが、30条件で担保借入と銀行の国債引受が同年に並ぶ例は観測されていない。複合3条件の独立比較ではC有無によるSQ/Fの銀行引受差はゼロだった。家計消費減少や企業資金計画の限界を含む。

- [固定計算原本・ケース別生CSV](https://github.com/spe-flatvat/SPE/tree/b89f42059660db3952b0901e191f758e4749a551/handoff/chatgpt-post-m24-final-integration-20261229)
- [原本保全](https://github.com/spe-flatvat/SPE/tree/f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38/handoff/chatgpt-post-m24-final-integration-custody-20261229)
- [重点独立検算・再現環境差](https://github.com/spe-flatvat/SPE/blob/3aadc7eddd51386af3ff71e227b131dd3c64a370/handoff/claude-post-m24-final-integration-independent-20261229/Report.md)

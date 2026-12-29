# SIMULATE｜上級・原本利用型

Version 1.0（初夢版）公開候補。原本取得・再現手順を重視したベストエフォートの利用案内です。正式計算基盤は [固定Commit 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1](https://github.com/spe-flatvat/SPE/tree/5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1/engine/m24_v1) の `engine/m24_v1/` です。本線24条件・限定100%感度6条件が確定済みです。旧B0は研究用固定対照であり正式本線ではありません。

## 1. Google Colabで試す

[SPE_QuickStart.ipynb](../public/docs/SPE_QuickStart.ipynb) を取得し、[Google Colab](https://colab.research.google.com/) の「ファイル → ノートブックを開く → アップロード」で開きます。公開固定版確定後は、そのNotebookのGitHub URLをColabのGitHubタブに貼って開くこともできます。

Notebookは正式固定版を取得し、Python等の環境を隔離して、計算済み台帳から年次推移を確認した後、明示的に実行フラグを変更して本線の代表3条件を実計算できます。GPUは不要。固定Git依存の取得に読取アクセス、ネットワーク、十分なディスク容量が必要です。実計算には数分以上かかり、初回取得やCPU性能により大きく異なります。Colabの一時ディスクから必要なCSVとログをセッション終了前に保存してください。

**検証状況**：Version 1.0 NotebookのLinux標準実行（RUN_CALC=False）と、Excel読取依存補完後の実計算ON（RUN_CALC=True）の全コードセル順次実行に成功しました。指定4版と追加Excel読取依存を新規隔離環境へ導入し、固定依存437原本を照合して、代表3条件を正式入口で実計算し、生CSV319/319件が固定照合台帳と実バイトSHA-256・サイズ一致しました。Google Colab実環境の全セル実行は未確認です。固定依存環境が取得できない場合は停止し、代替版を固定環境とみなしません。

## 2. 固定環境と原本

| 項目 | 固定版 |
|---|---|
| Python | 3.12.16 |
| NumPy | 2.3.5 |
| pandas | 2.2.3 |
| SciPy | 1.17.0 |
| Excel読取用追加依存 | openpyxl 3.1.5、et-xmlfile 2.0.0 |
| 正式基盤 | [5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1](https://github.com/spe-flatvat/SPE/tree/5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1/engine/m24_v1) |
| 確定年次CSV | [Annual_Comparison.csv](https://github.com/spe-flatvat/SPE/blob/5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1/engine/m24_v1/Data/Annual_Comparison.csv) |
| 確定生CSV | [Raw](https://github.com/spe-flatvat/SPE/tree/b89f42059660db3952b0901e191f758e4749a551/handoff/chatgpt-post-m24-final-integration-20261229/Raw) |

GNU Bash、Git、patch、tar、coreutils、findutilsを使用します。GitHub固定依存を取得できるLinux環境を前提とします。設定は `Config/Main.txt` と `Config/Sensitivity.txt` に固定され、依存の固定SHAは `M22/Pins.txt` に記載されています。

## 3. Linuxから正式基盤を実行

作業用の新規ディレクトリを使い、正式固定Commitを取得してengineのみ展開します。既存作業を上書きしません。

```sh
git init --bare spe-v1-source.git
git -C spe-v1-source.git fetch --depth=1 https://github.com/spe-flatvat/SPE.git 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1
git -C spe-v1-source.git archive FETCH_HEAD engine/m24_v1 | tar -xf -
python -m venv spe-v1-venv
. spe-v1-venv/bin/activate
python -m pip install -r engine/m24_v1/requirements.txt
python -m pip install openpyxl==3.1.5 et-xmlfile==2.0.0
bash engine/m24_v1/run.sh setup "$PWD/v1-smoke"
bash engine/m24_v1/run.sh main "$PWD/v1-main" 4
bash engine/m24_v1/run.sh sensitivity "$PWD/v1-sensitivity" 2
```

Python 3.12.16を事前に用意してください。各実行先は未作成のディレクトリとします。mainは24条件、sensitivityは6条件を実行し、`runs/` と `logs/` に結果を出力します。代表実行はNotebook内で正式Configの3行を選び、新規runtimeへ `run.sh setup` を実施してから正式 `Run_Cases.sh` を使用します。

## 4. 出力の比較と独自条件

固定台帳には本線50%の24系列、100%感度6系列、研究用B0対照24系列が収録されています。平時=PZ、台湾=TW、南海=NA、複合=CP。G0=非労働成長率0%、GM=−0.5%。2026年は共通基準年、比較ページの累計は2027〜2055年です。Notebookでは本線の複合・−0.5%の年次値を参照し、新規実行は固定設定の代表例とします。

独自条件の実験は正式Configのコピーを変更して別のruntimeに実行してください。公開固定値と改変値は区別し、設定・ログ・出力CSVを保存します。任意入力が有効とは限らず、非収束・中断・欠損を補完して結果とみなさないでください。符号・単位・実質／名目・発生／実払を区別し、政府債務と未払を混同しないこと。実質GDPの比較には `Volume_Measure_Annual.csv` の `real_gdp_constant_price` を用います。

## 5. 利用上の限界と参照

A＋B＋民間信用向けC、追加需要対日支払比率50%は共通の仮定で実証的最適値ではありません。銀行制約による信用・投資停止や家計消費減少、N3の医療窓口50%近似、年金年齢変更の就業効果未接続等が残ります。Fの現金還付・実払追加償還0は自由資金不足による繰延の結果で、政策撤回ではありません。モデルは将来予測・政策効果保証ではありません。

- [施策セットの比較・計算条件](PolicyComparison.md)
- [正式計算基盤の説明](https://github.com/spe-flatvat/SPE/tree/5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1/engine/m24_v1)
- [トップへ戻る](../README.md)

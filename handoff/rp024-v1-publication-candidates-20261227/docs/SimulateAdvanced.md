# SIMULATE｜上級・原本利用型

公開準備用。初夢版の比較は現行M24（B0）を使います。B3・B3CBPは診断候補です。金融制約、N3の後半の投資停止、医療の窓口50%近似、年金年齢変更の就業効果未接続などを、モデルの条件として読んでください。

## 1. Google Colabで開く

[固定版をColabで開く](https://colab.research.google.com/github/spe-flatvat/SPE/blob/c42185344fda5c9004b79df894cb1e5e113e1ae3/handoff/rp024-v1-publication-candidates-20261227/public/docs/SPE_QuickStart.ipynb) からノートブックを表示できます。アップロードする場合はColabの「ファイル → ノートブックを開く → アップロード」で、同じフォルダの [SPE_QuickStart.ipynb](../public/docs/SPE_QuickStart.ipynb) を指定します。GitHubの公開後は、ノートブックのGitHub URLを「GitHub」タブに貼るか、固定CommitのOpen in Colabリンクを使えます。未公開・限定公開の原本を使う場合は、GitHub上の閲覧・取得権限が必要です。アクセスできない原本があると取得セルで停止します。

「ランタイム → すべてのセルを実行」で、固定版取得、環境確認、複合・−0.5%のSQ/F/N3、CSV比較、独自条件の順に動きます。GPUは不要です。初回はGit原本と環境を取得するため数GBの空き容量を確保してください。目安は数分から十数分で、ColabのCPUとネットワーク次第で延びます。実行が途切れたときはDriveなどへ保存済みの個別CSVとログを確認してください。Colabの一時ディスクだけではセッション終了後に残らない場合があります。

## 2. 取得・環境

| 原本 | 固定Commit |
|---|---|
| 比較CSV・判定台帳 | 41c9527c85c7afd6355f8e0b524db9d84d7c0643 |
| M24atジョブ・コード・入力 | 9266075115c45552bc2f370f5f7e429e30007606 |
| M22実行入口・依存台帳 | 9a96881749a195dc739e938c9da17b8ba026c015 |

Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、openpyxl 3.1.5を確認します。Colabのカーネルが別のPython版なら、uvが固定版の実行用PythonとM22指定依存を別環境に用意します。取得できない場合、同一環境の再現としては進めません。CPUや数値ライブラリの違いで出力差があり得るため、実行した環境と数値差を一緒に記録します。

## 3. 公開条件を実計算する

ノートブックの原本取得セルと環境準備セルを実行すると、固定ジョブ行の辞書 `JOBS` と、固定入口を呼び出す `execute` が使えます。以下はそのセルと同じ呼び出し方です。

```python
selected = [f"GM_CP_P_{policy}" for policy in ("SQ", "F", "N3")]
paths = execute([JOBS[case] for case in selected], "public_baseline")
print(paths["GM_CP_P_SQ"] / "Volume_Measure_Annual.csv")
```

確認の目安として、2055年の名目GDPはSQ約831.61、F約799.69、N3約691.18兆円です。Linuxで3ケースの実計算を照合しました。

GMは非労働成長−0.5%、CPは複合危機、Pは本線（M＝医療介護改定を含む）。実行された年次は2026年初期値を含む計算で、公開比較のフロー累計は2027〜2055年です。実際の固定入口は `Repro_Code/repro.sh PKG ROOT JOBS_FILE Config LANES` です。

## 4. CSVを読み、比較・グラフ・保存する

```python
import pandas as pd
import matplotlib.pyplot as plt

result = pd.concat([collect(case, path) for case, path in paths.items()])
published = pd.read_csv(B / "Public_Baseline_Annual.csv")
for case, series in result.groupby("case"):
    official = published[published.case.eq(case)].set_index("year")
    delta = series.nominal_gdp - official.nominal_gdp.reindex(series.index)
    print(case, "名目GDPの最大差（兆円）", delta.abs().max())
    plt.plot(series.index, series.nominal_gdp, label=case)

plt.legend()
plt.ylabel("Nominal GDP (JPY trillion)")
plt.savefig(WORK / "Nominal_GDP.png", dpi=140)
result.to_csv(WORK / "My_Comparison.csv")
```

結果フォルダには年次GDP・信用・貸借・現金・反復のCSVが残ります。名目GDPは `Volume_Measure_Annual.csv` の `gdp_nominal`、実質GDPは `real_gdp_constant_price`、家計発生可処分所得は `Kernel_ON_Annual.csv` の `HH_disposable`。未払・債務は年末残高です。名目値と実質値、所得の発生と現金受取は区別してください。

## 5. 独自条件と独自検証

```python
pieces = JOBS["GM_CP_P_SQ"].split()
pieces[0] = "CUSTOM_GM025_CP_P_SQ"
i = next(i for i, token in enumerate(pieces) if token.startswith("SPE_AC_GROWTH="))
pieces[i] = "SPE_AC_GROWTH=-0.0025"
custom = execute([" ".join(pieces)], "custom", lanes=1)
print(collect(pieces[0], custom[pieces[0]]).tail())
```

ノートブックを最後まで実行すると、この条件も計算されます。独自条件は新規IDに変更し、公開CSVを上書きしません。停止時は `runtime/logs` とケースの生出力から停止年を確認します。不足年は補間しません。同一条件を比較するときは版、設定、環境、年次範囲を照合し、C13Yと残差は計算完走とは別に確認します。

## 6. ローカルで使う

Linuxで同じノートブック、またはコードセルを順に実行できます。Git、Bash、Pythonと数GBの空き容量が必要です。実行場所を固定するには `SPE_NOTEBOOK_WORK` を設定します。Termuxでのモデル実計算は未検証です。

記述形式の参照：[日本経済の財政政策シミュレーターをフルスクラッチで作ってみた、§4](https://zenn.dev/daisuke_test/articles/8261d68dbda9f4)

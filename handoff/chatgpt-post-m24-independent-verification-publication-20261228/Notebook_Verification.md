# Notebook実行検証

- 公開入口のケースは GM_CP_P_SQ、GM_CP_P_F、GM_CP_P_N3。負成長・複合・本線P。
- Linuxで、固定Commit取得、入力Manifest照合、M22 Setup.sh の437固定依存、全セル、比較グラフ生成、結果CSV保存を通過した。公開既定3件と独自条件1件が2055年に到達した。
- 公開原本に対する名目GDP・実質GDP・発生可処分所得の年次最大差は、3ケースすべて約5×10⁻¹⁰兆円以下。固定公表CSVの表示丸め幅の範囲。独自条件は非労働成長−0.25%の CUSTOM_GM025_CP_P_SQ。2055年の名目GDPは891.002兆円。
- uvでCPython 3.12.16を別途ダウンロードし、M22の8依存を入れた環境の版確認にも成功した。Linux全セル検証は同じ版の既設Linux環境で実行した。
- Google Colabで固定GitHub版が表示され、5コードセルを確認した。クラウドブラウザはGoogle未ログインで、Colabホスト上の実計算は未実施。OwnerのColabで固定リンクを開き、標準CPUランタイムで「すべてのセルを実行」を選択する。出力確認値・時間目安は上級案内参照。

[実際に開いた固定Colabノートブック](https://colab.research.google.com/github/spe-flatvat/SPE/blob/c42185344fda5c9004b79df894cb1e5e113e1ae3/handoff/rp024-v1-publication-candidates-20261227/public/docs/SPE_QuickStart.ipynb)

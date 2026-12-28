# 初夢版公開準備引継ぎ

## RP-024（PENDING）

比較公開準備のHTMLは Comparison_Hatsuyume_B0.html。現行M24固定Commit 41c9527c85c7afd6355f8e0b524db9d84d7c0643 の本線24ケースを使用した。初期表示は−0.5%／複合／本線P、名目GDPと家計発生可処分所得。別選択の切替は独立。現行基準にあるN3の投資停止と借り手上限・借換えOFFといった仮定は引き続き説明に含める。

上級案内とNotebookは handoff/rp024-v1-publication-candidates-20261227 の指定先にある。README・indexと公開URLへの最終接続はRP-024担当の範囲。現行公開比較の値とB3/B3CBP検算の診断値を同一の公開系列へ結合しない。STOP・未計算・FAILは状態付きで保持する。公開前の実機確認では年度表・2セレクター・データ入手権限を確認する。

## Pyodide別管制

M24at固定モデル 9266075115c45552bc2f370f5f7e429e30007606 と固定M22入口 9a96881749a195dc739e938c9da17b8ba026c015 を参照する。Python 3.12.16 / NumPy 2.3.5 / pandas 2.2.3 / SciPy 1.17.0 はLinuxの基準実行環境。Colabではノートブックのカーネルと実行用Pythonを分ける。Pyodide用のパッケージ差替え、許容差変更とPyodide実計算は別管制。

NotebookのB0既定ケースは GM_CP_P_SQ、GM_CP_P_F、GM_CP_P_N3。公開値・独自条件・別環境・B3/B3CBPの識別子を保持する。受入は年次値、欠損、C13Yと会計の別検査に分け、別環境の出力差を元の公開値に無条件で上書きしない。

M24 COMPLETED、RP-024 PENDING、RP-023／旧M19–25 HOLD。公開承認と候補採否はOwner裁定。

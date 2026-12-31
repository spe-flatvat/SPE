# SPE RP-024｜上級公開環境先行整備依頼
Status: OWNER REQUESTED / LIMITED PUBLICATION PREPARATION
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
発出日: 2026-12-31 JST

## 目的
公開告知まで半日未満のため、Business Workで上級HTML・Notebook・Colab環境を先行整備する。最新版エンジンを待たず実修正・実行・納品する。本筋開発はPlus Work担当。公開承認ではない。

## 基準・対象
公開候補基準 ef9367ebeab67103c87664d3aaf6208e67e3194e。作業開始時に最新handoffを取得し、対象の新規変更を維持する。
共通パス handoff/rp024-v1-publication-candidates-20261227/
対象 docs/SimulateAdvanced.md、public/docs/SimulateAdvanced.html、public/docs/SPE_QuickStart.ipynb、および必要最小限の上級専用補助資産。
現行正式基盤 5b03c4e0ce8d91f8cb943c479c719f6fe1f8e1f1 の engine/m24_v1/ を検証基準とする。最終版とは区別する。
確定生CSV基準 b89f42059660db3952b0901e191f758e4749a551。
既存Linux Notebook実計算ON全セル成功、437依存原本照合、319生CSV一致を継承する。固定環境 Python 3.12.16、NumPy 2.3.5、pandas 2.2.3、SciPy 1.17.0、openpyxl 3.1.5、et-xmlfile 2.0.0。

## 実作業
1. 上級HTML：共通ナビゲーション維持、トップ・READ・COMPARE・SIMULATEへの導線、モバイル幅、表・コードの局所横スクロール、長いSHAの折返し、操作順序を改善。Colabで開く導線とNotebook取得導線を整備。利用者向け説明と技術詳細を分離しMarkdownと同期。公開候補の表示を維持。
2. Notebook：計算済み閲覧と明示的な実計算ONを分離。CPU利用、環境構築、固定依存取得、設定選択、出力保存、失敗時の停止と再実行を分かりやすくする。既存正式入口を維持し、勝手な依存版変更・計算設定変更をしない。固定版が取得不能なら明示し、代替環境を正式環境とみなさない。
3. Colab：実環境にアクセス可能なら実際に起動し、環境構築・取得・閲覧・代表実計算を時間内で確認する。認証や環境制約があればLinux検証と区別し、Colab未確認と明記。Ownerに認証操作を要求して他作業を止めない。全30条件再計算不要。変更影響に応じた最小限の検証を行う。
4. 最終差替え準備：エンジン固定SHA、パス、確定年次台帳・生CSV参照、ケース設定、依存版を明示的に管理し、最終版への切替箇所を少数に集約する。現行版の動作を壊さず、異なる版の結果を混在させない。最新版の構造を推測しない。最終版到着後の差替えと限定確認手順を短く残す。

## 境界・優先順位
上級HTMLとNotebookの実成果を最優先し、Colab実環境が不能でも納品する。エンジン、政策規則、確定データ、初級・Pyodide実行資産、他担当ファイルは変更しない。共通ファイル変更が必要なら提案に留める。既存PASSの再審査、追加承認待ち、長大な管理文書、ZIPは禁止。main反映・正式公開・Acceptance・Freeze・HOLD解除は禁止。
M24 COMPLETED、RP-024 PENDING、RP-023／旧M19–25 HOLD維持。

## 引渡し
最新ブランチを確認し他担当変更を上書きせず、対象成果のみwork/chatgpt-handoffへ格納。固定Commit、変更パス、実行結果、未確認事項、最終差替え手順、Owner確認用URLを簡潔に報告。原本の実バイトSHA-256・サイズを固定版から事後取得して照合。不能時は実成果を個別原本で引き渡し、保全未完了と明記。公開前レビューを待たず納品する。

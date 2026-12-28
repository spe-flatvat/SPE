# SPE｜SQ制度前提最終確認・Version 1.0最終計算確定・M24 main格納準備

Status: OWNER-AUTHORIZED / LIMITED IMPLEMENTATION AND EXECUTION / MAIN PUSH BY OWNER ONLY
Repository: spe-flatvat/SPE
作業・納品先: work/chatgpt-handoff
発出日: 2026-12-29

## 1. 固定根拠
- Owner裁定5/5: de4b0200f1d6c2261f214e209b114692a9111ef5 / handoff/chatgpt-post-m24-final-public-structure-owner-rulings-20261229/Owner_Ruling_Receipt.md
- 最終統合納品: 21882d6961c67abf0a6af2b65a1ef1c31611d02d / handoff/chatgpt-post-m24-final-integration-20261229/
- 生CSV格納: b89f42059660db3952b0901e191f758e4749a551
- 保全報告: f1520fc5b5185c7c0daf0a30d9ddcc26b72e6d38
- Claude独立検算: 報告短縮SHA 3aadc7e / handoff/claude-post-m24-final-integration-independent-20261229/ （完全SHAを自己回収）
- B0固定対照: 41c9527c85c7afd6355f8e0b524db9d84d7c0643
固定原本を自己回収し、既存検証を再利用する。

## 2. SQ制度前提の最終確認
2026-12-25公表と報告された2027年度子ども・子育て支援金（被用者保険0.29%、2026年度0.23%との情報）を一次資料で確認する。数値・適用時期・対象・労使負担・公費・歳出改革による相殺の内容と確定度を区別し、既存入力・社会保険台帳への反映有無を確認。既反映なら変更・再計算不要。未反映の確定制度のみ必要最小限反映し、SQ/F/N3それぞれの政策規則との関係を確認する。二重計上、未確定相殺の自動反映、2028年以降への根拠なき外挿を禁止。その他の新規確定制度も既存前提との差分に限り確認し、未確定政策やOwner判断を要する変更は切り分ける。既存M23食料品VAT措置を維持。新規政策探索を目的化しない。

## 3. 最終計算確定
Owner承認済みA+B+民間信用向けC、追加需要対日支払50%本線24条件・100%限定感度6条件を維持。F50:50は自由資金発生時のみ還付・追加償還、繰延維持。B0は固定再現対照。構造再設計禁止。変更が必要な場合のみ影響条件を再計算し、共通制度変更なら本線24・既存感度6の全影響条件を更新。公開固定環境 Python 3.12.16 / NumPy 2.3.5 / pandas 2.2.3 / SciPy 1.17.0 を優先し実バージョン記録。変更なしなら既存30条件と保全済み3179生CSVを再利用。会計・政策規則・残差・C13Y年1800上限・必要な回帰を確認。STOPやFAILを隠さず、重大不整合は該当範囲を停止しOwnerへ報告。Claude環境差と独立検算範囲の限界を保持。最終年次データ、条件台帳、コード・依存・起動手順・検査結果・限界説明を固定する。

## 4. M24系統main格納準備
最新mainを読み取り取得し完全SHAを記録。既存mainを基点に、採用済み計算コード・必要入力・依存固定・実行入口・最終比較用データ・再現手順・必要な技術資料のみを選定。既存公開文書、公開HTML、UI、導線、RP-024成果を変更しない。handoff全体のmergeや研究候補・大量の中間生CSVの無条件main格納を禁止。生CSV原本は既存固定handoffを参照し、mainに必要な成果と保全原本を区別する。格納対象パス、追加/変更/削除、由来固定SHA、サイズ・SHA256、依存関係を明示。既存mainとの競合・意図しない変更・秘密情報・巨大ファイル・実行入口の欠損を検査。main基点からの限定統合候補を作成し、可能な範囲で実際に適用・起動検証する。候補の正確な取得方法を提供し、handoff上の固定版から取得可能にする。候補コミットを作れる場合はmain基点との祖先関係・差分を検証する。作れない場合は固定handoff内の個別原本と機械適用可能なスクリプト/差分で代替。ZIP禁止。

## 5. Owner Termux引渡し
最終main pushはOwnerのみ。Workによるmain書込み、push、PR作成、強制pushは禁止。OwnerがAndroid Termuxの既存SPE cloneから実行できる具体的コマンドを、実際の固定SHA・パスで作成する。作業ツリー清浄性、remote、main期待SHA、候補原本照合、限定差分確認、競合時STOP、適用・ローカルcommit（必要時）、通常push、remote main事後取得・固定SHA/対象ファイル照合を含む。mainが進んでいた場合は自動上書きせずSTOP。既存作業ツリーを破壊しない。Owner操作は最終適用/pushと必要な確認に限定し、手動ファイル選別を求めない。Workの実施済み検査とOwner実施予定を明確に区別。push前はMAIN PREPARED / OWNER PUSH PENDING、push後の固定版確認まではmain格納完了と宣言しない。

## 6. 納品
work/chatgpt-handoff の専用ディレクトリに Report.md、制度前提確認・差分台帳、最終計算条件/成果参照、Main_Integration_Manifest.csv、Termux_Main_Apply.md、必要な適用スクリプト・原本、Pyodide/RP-024向け固定参照引継ぎを格納。既存原本は重複納品不要。新規納品は固定版事後取得と実バイトSHA256・サイズ照合。必要な生CSVは永続保全し、未保全範囲を明示。利用枠節約、追加クレジット購入なし。中断時は既存成果を先行固定し再計算を避ける。
M24 COMPLETED、RP-024 PENDING、RP-023/旧M19–25 HOLD維持。RP-024 main格納は4AIレビュー・反映・別途Owner公開承認後。Pyodide/Colab/UIの最終実装は今回対象外。初期表示は後工程でOwner判断。公開承認・Freeze・DecisionLog更新・HOLD解除は対象外。

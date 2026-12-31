# SPE｜中級Pyodide公開実行構成・残事項補完依頼
Status: OWNER-AUTHORIZED / LIMITED IMPLEMENTATION AND VERIFICATION
Repository: spe-flatvat/SPE
対象: Claude
基準納品: 3a338bf2e16e1df7a8e9b3ae696c2c02b5143995
https://github.com/spe-flatvat/SPE/tree/3a338bf2e16e1df7a8e9b3ae696c2c02b5143995/handoff/claude-pyodide-runtime-completion-20270101
正式Engine v7.0 main: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
公開基準（Analytics追加済）: beb6ec990dbaf051b4b4aa64d31455f7b952a48c

## 目的
標準SQ公開構成の既存成功を維持し、正規依存物による実行と公開可能な対応範囲を確定し、RP-024担当へ実資材を引き渡す。エンジン構造改善は対象外。

## 実施事項
1. openpyxl・et_xmlfileの正規固定配布物を公式配布元から取得し、期待SHA-256と照合する。試験用代替物は公開構成に含めない。実CDN取得も可能な範囲で確認する。取得不能なら経路・原因・影響を限定して報告し、他工程を継続する。
2. 正規依存物を含む公開資産のみの隔離HTTP環境で標準SQ30年を実行し、正式60値・内部CSV107点を照合する。既存の停止試験10件、中断、再構築PASSは同一条件なら再利用し、変更影響箇所のみ再確認する。
3. layout.json、launch-sq.jsonのworkspace仮想パスについて、実ホストパス・秘密情報・非公開管理資料への依存の有無を確認する。仮想パスという名称だけで削除しない。公開可否の判断材料を提示する。拒否済み台帳の再送や制限回避は禁止。
4. SQ/F/N3及び非労働成長率0%/−0.5%の対応状況をコード・資産・実行証拠で区別する。未対応なら公開構成の範囲内で既存正式入力・結果を用いて接続し、実行可能なケースを検証する。正式モデル・政策条件は変更しない。未検証ケースを対応済と表示しない。使用量・環境制約時は標準SQ正規構成を優先し、部分納品する。
5. RP-024統合用の公開資材一式、配置・起動・再構築手順、依存固定情報、検証報告、残制約を納品する。共通CSS・Cloudflare Analyticsの維持、初回約50MB取得の案内、Android/WebKit/Pages未確認の明示を統合担当へ申し送る。現行公開ページの直接変更はしない。

## 引渡し
work/claude-handoff の handoff/claude-pyodide-final-completion-20270101/ に個別原本を格納（ZIP不可）。固定Commitから再取得し、サイズ・実バイトSHA-256を照合し、固定リンクと結果を報告する。既存353ファイルの再納品は必要な場合のみとし、差分納品なら基準版と適用手順を明示する。
main変更・公開・正式Acceptance変更・RP-024アフターフォロー開始は禁止。RP-024担当は別途Owner指示待ち。RP-023／旧M19–25 HOLDを維持する。

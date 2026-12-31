# SPE RP-024｜初夢版 main格納準備・Owner Termux引渡し
Status: OWNER-AUTHORIZED / PREPARE ONLY / OWNER FINAL COMMIT AND PUSH
Repository: spe-flatvat/SPE
Owner裁定：5c51cd30ebe1a41eca988d89265f2dde6f00089e
https://github.com/spe-flatvat/SPE/blob/5c51cd30ebe1a41eca988d89265f2dde6f00089e/handoff/chatgpt-rp024-v1-final-publication-owner-ruling-20261231/Owner_Ruling_Receipt.md

## 固定入力
公開資材：8ed95499f09014ca104a1d924013627eaacbc051 / handoff/rp024-v1-final-publication-revised-20261231/
44点843522バイト、納品担当44/44 SHA一致報告。
正式Engine main：d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74
正式計算：41f11002c4629b8753d29b519f4144f3f080845a
4AI反映裁定：da368bc0af529540bc3cbb480c2322c018fbb1d5

## 実作業
1. 現在のmain固定SHA、既存README・policies・docs・proposals・public、Pages設定・workflow・公開URLを確認。公開資材の配置先を実態に即して確定。設定を取得できない場合は推定せず明記。
2. 固定44点を取得しサイズ・SHAを独立確認。台帳自身は固定取得元との実バイト比較を区別。公開対象とhandoff管理資料を区別し、配置元→先の全件マップと期待SHAを作る。既存正式政策本文・Engine・計算原本・管理文書の無関係な変更、削除、handoff全体mergeは禁止。必要なリンク修正があれば限定し差分・理由・新SHAを明記。
3. 隔離作業領域で実際に配置し、差分・リンク・公開入口・COMPARE・中級対象外・上級導線を確認。既存mainの無関係な変更がないことを確認。グラフプルダウン化は公開後差替え課題として保持し今回は変更しない。Android未確認項目はOwnerに限定して提示。再計算・再Acceptance・4AI再査読なし。
4. Owner Termux用の実行可能な準備・格納スクリプトと手順を作成。既存 /storage/emulated/0/Documents/SPE を直接変更せず隔離worktreeまたは独立cloneを使用。safe.directoryは必要な個別パスのみ。固定入力取得、配置前後SHA、対象のみstage、git diff --cached確認、main基準SHA・remote再確認、Owner明示確認後のcommit/push、push後固定mainから再取得・全配置原本SHA照合、公開URL確認を含む。force push/reset/clean禁止。Work自身はmainへのcommit/pushを行わない。Ownerが最終実行する。
5. 実際の配置準備資材、配置マップ、検証報告、Termux手順・スクリプトを work/chatgpt-handoff の handoff/chatgpt-rp024-v1-main-install-20261231/ に個別ファイルで納品し固定Commit再取得・SHA照合。ZIP禁止。Ownerに固定SHAと最短実行手順を報告。

## 境界
暫定公開承認済み。公開予定2027-01-01。中級Pyodide公開後補完、上級固定環境・Colab未検証明示。main格納・公開反映はOwner実行後に判定。RP-024 PENDING、RP-023／旧M19–25 HOLD維持。追加開始承認不要。実行不能部分は具体的に限定し、可能な作業を続行。

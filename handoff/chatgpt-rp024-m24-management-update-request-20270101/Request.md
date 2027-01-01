# SPE｜RP-024・M24 管理文書限定更新依頼

**Status: OWNER-AUTHORIZED / MANAGEMENT UPDATE PREPARATION / OWNER MAIN INSTALLATION**

発出日：2027-01-01
Repository：`spe-flatvat/SPE`
納品先：`work/chatgpt-handoff`

## 目的
Version 1.01公開及びEngine v7.0到達成果を既存管理文書へ必要最小限反映し、OwnerによるRP-024完了裁定とmain格納に供する。調査のみで終了せず、実際の修正版を納品する。

## 固定参照
- 現行公開main基底：`e66f9a5bb400c75d247cb8bf504e0a1dd11e92c4`
- Engine v7.0正式main：`d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74`（`engine/m24_v7_candidate/`）
- Engine Acceptance裁定：`62ef3516e5cc2b7c3332abb7debb5446c4e61d10`
- Version 1.0公開：`7b098232bc4abdc53366d3b70cf31302544e376d`
- Version 1.01納品：`8911deb82712275f63114aee1c81f9bc4b871d29`
- Version 1.01公開裁定：`11ae94a57857fc1c0f32dc64517d422bbcac252d`
- v5/v6/v7機能差調査：`3f92b9146421b841d8e9ccecd0f38c564cc80e12`

## 実施事項
1. 固定mainの既存進捗・RP-024・M24・版管理・残存課題文書を自己回収し、実際のファイル名と現行記載を確認する。分類ごとに新文書を作る必要はない。重複記載は参照で代替する。
2. 必要箇所のみ修正する。Engine v7.0正式Acceptance・main格納、Version 1.0/1.01公開、COMPARE全12ケース19指標、SIMULATE複合リスク固定6ケース、ADVANCED導線、既存裁定と制約を反映する。平時6ケースは別Python環境での公開採用。Engine v5/v6/v7差はClaude調査の定義・留保を維持し、未実施の旧版再実行を主張しない。
3. Owner報告証拠として、main格納対象370/370事後照合PASS、Pages workflow #7成功20秒、Android公開環境F −0.5%複合リスク30年完走4分42秒、2055実質GDP379.740兆円・実質家計可処分所得216.308兆円、平時0%比較画面・独立指標選択欄表示を記録する。画面確認と全原本検証を区別し、他AI報告を自己検証としない。iPhone Safari・Colab全工程・公開環境全6ケース再検算は未実施。Version 1.01納品375点とmain格納370点を混同しない。
4. RP-024は正式完了裁定までPENDINGとし、公開完了と管理上の完了を区別する。完了後の記載案が必要なら明確に条件付きとし、Owner裁定前にCLOSED等を正式化しない。M24の既存正式状態は原本に従い、Acceptanceを維持する。DecisionLog更新・Canonical化・Freeze等は既存承認条件に従い、必要なら案のみ提出する。
5. 自由条件設定、未確認環境、信用需要・労働供給・金利等の構造改善課題は必要範囲で記録するが、今回の実装対象にしない。RP-023／旧M19–25 HOLD、既存規範・政策裁定を維持する。

## 納品・格納準備
- `handoff/chatgpt-rp024-m24-management-update-20270101/` に個別Markdown修正版（元の配置先を明示）、変更対象・差分・固定根拠・未解決事項の簡潔な報告、配置表（元パス・格納先・サイズ・SHA-256）、Owner Termux用手順を固定納品する。ZIP禁止。
- 固定mainを基底に隔離環境で適用試験し、管理文書以外の変更がないことを確認する。公開HTML・Engine・計算値を変更しない。基底が変わっていれば差分を確認し、無断上書きしない。
- 固定納品から再取得し実バイトサイズ・SHA-256を照合する。Owner向け手順は既存SSH認証を維持し、格納前検証、main基底確認、Owner裁定後のcommit/push、固定mainからの事後取得・照合を含める。完了裁定に伴う記載差分があればOwner承認後に適用可能な形にする。
- **最終main commit/pushはOwner Termuxのみ。Workはmainを書き換えない。** 正式完了裁定・Engine構造改善開始は別途Owner判断。既存PASSの再計算・再査読、新規管理工程の追加は不要。

実成果は修正版原本と格納可能な資材であり、計画・調査報告のみでは未完了とする。

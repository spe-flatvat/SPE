# SPE RP-024｜中級Pyodide公開実行依存分離・配信資材完成依頼

Status: Owner発出待ち / LIMITED PUBLIC RUNTIME INTEGRATION
日付: 2026-12-31 JST
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff

## 1. 目的
正式Engine v7.0と実行に必要な依存資材のみから中級公開実行環境を構成し、開発管理用メタデータとの構造的分離を実現する。公開用資材を実際に構築・検証・固定納品する。既存拒否操作の再試行や承認レビュー回避は目的としない。

## 2. 固定入力
- 正式main: d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74 / engine/m24_v7_candidate/
- 中級接続成果: https://github.com/spe-flatvat/SPE/tree/06a6f7264a7e1cb83f3f1a203bee064dbda20bec/handoff/chatgpt-v7-public-execution-integration-20261231/
- 構築手順: https://github.com/spe-flatvat/SPE/blob/06a6f7264a7e1cb83f3f1a203bee064dbda20bec/handoff/chatgpt-v7-public-execution-integration-20261231/pyodide/Reproduce.md
- 実計算証拠: https://github.com/spe-flatvat/SPE/blob/06a6f7264a7e1cb83f3f1a203bee064dbda20bec/handoff/chatgpt-v7-public-execution-integration-20261231/pyodide/evidence/Report.md
- RP-024部分納品: https://github.com/spe-flatvat/SPE/tree/2f7551d2ac3fd8b29ab56810924403e186d971ef/handoff/rp024-v1-final-publication-20261231/
- 既存公開統合依頼: https://github.com/spe-flatvat/SPE/blob/0dcada395ed80b5776e33affdb2b4b5a7cd00b7d/handoff/chatgpt-rp024-final-publication-work-request-reissued-20261231/Request.md

既存担当報告: 初級・上級・公開文書44点826772バイトは固定再取得SHA-256・サイズ一致。中級構築済み資材は public/simulate/inputs.json の対象外資料パス・ハッシュ・メタデータ混入疑いで自動承認レビューが格納を拒否。実際の混入有無・実行必要性は未確定。拒否された操作は再試行しない。既存中級標準SQ（非労働成長0%、複合リスク、対日支払50%、R100、2026〜2055年）Linux Chromium 446.2秒、STOPなし、正式値最大差 実質GDP 5.68e-14、実質家計可処分所得1.14e-13兆円。既存PASSは維持し、他条件の対応を保証しない。

## 3. 実作業
1. 固定原本・既存構築手順・ローカル残存資材を自己回収し、inputs.json の生成元、参照先、Worker/ランナーの読み込み経路、実行時依存関係を読み取り確認する。拒否理由を事実と推測に分ける。対象外資料の本文・秘密・不要メタデータを取得・転載・公開しない。
2. 実行に必要な正式エンジン、固定設定、入力、ライブラリ、Worker、配信台帳等の依存閉包を根拠付きで確定する。管理用台帳と公開用台帳を別責務とし、公開用は必要性を確認した項目だけから新規生成する。実行時に必要なハッシュ・整合検証・fail-closedを削除、弱体化しない。正式エンジンが対象外管理資料を必須参照する場合は、無断改変せず該当範囲をSTOPしOwnerへ報告。
3. 正式エンジン原本・入力値・計算ロジックを変更せず、独立した公開用構築経路と実際の配信資材を生成する。旧拒否ファイルの単純な削除、改名、分割、符号化、別経路送信による承認回避は禁止。公開用資材の内容と必要性を通常の承認経路に提示し、拒否された場合は尊重し再試行しない。
4. 依存閉包の完全性、原本同一性、対象外メタデータ非混入、台帳検証、標準SQ設定、ローカルHTTP・Worker起動・入力読込・UI導線を可能な範囲で確認。既存30年実計算PASSを再利用する。今回は新規長時間再計算を要求しない。変更による通期実計算同等性を未確認なら明示し、既存PASSを新配信版の実測PASSと混同しない。必要な追加通期試験はOwner別途判断。
5. 中級実計算入口は既存検証済み標準SQ一条件に限定。固定年次プレビューと実計算を区別。第1グラフ実質GDP、第2グラフ実質家計可処分所得、Version 1.0（初夢版）・Engine v7.0、既存ナビ・戻る導線を維持。Android/WebKit/他条件/GitHub Pages等の未確認範囲を明示。

## 4. 成果引渡し
新規独立納品先: handoff/chatgpt-rp024-pyodide-public-dependency-separation-20261231/
実際の構築済み公開配信資材（最終サイト public/simulate/ への配置対応を明記）、必要最小限の再現手順、依存・原本索引、検証結果、未確認事項、Owner向けTermux確認手順を納品する。手順書だけで完了扱いにしない。既存44点固定納品と他担当成果は変更しない。最新HEADを確認し通常の承認経路で格納、force push禁止、ZIP禁止。固定Commitから再取得し全件実バイトSHA-256・サイズ照合。格納拒否時は再試行せず、許可された範囲の成果のみ保全し、未格納資材の所在・取得可能性・制約を明示する。CUSTODY PASSは条件成立時のみ宣言。
初級・上級の査読・公開準備を停止させない。今回の独立納品先は並行作業との衝突防止のためであり、最終公開サイトへの統合・main格納・公開はOwner別途裁定。成果報告後停止。

## 5. 権限境界
Owner発出後、追加開始承認不要。エンジン修正、新規研究、新規再計算、承認レビュー回避、対象外資料の公開、正式公開、main書込み、既存管理文書追記、Acceptance再裁定、Finding Close、DecisionLog更新、Freeze、Canonical化、RP-024 Close、HOLD解除は禁止。RP-024 PENDING、RP-023／旧M19–25 HOLD、M24 COMPLETEDを維持。

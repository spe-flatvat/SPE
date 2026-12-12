# SPE RP-024｜4AI独立査読反映・暫定公開候補修正引継ぎ

Status: OWNER-AUTHORIZED HANDOFF / REVISION CANDIDATE ONLY
Date: 2026-12-12

## 1. 目的
専用修正チャットにて既存4AI査読を利用し、暫定公開候補のMarkdown修正、HTML再生成、限定検証、GitHub固定成果引渡しを実施する。再査読や再計算を目的としない。2027年1月1日暫定公開に向けた候補整備であり、公開承認ではない。

## 2. 固定入力
Repository: spe-flatvat/SPE
- [暫定公開候補](https://github.com/spe-flatvat/SPE/tree/5296e3b7f52c72aa3777e8277f6fdc7d9b42c9d4/handoff/rp024-publication-draft-20261212)
- [第二次Milestone宣言](https://github.com/spe-flatvat/SPE/blob/76ae73efbbb821f40b25dd639f7aa8ca12f76cc1/handoff/SPE_Second_Milestone_Declaration_20261114.md)
- [共通査読依頼書](https://github.com/spe-flatvat/SPE/blob/67249963d0d1aef3304594224ba3b42bb81ad1da/handoff/rp024-independent-review-request-20261212/Request.md)
- [ChatGPT回答](https://github.com/spe-flatvat/SPE/blob/98a69d4edeeca654b93bb1221b958493079fabc7/handoff/rp024-independent-review-responses-20261212/RP024_ChatGPT_Integrated_Review_20261212.md)
- [Claude回答](https://github.com/spe-flatvat/SPE/blob/b8dce33558a8dc27e91e8aaed70bf8f569fcbc2a/handoff/claude-rp024-independent-review-20261212/Report.md)
- [Grok回答](https://github.com/spe-flatvat/SPE/blob/3d5821b3b18df8fe6a8a4a5574766b425966b9d6/handoff/rp024-independent-review-responses-20261212/SPE_RP-024_Independent_Review_Report_Grok_20261212.md)
- [Gemini統合回答](https://github.com/spe-flatvat/SPE/blob/2fa183fc90e6a398730f4e8ac26f361e57ff3f10/handoff/gemini-rp024-review-20261212/SPE_RP024_Gemini_Review_Report_Combined_20261212.md)

Geminiは統合版第3部の訂正を先行申告より優先する。存在しない文書名を修正対象にしない。別途保全した第4報転記は補助記録であり統合版を優先。各回答の既存取得・検証限界を維持し、他AIのSHA申告を自己検証としない。査読入力の新規SHAゲートは設けない。

## 3. 実行指示
4回答全文を参照し、重複指摘を統合して対象原文を確認し、政策変更を伴わない修正を直接実施する。
- HTML強調記法残存（ChatGPT IR-11、Gemini FIX-01）、トップへの導線、表のモバイル可読性を修正。変換元・生成経路も確認し再発防止。実表示未確認を表示不良確認と混同しない。
- 政策目標と計算結果、施策成熟度、共通条件への導線、F標準経路と代替経路、N基本経路と早期経路、損税初期概算と確定財源の区別、N3/C3純負担評価、税担保・券・国債の比喩の限界、バナーの位置づけを明瞭化。既存留保を尊重し、新規制度条件を創作しない。
- Claude P-04/P-05、ChatGPT IR-14等の外部数値・出典は対象箇所に限定して一次資料を確認。確認不能なら断定を避け、未確認として残す。数値を推測で置換しない。
- 現行正式仕様の税収/GDP30%上限と公開候補の再検討基準を区別し、未採用改訂案であることを明示。正式仕様は変更しない。
- 既存のSQ基準、F/N3主要、N/C3参考、R4構想のみ、EITC新規導入見送り、C3名称、未実装・未収束・N/Aの区別を維持する。

## 4. Owner留保
税収/GDP30%正式変更、外国人材GDP比5%の分子、N3高額療養費・半官営保険責任・増税調整、F増収配分優先順位・移行財政、N競合トリガー・終末期7割と共通提言、C3追加負担単位、AI名・画像権利、結果収載形式・公開範囲等は、既存裁定があれば再利用し、なければ選択肢と影響を短く提示する。未裁定の政策内容を変更しない。R4追加本文やN/C3追加計算を自動発生させない。Owner留保を理由に他の修正を停止しない。

## 5. 成果引渡し
元候補を上書きせず work/chatgpt-handoff の新規成果ディレクトリ handoff/rp024-publication-revision-20261212/ に修正候補一式（MD15、HTML15、既存画像）、差分・指摘対応・未裁定事項・検証結果をまとめたReport.mdを格納する。必要な生成スクリプトも引き渡す。MD/HTML内容、相対リンク、画像参照、強調記法を検証し、可能なら実ブラウザ表示も確認する。未実施は明記。固定Commit・パス・実バイトSHA-256・サイズ・事後取得照合を記録し、確認できた範囲のみ保全PASSとする。ZIP不要。実成果を提出して終了する。

## 6. 権限境界
RP-024 PENDING、M19/RP-023 HOLD、M20固定基準維持。main反映、正式採用、仕様変更、Finding Close、Freeze、公開操作、再計算、新規4AIレビューは対象外。追加開始承認を要求せず修正候補生成を進める。Owner裁定は政策判断に限定する。

# SPE M-19／R4 開発影響予備調査

2027-01-01 JST ｜ 固定依頼に基づく読取調査

## 結論

**M-25aを妨げるR4依存は確認できない。v7.5にR4固有実装を先行投入する必要も確認できない。** 今回の対象である信用需要の調査は、正式v7.0のSQ／F／N3の6ケースとその現行経路で進められる。後続の共通設計では、年次の政策ルール・外生ショック・内生結果を識別できること、借入需要・申請・承認・実行・返済を別々に観測できること、政策変更をまたいで期末から翌期首へ残高を引き継げることを、変更部分の設計で考慮する。R4専用の設定や遷移機構はv8の分岐設計に送る。

## 名称と承認の履歴

| 固定記録 | 確認内容 |
| --- | --- |
| [b24d111／旧政策本文](https://github.com/spe-flatvat/SPE/blob/b24d111872b145a272aa0eba5a646638a9f0fee7/policies/Reboot4linesPolicies.md) | 2026-07-18初出。本文表記は「R4(Reboot 4 lines)」。N3の限界を前提に国家システムを再起動する四本柱の構想。正式main基準 bdb363ba の同パスとGit上の内容差分はゼロ。 |
| [5296e3b／公開準備README](https://github.com/spe-flatvat/SPE/blob/5296e3b7f52c72aa3777e8277f6fdc7d9b42c9d4/handoff/rp024-publication-draft-20261212/README.md) | 2026-12-12 09:26 JST。調べたRP-024文書系譜で「R4（Conditional Renewal）」を最初に確認。旧main READMEは「N3の限界を受けたバランス型リブート」。新説明は条件付き再生とN3→R4→C3の候補経路を示し、移行条件・スケジュールの未整合を理由に構想紹介に限定。英語表現の選定理由・略称R4を残した理由は未確認。 |
| [4453756／査読反映](https://github.com/spe-flatvat/SPE/blob/44537564c551f603b3bd66bbd317de264c99b2dd/handoff/rp024-publication-revision-20261212/README.md)・[6d0db5e／最終清書](https://github.com/spe-flatvat/SPE/blob/6d0db5e062c88e936fa4fa5f6611dd9ece8b135b/handoff/rp024-publication-final-candidate-20261212/README.md) | 同表現を維持。最終清書報告はC3改称裁定の継承を特記し、R4を構想扱いとする範囲を記録。 |
| [e623259／Owner原文](https://github.com/spe-flatvat/SPE/blob/e623259e1dd5058b99cca622775f82e9245793a3/handoff/rp024-publication-final-candidate-20261212/SPE_RP024_Owner_Formal_Adoption_Receipt_20261212.md)・[ed36668／main反映](https://github.com/spe-flatvat/SPE/blob/ed36668086af97f1b7cb43f86f694adab86c3b32/README.md) | Ownerは6d0db5eの最終清書文書一式によるmain更新を承認し、そのREADME表記がmainに入った。93cf2edでHTML入口にも反映。公開説明文としての包括承認を確認。R4単独の正式改称・定義変更を明示するOwner裁定は未確認。 |

現時点の参照は「R4（旧政策本文の表記 Reboot 4 lines／現行公開説明 Conditional Renewal）」とする。名称の正式統一、旧本文の置換、政策条件の確定はOwner判断に留保する。

## M-19の目的と到達点

M-19の旧Control Contractは、明示された政策経路の選択、年次境界・事前観測の検証、遷移承認と実行・比較適格性の判定、証拠出力を扱う。R4は2040年のN3からの条件付き遷移を具体化する対象の一つ。旧契約DRAFTのCC-10は本文§4/§5を発動・出口の参照とし、§10を参考扱いとする。明示的否決なら翌年N3継続、審議未決なら依存枝を停止する案で、ショックでの審議例外も自動承認とは区別する。R4→F3の特別切替は承認済み範囲に含まれず、現在のR4→C3の説明も構想段階にある。[DRAFT旧契約](https://github.com/spe-flatvat/SPE/blob/bdb363baed96ac89460c617f09e8b5736f8c27fc/reviews/M19-25/FG06-REREVIEW-3DEC-20261027-DRAFT-01/old_packet/inputs/M19_Control_Contract_v0.4_DRAFT_Rev2.md)

[9944c16／PM引継ぎ](https://github.com/spe-flatvat/SPE/tree/9944c165234ec9ba04bfedf46886eb19c2f1d15b/reviews/M19-25/M19_20261103_PM_handoff) の OD20-01 は工程20の方針を案件限定承認。Slice AはローカルSQLite fixtureまで到達し、同固定版の05BQ_full.log末尾は191件・OK。独立技術レビューの準備承認まで確認した。これは既存ログの読取であり、今回の再実行はない。正式受入、Control ContractのFreeze、F19-01〜08の正式Close、後続A/B/Cの完了、v7.0への接続・正式R4計算は未確認。[34a4eb5／先行クローズ準備調査](https://github.com/spe-flatvat/SPE/blob/34a4eb5e6d258c8239e941441b22bdad2ba1b1c7/handoff/chatgpt-m19-rp023-close-preparation-20261202/Report.md) にFG-06/07、CC-09削除、RP-023のNR-01〜03案AおよびE-01〜04の固定候補・残存論点がある。

RP-024の正式完了は旧M19–25／RP-023のHOLDを維持する。M-25は新規開発識別で、M-25aの固定依頼は現行共通Engineの原因分析。旧M19の受入条件やRP-023の候補規範をM-25全体の着手条件とする依存は確認されない。[RP-024完了裁定](https://github.com/spe-flatvat/SPE/blob/f4eb3e626843c52e4d10ce8ad74fe2bd75f5506a/handoff/chatgpt-rp024-completion-owner-ruling-20270101/Owner_Ruling_Receipt.md)・[M-25発出](https://github.com/spe-flatvat/SPE/blob/bed75dea7b8849b0967aca5aa4a25c77a68d4aa2/handoff/chatgpt-m25-issuance-20270101/Owner_Ruling_Receipt.md)・[M-25a固定依頼](https://github.com/spe-flatvat/SPE/blob/fd65b7b1084c3059595086bd203d22d1a154e8c0/handoff/chatgpt-m25a-claude-request-20270101/Request.md)

## 再開時に絞る論点

1. Ownerが再開の範囲と採用する政策本文・名称を指定した時点で、旧本文§4/§5と§10の相違を解決する。例えば賃金基準は+3%と+5%、出口の縮小率は25%と20%で異なる。指標の定義・出典・観測時点、未観測、議決、否決・未決、段階縮小・再承認を固定する。
2. v7.0の会計・信用・リスク部品と、旧M19の遷移契約案・fixture・レビュー証拠を再利用候補とする。動的分岐を採用する部分だけ、N3からの期首継承、決定有効年、政策差分、監査記録、枝単位の停止と比較適格性を検証する。当時のログの効力は当時の固定対象に限る。
3. v5のR4本線・損税解消仮説とER-001の賃金アンカー差を歴史的参照に使う。DL-006は損税解消を参考ケース扱いとしており、新しいモデルの実測効果に流用する根拠はない。[v5仕様](https://github.com/spe-flatvat/SPE/blob/bdb363baed96ac89460c617f09e8b5736f8c27fc/specifications/SimulationSpecification_v5.md#L252)・[Errata](https://github.com/spe-flatvat/SPE/blob/bdb363baed96ac89460c617f09e8b5736f8c27fc/docs/Errata.md#L44)・[DecisionLog](https://github.com/spe-flatvat/SPE/blob/bdb363baed96ac89460c617f09e8b5736f8c27fc/docs/DecisionLog.md#L40)

共通設計の候補と延期範囲は [Impact_Matrix.md](Impact_Matrix.md)。新規M-25課題番号の確定、旧案件の正式裁定、実装・再計算は今回の調査範囲外。名称単独裁定・表現選定経緯と、旧契約の正式受入を裏付ける後続原記録については、取得した固定Git履歴・レシートの範囲で判断を留保する。

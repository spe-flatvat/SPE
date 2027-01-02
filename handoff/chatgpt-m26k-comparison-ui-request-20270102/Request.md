# SPE M-26k｜世代間比較UI作成・Owner実機確認準備
Status: OWNER-AUTHORIZED / PROVISIONAL COMPARISON UI IMPLEMENTATION
Repository: spe-flatvat/SPE
Branch: work/chatgpt-handoff
M-26j成果固定Commit: 03676af84e4b32db6c8a8a6bf8e6975c22c45d69
照合記録: f94e12fac98b6a65789e87c159b7a6fbee35b8af
Owner裁定: ef6aa4cb82850d8031db3ad8ce3169e12f76a4a6
既存M-25f UI固定成果: 3cdaa021a9edc6c04686b878a6c3dc74326d19b2

## 目的
M-26の暫定統合結果をOwnerがAndroid実機で俯瞰し、追加研究又は正式独立検算への移行を判断できる実用HTML比較UIを作成・引渡しする。正式公開・Acceptanceではない。

## 実施
1. M-26j固定成果の handoff/claude-m26j-provisional-integration-20270102/UI_Handoff.md、Report.md、データ辞書、比較データ、索引を自己回収。使用原本の実バイトサイズ・SHA-256を照合。M-25f UIを再利用し、原則新規シミュレーション不要。
2. v7.0、M-25、M-26 R、M-26 Pの4世代×SQ/F/N3×平穏/複合×非労働成長0%/−0.5%×2027〜2055年度×48指標を選択比較。世代内の施策比較と同一施策の世代間比較を可能にする。初期表示は0%成長、リスク・世代・施策・指標を明示し切替可能とする。主要グラフは固定価格実質GDP、消費者物価による実質家計可処分所得、実質消費。少なくとも2つの独立した指標選択グラフを用意し、全48指標へアクセス可能にする。政府債務、債務GDP比、物価、資本、供給能力、投資希望・納入、発注残、需要充足、信用を確認可能にする。債務GDP比は同年度の名目GDPを分母とし、既存値がなければ原本から導出し式を明示。
3. 年次曲線、2055値、フロー29年累計、同世代同条件対SQ差、同条件同施策世代間差を表示。ストック・率は累計しない。欠損をゼロ補完せず理由を表示。旧公表定義とCPI共通定義を明示・切替し混在させない。固定価格GDPの定義確認事項を注記。元の正式公表値を変更しない。0.04対照は存在する3ケースのみ任意の補助比較とし欠損を補完しない。
4. Rは裁定済み研究基準、Pは0.26/TAXREAL/DEFLHIST/WEDGE_SUPPLYの条件付き候補で独立検算前と明記。物価・名目債務の増加、借入申請/承認/実行及び拡張投資納入ゼロ、未解決i059/i061/i064、旧FAIL・原本欠落を適切に注記。政策順位や成長改善を断定しない。
5. Android Chromeでの利用を想定し、390px/1280px等で実ブラウザ表示・選択操作・グラフ更新・欠損・差分・累計・数値一致を検証。全選択可能なデータ系列と元比較データの機械照合を行う。外部CDN不要の自己完結HTMLを優先し、実機確認用の取得・ローカル起動手順を提供。実Android未実施なら明記しOwner確認と区別する。UIの検証をEngine独立検算と混同しない。
6. 実際に動作するHTMLを納品すること。設計書・スクリーンショットのみで完了扱いにしない。

## 納品
work/chatgpt-handoff の handoff/chatgpt-m26k-comparison-ui-20270102/ に Comparison.html（必要なら付随資材）、Report.md、Owner実機確認手順、データ照合・ブラウザ検証記録、サイズ・SHA-256索引を格納。固定Commitから事後取得し実バイト照合を行い、OwnerがTermux等で取得・閲覧できる固定パスと手順を報告。ZIP禁止。追加開始承認不要。
main、正式Engine、公開版、政策裁定、既存HOLD、正式Acceptance、Finding Closeは変更しない。独立検算条件を解除しない。

# RP-024 Version 1.01｜検証報告

Last Updated: 2027-01-01  
Engine v7.0

- 基準納品 e9fc16bdb66e70c76a93ecc4a70b81dc1ee7e079 の350点を取得して旧台帳を照合。修正はUI・説明と納品手順・台帳。比較データ、正式固定値、Worker、実行台帳、入力資産の実バイト変更なし。中級のrelease idは bb0f5c0b34001fe366e6f5d3b82283d00ba4b37ca9402b36ca164c59e56c6001。
- 初級はケースカードと共通条件表に整理。技術変数と環境差は折りたたみ。12ケース・19指標、条件別要約と29年累計差を保持。中級結果は計算完了時だけ表示。上級は施策比較に結果説明を寄せ、Notebook／Colab／Linux導線と実環境未検証注記を保持。既存の共通ナビ、Cloudflareタグ、ライセンスを維持。
- Nodeの模擬試験で中級6件のケースID、待機時の結果非表示、準備中の中断、計算中の進捗、中断、異常終了、完了、各終了時の分秒保持と再実行時リセット、主要結果・正式値照合・CSV／JSON出力を確認。390px向けに設定欄を縦配置。WorkのChromium実行実体がないため、1.01の390px実ブラウザ表示は未確認。
- OwnerのAndroid Chrome・Termux実機報告を再利用。統合画面のF −0.5%・複合リスクで30年完走。2055年度はGDP 379.740、所得216.308兆円。30年最大絶対差はGDP 9.81×10⁻⁶、所得2.51×10⁻⁴兆円、内部CSV 12/108一致。画面証拠に基づき、同試験のCSV／JSON原本は未受領。1.01の長時間実計算は未実施。iPhone Safari等の実機とGitHub Pages実配信は公開後確認事項。

## 対日支払比率の確認根拠

先行統合の [Owner_Decision.md](https://github.com/spe-flatvat/SPE/blob/e9fc16bdb66e70c76a93ecc4a70b81dc1ee7e079/handoff/chatgpt-post-m24-final-integration-20261229/Owner_Decision.md) はGDP比2.3%の既存枠で追加入札50%と100%を扱うと記載。正式Engineの [NativeROWFunding.py](https://github.com/spe-flatvat/SPE/blob/d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74/engine/m24_v7_candidate/Runtime/bank_cb/NativeROWFunding.py) では、従来の WITHIN 分岐で前年の家計の対外資産需要を期首手元資金と総枠で制限し、既存家計入札を超える部分に HH_PASS を掛ける。他の購入主体の入札は枠を超える場合に比例縮小する。50%の対象外部分は追加家計入札に算入しない。

[正式代表6ケース設定](https://github.com/spe-flatvat/SPE/blob/41f11002c4629b8753d29b519f4144f3f080845a/handoff/chatgpt-v7-final-execution-20261231/config/Representative.txt) と公開ランナー6件は、両方とも CASH_BIDS を有効化している。コードは WITHIN より先に CASH_BIDS を選ぶ。企業・金融部門は利用可能資金に設定比率を掛け、家計は前年需要と利用可能資金の小さい方を購入入札とする。この分岐では HH_PASS は適用されない。資金手当て後の輸出未収決済の債務者は海外部門（ROW）、債権者は国内非金融法人（NFC）。対象は決済可能な既往の輸出未収で、未決済部分は未収として残る。比率50%を年々の実払いや実測値として扱わない旨を公開説明に反映した。

## 格納範囲

現行main基底 beb6ec990dbaf051b4b4aa64d31455f7b952a48c 向けの公開差分345点（追加335、変更10、削除0）。隔離worktreeでの適用と固定版照合手順は Main_Termux.md。対象worktreeだけを safe.directory に登録。

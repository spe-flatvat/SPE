# SPE｜Pyodide最新累積エンジン接続・代表30年実計算
発出日：2026-12-27 JST
対象：Personal Plus Work
Status：OWNER-AUTHORIZED / LIMITED IMPLEMENTATION AND EXECUTION（Ownerによる本固定依頼書の送信をもって実行承認）
## 目的
初夢版の中級実計算型に向け、旧PoCを再利用し、M24aj累積モデルを実ブラウザのPyodideで30年実計算する。事前計算表示・補間・近似は実計算の代替としない。
## 固定入力
Repository: spe-flatvat/SPE
- 旧PoC: 801f0c328811b10330b9bb88ecb2e4fac1d501e9 / handoff/chatgpt-pyodide-poc-20261214/
- M22: 9a96881749a195dc739e938c9da17b8ba026c015 / handoff/chatgpt-m22-integrated-runtime-20261224/
- M24aj: 2aa1e96575d3ddc7dc542f056c4dfae9fd1df028 / handoff/claude-m24aj-crisis-finance-recovery-20261227/
M24aj Reproduce.md、Config、Runtime、固定依存台帳を参照し、必要原本を自己回収・実バイト照合する。M24ajは暫定参照版であり正式公開版ではない。
## 実務
1. 旧PoCのPrepare.py、Browser.py、worker.js、UI、比較試験を再利用し、M22基盤とM24aj Runtime/bank_cbを接続。Python、NumPy、pandas、SciPy等の実際に必要な依存を特定し固定する。OS subprocess、Git、ファイルアクセス等はブラウザ適応層で処理し、経済式・政策条件・データを変更しない。
2. M24ajの固定Configから完走済み代表SQを1件選び、ケースID・全設定・固定比較元を明示。2026–2055年のネイティブ実計算と実ブラウザWeb Worker上のPyodide実計算を同一入力で実施する。旧PoCのみの再現で終了しない。固定結果は検算専用とし、計算経路に混入させない。
3. 年次主要指標、主体別会計・資金制約、収束・STOP状態を比較し、可能な共通出力列全体の差分を保存。欠損・列差・浮動小数点差を区別し、許容差は実測と政策評価への影響から根拠付きで提案する。差異を隠す丸めや経済式変更は禁止。
4. 実ブラウザで初期ロード、依存・入力転送量、実計算・総所要時間、取得可能なメモリ指標を測定。端末・ブラウザ・回線・キャッシュ条件を明記。Headlessのモバイル画面はAndroid実機と区別する。進捗・中断・再起動・エラー・未収束・STOPを表示し、固定結果への無告知置換は禁止。
5. 実際に起動可能な試作UI・Worker・アダプタ・固定入力準備手順を生成。エンジン固定版と実行環境を分離し、後続版への差替え方法を示す。代表SQ成立を優先し、余力があれば条件変更の実接続を1件確認する。全政策・全リスク・Android実機・最終公開版差替えは今回の必須条件にしない。配布資産のライセンス・容量制約は明示し、未確認資産の公開配布は行わない。
## 成果引渡し
work/chatgpt-handoff の新規フォルダ handoff/chatgpt-pyodide-m24aj-integration-20261227/ に個別原本（実装、設定、再現手順、実計算生出力、差分、実測、ログ、Report.md、Manifest/SHA256SUMS）を格納。ZIPによる引渡しは禁止。上流ランタイム等は固定取得手順・ハッシュで再現可能にし、必要な自作原本を省略しない。固定納品Commitから事後取得し原本のサイズ・実バイトSHA-256を照合。取得経路、保存先、照合結果、起動方法を報告。GitHub格納不能時は個別原本の代替引渡しを行い、保全未完了と明記。
## 境界
本依頼送信による承認は上記限定実装・実行・新規handoff格納のみ。main変更、既存成果上書き、PR、正式Acceptance、Finding Close、Freeze、Canonical化、HOLD解除は禁止。RP-023／旧M19–25 HOLD、RP-024 PENDING、R4保留を維持。経済機構上の問題は再現条件と影響を基盤整備側へ報告。Business Workとの重複実施なし。追加クレジット購入なし。利用枠不足・技術的制約時は成果を保全し、限定STOPと未達範囲を明示。追加の計画・開始承認を挟まず実行し、既存PASSを再利用する。実ブラウザ実計算未成立なら完成扱いにしない。公開可否はOwner判断。

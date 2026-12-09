# SPE｜C4.3限定修正・共通財政動学アドオン順次実装依頼
2026-12-09 / OWNER-AUTHORIZED / LIMITED EXECUTION / NO FORMAL ADOPTION

## 1. 目的・固定参照
復元済みWorkチャット1件で以下の2段階を順次実装・実計算・成果引渡し・保全する。各段階を独立Commitで保全し、第1段階の保全後に追加承認を待たず第2段階へ進む。障害時は完了済み成果を維持し、可能な独立作業を継続する。計画・再現のみで終了しない。
- C4.2固定 cd7590c2c0de40004ffb61b87a5cb225a7f29020 / handoff/chatgpt-c4-2-household-distribution-20261208/
- Colab固定 98368d9ed5b91ba08466e63a7be029f41d8b9528 / handoff/colab-c4-2-household-distribution-20261209/
- Claude家計精査 42e4a1c7228ac8e6b838ee400e1a6bd1dbe2acdb / handoff/claude-c4-2-cash-allocation-audit-20261209/Work_Implementation_Handoff.md および Report.md、Code/Household_audit.py、Code/Household_audit.diff
- Claude財政精査 baff8cfa1d2863fd3c87a90c5c242acf0e929a19 / handoff/claude-fiscal-stock-flow-audit-20261209/Work_Implementation_Handoff.md および Report.md、Code/Fiscal_Overlay.py、Code/Run_Overlay.py、Code/Verify_Fiscal.py
- 資本復興固定 5fa8272deacc7adc14b9229e66a8e55cc3ec73d5 / handoff/chatgpt-capital-recovery-addon-20261207/
- M20 8641866a9012ed76ba093542a41b0cc4a2e6009c、C4.1 58d837cafb248b66ddc77248a300972ded103236、C6/C7 43113c6b486ab41c5e945948de29f9927ea12022。
固定原本を自己取得し、利用する原本の同一性を実バイトで確認。既存PASSを再利用し、全面監査を追加しない。

## 2. 第1段階 C4.3
Claude参照差分を再利用し独立アドオン化。固定C4.2の既存モード・出力は変更しない。新モードで (a) 源泉別報告のみ、(b) AC07 VAT置換分除外、(c) AC01 現物給付費用回避配分、(d) 両者併用を区別。名称は明示し合理的に設定可。正式採用ではない。
raw=cash−ss.household−pen.household_cash_delta_trn−replaced。vatnet時は quantity_replaced_price_benefit_trn をrawとVAT配分の双方から除く。既存Ctarget側の−mpc×replacedは変更しない。AC01は既存セルの0.7×in_kind_trnを配分し残差から除く。effective=Σmpc_i×alloc_i+0.72×residual、correction=effective−mpc×raw、既存国内比率・デフレータ・部分調整経路を維持。
相続贈与税の独立MPC経路を維持し、別処理報告列を追加する。計算用残差と表示上の未識別残差を区別し、報告上の分離だけで現金入力や消費式を変えない。源泉別の符号・閉じ・別処理額を明示。年金E/P、配当、基金振替、VAT消費キー、残差MPC既定変更は今回実装不要。既存Claude感度を参照。基金相手方OPEN、DOMESTIC_TRANSFER未採用。
主計算 A/C×既存4経路×SQ/F/N3×2026–2055、固定COMMON_CELLと新併用モードを全720キーで比較。個別AC07/AC01はClaude代表3経路で十分。報告のみモードは計算不変を確認。STAT系は今回未実装と明記し、固定成果維持。年次GDP・財政・C5・29セル・現金源泉別CSV、比較HTML、実行コード、設定、ログ、検証JSONを生成。固定対照の既存列・値一致、可能な既存原本バイト一致、新規報告列は別出力。均一MPC等価、配分＋残差＝raw、源泉閉じ、VAT置換排他、相続別処理の計算不変、SQ/F非対象経路不変、C5恒等、全キー一意を検証。Claude代表結果との差を説明し、数値合わせ禁止。
成果先 work/chatgpt-handoff / handoff/chatgpt-c4-3-household-correction-20261209/ 。固定Commitを発行し事後取得・実バイトSHA256/サイズ照合後に第2段階へ進む。

## 3. 第2段階 共通財政動学
Claudeの後処理コードを再利用し、既存GFS年次行を読む独立アドオン。C4_Fiscal.py等の固定原本を変更しない。固定C4.2入力でClaude代表3経路の結果を再現し、その後C4.3新併用モードの実際のGFS出力を入力として全720キーに適用する。入力の中央行を取得できるよう第1段階のruntimeを保全する。固定列を推測しない。資本復興は別固定系列の代表3経路BACKGROUND/COMPOUNDをGG実験として適用し、C4.3との統合済み扱い禁止。
中央主比較：現行OFF、全額償還（債務ゼロ後余剰資産化）、全額資産化、半々（実験）。既存金利・+1pp/+2pp感度、固定利払い会計と期首ストック基準の動的利払い・受取利息を区別。資産先行取崩は蓄積分のみ、純発行上限29.584兆円を維持し未充当赤字を年次・累積表示。未処分黒字、純債務、債務/GDP、純調達、償還、資産取得/取崩、利払いを出力。既存初期値・利率の仮定を明示し実債務・総発行・満期・SFA実測を捏造しない。金利感度はマクロ再計算ではない。
式はClaude引継ぎ§3に従う。N3内部勘定は参考として分離し、共通勘定の候補と合算しない。内部PB累計差928.1兆円の原因未特定を明示し、無根拠調整・増分接続・内部政策式変更を行わない。GGプールは実験参考、中央とGGの範囲を混同しない。復興公費は固定収支に含まれるため再加算禁止。GDP・税・一次支出は不変。既定OFF維持、黒字処分の正式選択はOwner留保。
固定OFF再現、期首末・純金融取引・純債務恒等、排他、境界、資産下限、発行上限、連結範囲、N3二重計上防止、固定利払い時収支不変、C4.3入力一致を検証。Claude報告810行と検証1620行の範囲差は実際のキー/モードで説明できる範囲のみ記録し、新規全面監査不要。
成果先 work/chatgpt-handoff / handoff/chatgpt-fiscal-dynamics-addon-20261209/ 。年次・累積・代表年比較CSV、HTML、コード・設定・ログ・検証JSON・READMEを生成し独立Commitで保全。

## 4. 実行・引渡し
既存resume/heartbeatを再利用、通常2並列、USE_DRIVE=False、異常時1並列/再開。各段階に固定入力・実行入口を明示した1セルColab Notebookを用意。第2段階は第1段階の固定成果または明示されたruntimeを利用し、不要な再計算を避ける。実行済みコードと成果を直接GitHubへ段階保全し、個別原本SHA256・サイズ一覧、固定Commit事後取得照合、成果リンク、終了コード・所要時間・行数・未接続を報告。ZIP不要。Owner Colab実行は後続、Workでの実計算は今回必須。障害時はコード・チェックポイント・生成済み成果を保全しSTOP範囲を限定する。
## 5. 境界
M20・既存固定成果不変、M19/RP-023 HOLD、RP-024 PENDING、R4保留。正式採用、Acceptance、Finding Close、DecisionLog、Freeze、main統合、政策本文変更、全国実証較正、財政内部勘定全面再構築、UI統合は対象外。本依頼は上記限定実装・実計算・handoff書込みを承認する。追加承認ゲートを作らない。

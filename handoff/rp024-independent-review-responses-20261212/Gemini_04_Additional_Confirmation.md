# SPE RP-024 独立査読の限定確認（補足確認）

SPE RP-024 独立査読の限定確認として、直前ターンで挙げた5文書および対応HTMLに関する補足確認事項（相互参照の整合性・未確認が残る細部・公開前修正の扱い）を整理します。

### 4. 指定5文書間の相互参照および公開前確認ポイント

1. **「お手伝い券」シリーズおよび税担保解説の導線整合**
   - `docs/essays/TaxCollateral_Otetsudai.md`（および `public/docs/essays/TaxCollateral_Otetsudai.html`）から `TaxCollateral_Otetsudai_Kokusai.md`（続編）および `TaxCollateral.md`（大人向け解説）へ、また `docs/essays/TaxCollateral.md` から `TaxCollateral_Otetsudai.md`・`TaxCollateral_Otetsudai_Kokusai.md`・`BetweenGrowthAndDiscipline.md`・`policies/StatusQuo.md` への相互リンクが整理されています。
   - ただし、前報で指摘したとおり `public/docs/essays/TaxCollateral_Otetsudai_Kokusai.html` 側には `**` の未変換および `<strong>` タグの閉じ位置不備が存在するため、シリーズ全体のHTML公開品質を高めるには同HTMLの修正が必要です。
2. **政策提言・施策文書における「試算・前提・未確定論点」の扱い**
   - `policies/NobleShiftPolicies.md`、`proposals/EndOfLifePolicy.md`、`proposals/Unabsorbed_consumption_tax.md` の3文書はいずれも、未確定の制度細部や計算上の仮設定・比喩の限界を明記しており、断定的な表現や根拠のない数値断言を避ける構成となっています。
   - 引き続き、正式採用、原本変更、正式仕様変更、`main` 反映、既存HOLD（M19／RP-023）解除、RP-024ステータス変更、R4計算対象化は行わない前提を維持します。
3. **残る確認上の限定事項**
   - 今回の限定確認ではGoogle Drive上のテキスト抽出ベースで確認可能な範囲を対象としており、32ファイル全件の逐語通読完了や生バイトハッシュの再計算、実機ブラウザレンダリング・画像視覚確認・外部URL疎通確認は実施していません。

以上で、指定5文書および対応HTMLに関する追加確認を完了いたします。

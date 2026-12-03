# SPE｜台湾有事 現行仕様比較・損失設定提案
調査日：2026-12-03
Status: PROPOSAL / NOT ADOPTED
基準main: cd7034983ebf857f7f1b343e87b9d16bdaaef4a0

## 現行仕様
v6 Annexでは2027年紛争GDPショック5%。m8 baselineでは2027年risk_shock 0.05、2028–29年ゼロ。M20固定開発基準のC/P2・D/P2は非採用推計として非労働コア水準に5年線形回復を接続済み。P2は2027年物価率7%、その他の遷移年2%、回復による物価反落なし。

参照:
- [v6 Annex](https://github.com/spe-flatvat/SPE/blob/cd7034983ebf857f7f1b343e87b9d16bdaaef4a0/specifications/SimulationSpecification_v6_Annex.md)
- [m8 baseline](https://github.com/spe-flatvat/SPE/blob/cd7034983ebf857f7f1b343e87b9d16bdaaef4a0/scenarios/m8_baseline.json)
- [M20 Stages](https://github.com/spe-flatvat/SPE/blob/cd7034983ebf857f7f1b343e87b9d16bdaaef4a0/engine/baselines/f-sq-n3-20261130/Stages.json)
- [動学報告](https://github.com/spe-flatvat/SPE/blob/586cceb2a86c66265237a3616b92dc78f506c786/handoff/chatgpt-common-risk-dynamic-20261125/Report.md)
- [回復原票](https://github.com/spe-flatvat/SPE/blob/586cceb2a86c66265237a3616b92dc78f506c786/handoff/chatgpt-common-risk-dynamic-20261125/Recovery_Events.csv)

## 比較
本チャットで検討した交通・電力・通信の復旧、復旧資源競合、資本毀損、代替整備、復旧放棄、非線形回復は、現行紛争イベントの独立変数として明示されていない。阪神・淡路大震災、自衛隊機墜落に伴う停電、世田谷電話局火災は復旧特性の参照候補だが、全国GDP損失への直接校正は未実施。

## 損失規模
|年|残存損失率|580兆円固定換算（兆円）|
|---|---:|---:|
|2027|5%|29|
|2028|4%|23.2|
|2029|3%|17.4|
|2030|2%|11.6|
|2031|1%|5.8|
|2032|0%|0|

累積係数15%、単純換算87兆円。非労働コア係数を初期GDPに適用した参考値であり、実際の反実仮想GDP差ではない。

## 提案
初年度5%を当面維持し、既存固定比較基準を保存する。線形回復の独立感度は L(k)=s*max(0,1-k/n)、累積係数 s*(n+1)/2。初年度5%、換算GDP580兆円の場合：

|回復期間|累積係数|単純換算（兆円）|
|---|---:|---:|
|3年|10%|58|
|5年|15%|87|
|7年|20%|116|
|10年|27.5%|159.5|

初年度損失1–10%も独立感度の候補。実証校正済みの推計ではない。

復旧費用とGDP損失を分離する。実質GDPは共通リスク動学、物価・購買力は価格・家計モデル、資本毀損は資産・供給能力、公共復旧は政府歳出、民間復旧は投資・企業負担、税収減は共通財政、追加債務・利払いは条件付き調達モデル、復旧放棄は長期供給能力に接続する。復旧費用をGDP損失に単純加算しない。復旧投資、代替整備・産業移転、一部復旧放棄を比較候補とする。

## 結論・境界
既存5年回復モデルを再利用し、復旧費用・回復速度・長期残存損失の比較を優先する。初年度5%維持および感度条件は未承認提案。歴史的校正、追加エンジン実行は未実施。M20固定基準、正式仕様、RP-023 HOLD等は変更しない。本書はチャット回答のMarkdown整理版であり、対話型試算は数式と表に置換した。

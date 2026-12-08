"""Build the statistics source map and the model-vs-statistics bridge.
Statistic values are transcribed from the official documents named in Source_Statistics_Map.csv
(retrieved 2026-12-08 through the web-fetch tool; the shell had no route to the sites).
Model values are read from the fixed M20 N3 initialisation JSON and the C4.1 control CSV.
usage: python3 Stats_Bridge.py INIT_JSON C41_ANNUAL_NEG_CSV OUTDIR
"""
import csv, json, sys
from pathlib import Path

init_json, annual_csv, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)

ESRI = "https://www.esri.cao.go.jp/jp/sna/"
S = []  # id, category, item, value, unit, period, publisher, document, url, note
def add(*r): S.append(r)

add("S01","SNA GDP","名目GDP(支出側) 2024年度 第一次年次推計",642.4,"兆円","FY2024","内閣府ESRI","2024年度年次推計(支出側系列等) point_20251208 表","https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/gaiyou/pdf/point_20251208.pdf","実質(2020暦年連鎖)586.9兆円")
add("S02","SNA GDP","名目GDP 2025年度(連鎖2020実質594.8)",672.7,"兆円","FY2025","内閣府ESRI","国民経済計算 トップページ 年次GDP実額(2026-11-16公表時点)","https://www.esri.cao.go.jp/jp/sna/menu.html?vm=r","2025年度 名目前年度比+4.3%、実質+0.9%")
add("S03","SNA GDP","名目GDP 2026年7-9月期(1次速報)",692.7,"兆円(年率)","2026Q3","内閣府ESRI","国民経済計算 トップページ 四半期GDP実額","https://www.esri.cao.go.jp/jp/sna/menu.html?vm=r","実質599.5兆円")
add("S04","SNA 支出","家計最終消費支出 2024年度",329.0,"兆円","FY2024","内閣府ESRI","point_20251208(10億円表 329,004.1から換算)","https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/gaiyou/pdf/point_20251208.pdf","")
add("S05","SNA 支出","民間企業設備 2024年度",119.2,"兆円","FY2024","内閣府ESRI","point_20251208","同上","")
add("S06","SNA 支出","民間住宅 2024年度",27.6,"兆円","FY2024","内閣府ESRI","point_20251208","同上","")
add("S07","SNA 支出","公的固定資本形成 2024年度",32.0,"兆円","FY2024","内閣府ESRI","point_20251208","同上","")
add("S08","SNA 支出","政府最終消費支出 2024年度",129.1,"兆円","FY2024","内閣府ESRI","point_20251208","同上","")
add("S09","SNA 支出","財貨・サービスの輸入 2024年度",147.4,"兆円","FY2024","内閣府ESRI","point_20251208","同上","輸出141.7")
add("S10","SNA 分配","雇用者報酬 2024年度",314.2,"兆円","FY2024","内閣府ESRI","年次推計 分配 bunpai_20251223","https://www.esri.cao.go.jp/jp/sna/data/data_list/kakuhou/files/2024/sankou/pdf/bunpai_20251223.pdf","国民所得452.0に対し69.5%(労働分配率)")
add("S11","SNA 分配","家計可処分所得 2024年度",332.5,"兆円","FY2024","内閣府ESRI","bunpai_20251223","同上","家計貯蓄2.6、貯蓄率0.8%")
add("S12","SNA 分配","財産所得 2024年度(国民所得ベース)",36.3,"兆円","FY2024","内閣府ESRI","bunpai_20251223","同上","企業所得101.6")
add("S13","SNA 家計","家計可処分所得 2025暦年(名目)",337.9,"兆円","CY2025","内閣府ESRI","家計可処分所得・貯蓄率四半期別速報(参考系列) point_kakei_260417","https://www.esri.cao.go.jp/jp/sna/data/sna_ronbun/pdf/point_kakei_260417.pdf","前年比+2.5%")
add("S14","SNA 家計","雇用者報酬 2025暦年",323.1,"兆円","CY2025","内閣府ESRI","同上","同上","前年比+3.7%")
add("S15","SNA 家計","財産所得(純) 2025暦年",33.6,"兆円","CY2025","内閣府ESRI","同上","同上","")
add("S16","SNA 家計","所得・富等に課される経常税 2025暦年",39.2,"兆円","CY2025","内閣府ESRI","同上","同上","前年比+14.6%")
add("S17","SNA 家計","家計最終消費支出 2025暦年(名目)",339.8,"兆円","CY2025","内閣府ESRI","同上","同上","家計貯蓄▲2.6兆円、貯蓄率▲0.8%")
add("S18","SNA 家計","家計可処分所得 2026年4-6月期(年率)",355.2,"兆円","2026Q2","内閣府ESRI","point_kakei_261019","https://www.esri.cao.go.jp/jp/sna/data/sna_ronbun/pdf/point_kakei_261019.pdf","雇用者報酬337.5、財産所得(純)38.9、経常税42.4、消費349.6")
add("S19","国民生活基礎調査","1世帯当たり平均所得金額(2024年所得)",575.2,"万円","2024所得/2025調査","厚生労働省","2025(令和7)年国民生活基礎調査の概況 II-1","https://www.mhlw.go.jp/toukei/saikin/hw/k-tyosa/k-tyosa25/dl/14.pdf","中央値451万円;平均以下61.5%")
add("S20","国民生活基礎調査","稼働所得(うち雇用者所得397.5)",426.2,"万円","2024所得","厚生労働省","同上 II-4 所得の種類別","同上","構成74.1%(雇用者所得69.1%)、公的年金・恩給111.6(19.4%)、財産所得16.0(2.8%)、その他社会保障給付5.8、仕送り・企業年金等15.6")
add("S21","国民生活基礎調査","世帯総数",5505.8,"万世帯","2025/6/5","厚生労働省","同上 I","同上","平均世帯人員2.17(同表)")
add("S22","国民生活基礎調査","所得金額階級別分布 100万円未満/100-200/200-300/300-400/400-500(%)","5.8/12.2/13.5/13.0/9.6","%","2024所得","厚生労働省","同上 図(グラフ読取)","同上","取得ツールが図から読み取った値。モデルのセル分布と100万円刻みで一致")
add("S23","全国家計構造調査","年間収入(総世帯,1世帯当たり)",593.7,"万円","2024(2019:558.4)","総務省統計局","令和6年全国家計構造調査 所得に関する結果 要約(2026-08-28)","https://www.stat.go.jp/data/zenkokukakei/2024/pdf/youyaku0828.pdf","勤め先収入(世帯主)306.9、公的年金89.2、事業・内職61.8")
add("S24","全国家計構造調査","等価可処分所得ジニ係数",0.286,"","2024(2019:0.288)","総務省統計局","同上","同上","相対的貧困率11.3%、貧困線152万円")
add("S25","全国家計構造調査","金融資産残高/負債残高(総世帯)","1527.2/474.2","万円","2024-10末","総務省統計局","同上","同上","金融資産保有世帯中央値728万円")
add("S26","全国家計構造調査","消費支出(総世帯,2024年10・11月平均月額)",251242,"円/月","2024-10,11","総務省統計局","家計収支に関する結果 要約(2025-12-19)","https://www.stat.go.jp/data/zenkokukakei/2024/pdf/youyaku1219.pdf","10-11月のみ。季節性あり。年換算不可")
add("S27","家計調査","勤労者世帯(二人以上) 実収入",653901,"円/月","2025年平均","総務省統計局","家計調査報告(家計収支編)2025年平均 概要","https://www.stat.go.jp/data/kakei/2025np/pdf/summary.pdf","世帯人員3.20、有業1.81、世帯主51.0歳")
add("S28","家計調査","同 可処分所得",532408,"円/月","2025年平均","総務省統計局","同上","同上","非消費支出合計121,493円")
add("S29","家計調査","同 消費支出",346297,"円/月","2025年平均","総務省統計局","同上","同上","")
add("S30","家計調査","同 平均消費性向",65.0,"%","2025年平均","総務省統計局","同上(JIL統計でも確認)","https://www.jil.go.jp/kokunai/statistics/shuyo/0602.html","2024年62.2%、2023年64.4%、2022年64.0%")
add("S31","家計調査","二人以上の世帯 消費支出/総世帯/単身",314001,"円/月","2025年平均","総務省統計局","同上","同上","総世帯259,880、単身173,042")
add("S32","民間給与実態統計","給与総額(民間給与所得者)",247.6479,"兆円","令和7年分","国税庁","令和7年分民間給与実態統計調査結果について","https://www.nta.go.jp/information/release/kokuzeicho/2026/minkan_2026/pdf/01.pdf","給与所得者6,080万人;源泉所得税13.1262兆円(税額割合5.30%);通年勤務5,163万人 平均給与487万円;納税者4,175万人(80.9%)")
add("S33","民間給与実態統計","給与総額/源泉所得税/平均給与",241.4388,"兆円","令和6年分","国税庁","令和6年分民間給与実態統計調査結果について","https://www.nta.go.jp/information/release/kokuzeicho/2025/minkan_2025/pdf/01.pdf","源泉所得税11.1834兆円;給与所得者6,077万人;通年5,137万人 平均478万円")
add("S34","国税","所得税(決算)",25.25652,"兆円","FY2025決算","財務省","令和7年度租税及び印紙収入決算額調","https://www.mof.go.jp/tax_policy/reference/account/r2025.pdf","源泉20.54、申告4.72;法人税21.74499;消費税26.02775;相続税3.859;租税及印紙収入計84.22(租税83.17)")
add("S35","国税","所得税/法人税/消費税(決算)","21.2/17.9/25.0","兆円","FY2024決算","財務省・総務省","令和6年度決算(国税・地方税の税収内訳)","https://www.soumu.go.jp/main_sosiki/jichi_zeisei/czaisei/czaisei_seido/150790_04.html","国税計78.55")
add("S36","地方税","個人住民税(決算)",13.774,"兆円","FY2024決算","総務省","同上 税収内訳","同上","地方税計46.27(特別法人事業譲与税除く)、地方法人二税8.83、地方消費税6.91、固定資産税9.99")
add("S37","社会保険","社会保険料(予算ベース) 被保険者拠出/事業主拠出",80.3,"兆円","FY2024予算","厚生労働省","社会保障の給付と負担の現状(2024年度予算ベース)","https://www.mhlw.go.jp/content/12600000/001416067.pdf","被保険者42.5、事業主37.7;2025年度82.2(43.5/38.8)")
add("S38","MPC文献","特別定額給付金の限界消費性向(月次家計調査・自治体支給時期差)",0.10,"","2020","経済産業研究所","RIETI DP 21-J-022","https://www.rieti.go.jp/jp/publications/dp/21j022.pdf","10%程度。流動性制約世帯割合≒13%との整合を指摘")
add("S39","MPC文献","特別定額給付金の消費への使用割合(家計簿アプリ)","0.06-0.27","","2020","マネーフォワードラボ他","RIETI Special Report 135","https://www.rieti.go.jp/jp/special/special_report/135.html","指標の定義により6%〜27%")
add("S40","MPC文献","定額給付金(2009)による消費増加割合",0.328,"","2009","内閣府","定額給付金に関連した消費等に関する調査","https://www5.cao.go.jp/keizai3/kyufukin.html","定額給付金受取総額に対する割合。子のいる世帯33.8%、いない世帯27.3%")
add("S41","MPC文献","定額給付金等の先行研究のMPC",0.25,"","複数","大和総研","限界消費性向(2025-04-16)","https://www.dir.co.jp/report/research/economics/japan/20250416_025040.pdf","先行研究は0.2〜0.3程度が多い(中央値の目安として0.25)。コロナ後に低下した可能性にも言及")
add("S42","賃金弾性","実質賃金の労働生産性に対する弾性値(OLS/FE,水準)","0.604/0.623","","企業・事業所ミクロ","森川正之(RIETI/機械振興協会)","JIL「生産性と実質賃金」(2026) 表1","https://www.jil.go.jp/institute/zassi/backnumber/2026/special/pdf/011-018.pdf","5年変化率でも0.612/0.626。マクロでは交易条件悪化・労働分配率低下等で乖離")
add("S43","賃金弾性","マクロの平均賃金と労働生産性の連動(デカップリング無し)","定性","","マクロ","RIETI DP 25-J-023","同上","https://www.rieti.go.jp/jp/publications/dp/25j023.pdf","中位賃金は乖離。弾性値の数値は未抽出")

with open(out / "Source_Statistics_Map.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["id","category","item","value","unit","reference_period","publisher","document_or_table","url","note"])
    w.writerows(S)

# ---- model side
d = json.load(open(init_json))
h = d["household"]; st = h["stats"]; cells = h["income_cells"]; cfg = d["config"]
pop = d["trajectory"][0]["population"]; hs = st["mean_household_size"]; upl = cfg["income_scale"]
cnt = pop/hs; Sx = sum(c["share"] for c in cells)
gross = sum(cnt*c["share"]*c["income_yen"]*upl for c in cells)/1e12
prem = oldt = loc = di_cons = 0.0
for c in cells:
    q = c["quintile"]; nh = cnt*c["share"]
    cov = (st["paid_per_2000"][q]-st["amount_unknown_per_2000"][q])/2000
    prem += nh*st["observed_premium_total_yen"][q]*cov*upl
    oldt += nh*st["income_tax_mean_paid_yen"][q]*st["income_tax_paid_per2000"][q]/2000
    loc += nh*st["local_tax_mean_paid_yen"][q]*st["local_tax_paid_per2000"][q]/2000
prem, oldt, loc = prem/1e12, oldt/1e12, loc/1e12
di = gross-oldt-loc-prem
mean_income = sum(c["share"]*c["income_yen"] for c in cells)/Sx
hw_mpc = sum(c["share"]*c["mpc"] for c in cells)/Sx
iw_mpc = sum(c["share"]*c["income_yen"]*c["mpc"] for c in cells)/sum(c["share"]*c["income_yen"] for c in cells)
elig = [c for c in cells if c["income_yen"]*upl <= 5e6]
el_mpc = sum(c["share"]*c["mpc"] for c in elig)/sum(c["share"] for c in elig)
apc_iw = sum(c["share"]*c["income_yen"]*c["apc"] for c in cells)/sum(c["share"]*c["income_yen"] for c in cells)

rows = {(r["condition"], r["mode"], r["policy"], int(r["year"])): r for r in csv.DictReader(open(annual_csv))}
n3 = rows["C","COMMON_05","N3",2026]; sq = rows["C","COMMON_05","SQ",2026]
f = lambda r,k: float(r[k])

B = []
def b(i, item, model, stat, unit, stat_id, concept, reading):
    ratio = None if stat in (None,"") else model/stat
    B.append([i,item,round(model,4),stat,unit,stat_id,"" if ratio is None else round(ratio,4),concept,reading])

b("B01","名目GDP(2026,モデル初期値)",f(sq,"nominal_gdp_trn"),672.7,"兆円","S02","モデル2026 vs 実績FY2025","実績より約11%低い。実質は別基準(下記B02)")
b("B02","実質GDP(2026,モデル初期値)",f(sq,"real_gdp_trn"),594.8,"兆円","S02","価格基準が異なり厳密比較不可(実績は2020暦年連鎖)","実質は-2.5%差、名目差の主因は価格水準(B03)")
b("B03","暗黙デフレーター(2026)",f(sq,"implicit_price"),672.7/594.8,"指数","S02","モデルは2026=1.0345起点、実績は2020=1基準で1.131","連鎖基準差に注意。名目アンカーのみ比較対象")
b("B04","租税収入合計(国+地方)",f(sq,"tax_revenue_trn"),83.17+46.27,"兆円","S34+S36","実績=国税FY2025決算83.17+地方税FY2024 46.27(年度ずれ)","水準は+6%だがGDP比は実績19.8%に対しモデル22.9%")
b("B05","所得税+個人分(モデルincome_tax)",f(sq,"income_tax"),25.2565+13.774,"兆円","S34+S36","国所得税+個人住民税","-10%")
b("B06","法人関係税(モデルcorporate_tax)",f(sq,"corporate_tax"),21.745+8.83,"兆円","S34+S35","国法人税+地方法人二税(特別法人事業税等は除く)","+22%")
b("B07","消費税(モデルconsumption_tax)",f(sq,"consumption_tax"),26.0278+6.91,"兆円","S34+S36","国消費税+地方消費税","+1.6%")
b("B08","家計資源(SQ/F, 0.6×名目GDP)",f(sq,"household_resource_nominal_trn"),337.9,"兆円","S13","SNA家計可処分所得(2025暦年)","SQ/Fの0.6固定は現行SNAの家計可処分所得/GDP比(約0.52)より高い")
b("B09","家計消費の実質プロキシ(0.6×実質GDP)",f(sq,"consumption_real_trn"),339.8,"兆円","S17","SNA家計最終消費(2025暦年,名目)","基準・名目実質が異なる。比率は下のB10で比較")
b("B10","household_income_share(0.6)",0.6,332.5/642.4,"比率","S11/S01","SNA家計可処分所得/名目GDP(FY2024)","実績0.518。雇用者報酬/GDP=0.489、家計消費/GDP=0.512")
b("B11","N3セル合成世帯所得(総額, 所得年2024×uplift1.04)",gross,5.752*5505.8/100,"兆円","S19+S21","国民生活基礎調査 平均×世帯総数=316.7(uplift前)","uplift前317.1と一致。1.04倍後は329.8")
b("B12","N3セル平均所得(uplift前, 円)",mean_income,5752000,"円","S19","国民生活基礎調査平均","ほぼ一致(-0.2%)")
b("B13","N3セル平均所得(uplift後) vs 全国家計構造調査",mean_income*upl,5937000,"円","S23","年間収入(総世帯)593.7万円(所得年2024)","uplift後は+0.6%で一致。2026年へ橋渡しした値ではなく2024統計の別定義に近い")
b("B14","N3旧国税(世帯・所得税)",oldt,13.1262,"兆円","S32","国税庁 源泉所得税(給与のみ)","モデルは世帯全体(年金・事業等含む)のため+16%程度は整合的。国税所得税計25.3に対しては約60%")
b("B15","N3旧地方税(世帯)",loc,13.774,"兆円","S36","個人住民税(決算)","79%。高所得層の過少捕捉が示唆される")
b("B16","N3保険料(被保険者側・世帯)",prem,42.5,"兆円","S37","被保険者拠出(予算ベース,2024)","74%。事業主拠出37.7兆円は世帯所得に含まれない(SNAの雇用者報酬には含まれる)")
b("B17","N3世帯可処分所得(所得-旧国税-旧地方税-保険料)",di,337.9,"兆円","S13","SNA家計可処分所得","概念差大(帰属家賃・混合所得・財産所得・現物給付除外など)。81%")
b("B18","N3セル平均消費性向(所得加重)",apc_iw,0.65,"比率","S30","家計調査 勤労者世帯 平均消費性向(2025)","N3セルAPCの所得加重0.69 vs 0.65")
b("B19","N3 MPC(世帯加重)",hw_mpc,0.72,"比率","モデルgeneric_mpc","N3の人口経路(GDP)も generic_mpc=0.72を使用。セルMPCは入力データにあるが世帯帰着モジュール側のみ","セル値(参考): 世帯加重0.70、所得加重0.58、5百万円以下0.84。GDP経路には未反映")
b("B20","N3 MPC(5百万円以下の減免対象セル)",el_mpc,0.72,"比率","モデルgeneric_mpc","同上","セル値は参考。GDP経路は0.72一律のため低所得セルの高MPCは消費誘発に反映されていない")
b("B21","賃金プロキシ(2026,万円)",f(sq,"nominal_wage_proxy_man"),247.6479/0.608,"万円","S32","給与総額/給与所得者数(6,080万人)=407万円","通年勤務者平均487万円ではなく全給与所得者の1人当たり総額に相当")
b("B22","N3世帯数(百万)",f(n3,"modeled_households")/1e6,55.058,"百万世帯","S21","国民生活基礎調査 世帯総数","モデルは人口÷2.22、調査の平均世帯人員は2.17")
b("B23","条件付債務/名目GDP(2026,%)",f(sq,"conditional_debt_pct_gdp"),None,"%","","名目GDP分母が約11%低いため比率が過大側。分母を672.7にすると約{:.1f}%".format(f(sq,"conditional_debt")/672.7*100),"債務スタックは別系統。参考値")

with open(out / "Model_vs_Statistics_Bridge.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["id","item","model_value","statistic_value","unit","stat_ids","ratio_model_over_stat","concept_note","reading"])
    w.writerows(B)
json.dump(dict(gross_income_trn=gross, premium_trn=prem, old_national_tax_trn=oldt, old_local_tax_trn=loc,
               disposable_trn=di, mean_income_yen=mean_income, mpc_household_weighted=hw_mpc,
               mpc_income_weighted=iw_mpc, mpc_eligible_5m=el_mpc, apc_income_weighted=apc_iw,
               households=cnt, uplift=upl), open(out / "N3_Cell_Aggregates.json", "w"), indent=1)
print(len(S), "statistics;", len(B), "bridge rows")

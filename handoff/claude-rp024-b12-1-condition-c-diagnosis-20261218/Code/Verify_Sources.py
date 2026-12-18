"""固定原本の該当箇所を、固定Commitのblobから行番号付きで抽出して Source_Correspondence.csv を作る。
使い方: python3 -I Verify_Sources.py <gitリポジトリ> <出力CSV>
リポジトリは読み取りのみ（git show）。"""
import subprocess, sys, csv
REPO, OUT = sys.argv[1], sys.argv[2]
M20 = "6ffd83bb2ce4944ea59690b63e93aca1f6826c40"; MAIN = "792e9d9012a844f50e1433d29ca0393c601a700f"
B9 = "9ce5e961a153a96f6ee30fc6cec694d63d44e377"; B105 = "e841d10f4fe7cec66b3bd996be29101a9c3ab445"
B113 = "8e3ac9bd030403e68df8d290a34cbf175df55be1"; B115 = "15845e17ac8a7af3274d75662b5246eadc05a52d"
GD = "d00008405a6d0f133a56aed5e5765ba052951100"; B12R = "75d44b8a2160717446a6e89774c4c05819fb66ab"
RT = "handoff/chatgpt-common-labor-national-statistics-connection-20261123/BASE_SQ_UNCHANGED/Resolved_Common_Runtime_BASE_SQ_REPLAY.py.txt"
B101 = "handoff/rp024-b10-1-growth-capital-model-20261216/"; B101R = "handoff/rp024-b10-1-growth-capital-model-request-20261216/Request.md"
B9D = "handoff/rp024-b9-integrated-full-series-20261216/"; B113D = "handoff/rp024-b11-3-capital-reproduction-20261217/"
GDD = "handoff/claude-rp024-gdp-structure-diagnosis-20261215/"
ITEMS = [
 ("S01","条件Cの位置づけ（外生成長経路の設定）",MAIN,"policies/StatusQuo.md","外生的な成長経路の設定であり、各政策の実現GDP成長率をあらかじめ固定するものではない","経路名−0.5%/+1%は外生設定。各政策の実現成長率の固定ではない"),
 ("S02","旧ランタイムの非労働成長更新式（M20）",M20,RT,"nonlabor_factor*=1+p['base_growth']-risk","旧コア=コア基準×非労働係数×(労働/基準)^0.65。リスクは成長率から恒久控除（LEVEL連結＝条件A系）"),
 ("S03","旧ランタイムの労働弾性0.65",M20,RT,"next_coreY=coreY_anchor*nonlabor_factor*(labor/labor_anchor)**p['labor_response']","旧コアの乗法構造（資本項なし）"),
 ("S04","旧ランタイムの資本はコアの会計導出",M20,RT,"coreK=","資本=capital_ratio×コア（生産関数の入力ではない）。GDP構造診断S03と一致"),
 ("S05","旧ランタイムの位置づけ（未較正）",M20,RT,"UNCALIBRATED","M20動的段は『PARTIAL/UNCALIBRATED/NON-CANONICAL』の注記付き"),
 ("S06","Claude GDP構造診断: 資本寄与は非労働成長に一括",GD,GDD+"Report.md","資本の寄与は分離できない","B9以前は非労働成長(外生)に資本深化もTFPも一括。B10で資本を明示化した後との重なりの論点"),
 ("S07","Claude GDP構造診断: 接続一覧S03",GD,GDD+"Results/Connection_Inventory.csv","資本蓄積→成長の経路はコアに存在しない","同上（接続一覧）"),
 ("S08","B9: C経路は毎年コアを非労働経路から再設定",B9,B9D+"Capacity.py","C paths reset the production core from the nonlabor path each year","Cの非労働係数は経路から毎年再構成（リスク恒久控除なし）"),
 ("S09","B10-1依頼: 旧成長率の重複適用禁止・対応の明示",B105,B101R,"旧成長率を新生産関数に重複適用しない","依頼文は『外生非労働成長の再解釈が必要なら旧経路との対応と差を明示』を要求"),
 ("S10","B10-1: 技術係数の更新（供給式に一度適用）",B105,B101+"Growth.py","self.technology *= 1. + self.options[\"b10_technology_growth\"]","技術水準=(1+g)^(t−2026)。年次更新は期首（2027年から）"),
 ("S11","B10-1: 供給能力式",B105,B101+"Growth.py","INITIAL_OUTPUT * self.technology * disruption","580×技術×攪乱×((K−損傷)/K0)^0.35×労働指数^0.65"),
 ("S12","B10-1: 資本弾性0.35・初期K・減耗（暫定）",B105,B101+"Growth.py","CAPITAL_ELASTICITY = .35","B10値: 弾性0.35、初期K=3×580、減耗5%"),
 ("S13","B10-1: 経路年率を技術水準変化率へ移した",B105,B101+"Run.py","b10_technology_growth","C/−0.5%→−0.005、C/+1%→+0.01"),
 ("S14","B10-1報告: 経路の移し替えと旧コア残置",B105,B101+"Report.md","旧非労働経路の年率を共通の技術水準変化率へ移した","『旧コアを既存の需要参照に残し、供給式には技術水準を一度適用』"),
 ("S15","B10-1報告: 労働0.65と資本0.35は暫定",B105,B101+"Report.md","いずれも暫定パラメータ","弾性・初期K・減耗は暫定。資金代理の定量妥当性には追加検証が必要"),
 ("S16","B10-1報告: TFP内生化・需要ヒステリシス等は未実施",B105,B101+"Report.md","TFPの内生化","未実施事項の明記"),
 ("S17","B11-3: 外生成長・技術・労働の設定を継承",B113,B113D+"Report.md","外生成長・技術・労働の設定","B11-3は外生成長・技術・労働の設定を変更していない"),
 ("S18","B11-3: A互換は固定旧需要コアと経路選択を維持",B113,B113D+"Report.md","A互換はコード上の固定旧需要コアと経路選択を維持した","A実計算は今回対象外"),
 ("S19","B11-5: Cの平時はF1修正の対象外（A/N3のみ置換）",B115,"handoff/rp024-b11-5-corrected-integration-20261218/Report.md","72系列","B11-4の64系列にF1修正A/N3 8系列を接合"),
 ("S20","B12-1依頼書",B12R,"handoff/rp024-b12-1-condition-c-diagnosis-request-20261218/Request.md","580","算術参照『580×0.995^29』は説明用のみ（期待値・合否基準ではない）"),
]
rows = []
for sid, topic, commit, path, needle, reading in ITEMS:
    try:
        txt = subprocess.run(["git", "-C", REPO, "show", f"{commit}:{path}"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
        lines = txt.splitlines(); hits = [i + 1 for i, l in enumerate(lines) if needle in l]
        rows.append(dict(id=sid, topic=topic, commit=commit, path=path, needle=needle, found=bool(hits), first_line=hits[0] if hits else "", hit_count=len(hits), reading=reading))
    except subprocess.CalledProcessError as e:
        rows.append(dict(id=sid, topic=topic, commit=commit, path=path, needle=needle, found=False, first_line="", hit_count=0, reading=reading + "（取得失敗: " + e.stderr.decode()[:80].strip() + "）"))
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(sum(r["found"] for r in rows), "/", len(rows), "found")
for r in rows:
    if not r["found"]: print("NOT FOUND", r["id"], r["path"])

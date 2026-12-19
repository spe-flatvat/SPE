"""Update the fixed B10 comparison UI using only static B11 CSV data."""
import argparse
import json
from pathlib import Path
import re

from Analyze import read, num
from Fetch import ROUTES
from Integrate import RISKS
from Run import OFF, IMPROVED

MODELS={
    OFF:"B11 一律納入（比較基準）",
    IMPROVED:"B11 更新投資優先（条件付き候補）",
    "B10":"B10-5 政策準拠・固定",
    "B10ON":"B10-5 有限追加発行診断・固定",
    "B9":"B9 固定参考",
    "B112":"B11-2 ケース7・限定範囲",
    "B113":"B11-3 更新投資優先・限定範囲",
}
FIELDS={
    "real_gdp_trn":["実質GDP","実質兆円"],
    "nominal_gdp_trn":["名目GDP","名目兆円"],
    "consumption_real_trn":["実現消費","実質兆円"],
    "household_real_resources":["家計実質資源","実質兆円相当"],
    "capital_close":["期末生産資本","実質兆円"],
    "capital_retention":["資本残存率","倍"],
    "formation":["実現資本形成","実質兆円"],
    "depreciation":["資本減耗","実質兆円"],
    "net_formation":["純資本形成","実質兆円"],
    "formation_cfc":["形成／減耗","倍"],
    "formation_gdp":["形成／当年GDP","比率"],
    "depreciation_gdp":["減耗／当年GDP","比率"],
    "allocation_transfer":["消費から更新投資への振替","実質兆円"],
    "desired_real_trn":["希望需要","実質兆円"],
    "supply_potential_real_trn":["供給上限","実質兆円"],
    "unmet_demand_real_trn":["未充足需要","実質兆円"],
    "supply_binding":["供給拘束","0/1"],
    "price_index":["GDPデフレーター","2026年＝100"],
    "inflation_pct":["実現インフレ率","%"],
    "tax_revenue_trn":["税収","名目兆円"],
    "gg_pb":["一般政府PB","名目兆円"],
    "central_interest_paid":["中央利払い","名目兆円"],
    "central_debt":["条件付き中央債務","名目兆円"],
    "central_uncovered_need":["中央未充当","名目兆円"],
    "ordinary_issuance":["通常発行","名目兆円"],
    "supplemental_issue":["追加復旧純発行","名目兆円"],
    "work_units":["復旧施工量","実質施工単位"],
    "backlog_real_trn":["残工事","実質兆円"],
}


def serialize(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")


def build(out,template):
    scripts=[]
    for route in ROUTES:
        for mode in MODELS:
            data=[]
            for risk in RISKS:
                f=out/"Annual"/f"{route}__{mode}__{risk}.csv"
                for r in read(f) if f.exists() else []:
                    data.append([r["condition"],r["path"],r["risk_case"],r["policy"],int(r["year"]),
                         r.get("converged")=="True",*[num(r,n) for n in FIELDS]])
            name=f"Data_{route}__{mode}.js"
            (out/name).write_text(f'SPE[{serialize(route)}][{serialize(mode)}]={serialize(data)};\n',encoding="utf-8")
            scripts.append(f'<script src="{name}"></script>')
    src=template.read_text(encoding="utf-8")
    src=src.replace("B10-5 政策比較","B11-4 納入方式比較").replace("RP-024 B10-5 ·","RP-024 B11-4 ·")
    options="".join(f'<option value="{k}">{v}</option>' for k,v in MODELS.items())
    src=re.sub(r'(<select id="version">).*?(</select>)',lambda m:m[1]+options+m[2],src,flags=re.S)
    src=src.replace('<label>比較指標<select id="metric"></select></label>',"""
<label>比較指標<select id="metric"></select></label>
<label>表示値<select id="basis"><option value="level">絶対水準</option>
<option value="uniform">一律納入との差</option><option value="b10">固定B10との差</option>
<option value="b9">固定B9との差</option><option value="own">同施策平時との差</option>
<option value="sq">共通SQ平時との差</option></select></label>
<label><input id="cumulative" type="checkbox">年次差の累積</label>
""")
    details="""
<section><h2>計算の範囲</h2>
<p>B11の資金枠は仮設です。更新投資優先は条件付き候補で、正式較正・採用や政策優劣の判定には使えません。
資産別サービス、資金源、消費の財別置換、VAT課税ベースと配分閉鎖、翌期消費行動は未識別または未接続です。
B10有限追加発行は独立した固定診断です。条件付き中央債務は残高、中央未充当は当年の未充足額です。
B11-2/3は限定範囲です。未計算・適用外はN/A、未収束値は参考として表示します。</p>
<p><a id="csv">表示系列の年次CSV</a> ／ <a href="Series_Summary.csv">回復・累積差集計</a> ／
<a href="Provenance.csv">実行・再利用の内訳</a> ／ <a href="Report.md">報告</a></p>
</section></main>
"""
    src=re.sub(r'<section><h2>計算の範囲</h2>.*?</section></main>',lambda _:details,src,flags=re.S)
    init={r:{} for r in ROUTES}
    src=re.sub(r'<script>const SPE=\{\};</script>\s*(?:<script src="Data_[^"]+"></script>\s*)+',
               lambda _:f'<script>const SPE={serialize(init)};</script>\n'+"\n".join(scripts)+"\n",src)
    src=re.sub(r'^const fields=.*?;$',lambda _:f'const fields={serialize(FIELDS)};',src,flags=re.M)
    keeps=("mode","condition","path","risk_case","policy","signed_own_bg","loss_only","signed_sq_bg",
           "signed_bg_level_vs_sq","signed_level_vs_b9","signed_bg_level_vs_b9","signed_crisis_gap_change_vs_b9",
           "physical_clear_year","gdp_recovery_year","household_recovery_year","fiscal_recovery_year")
    summaries=[{k:r.get(k) for k in keeps} for r in read(out/"Series_Summary.csv")]
    src=re.sub(r'^const summaries=.*?;$',lambda _:f'const summaries={serialize(summaries)};',src,flags=re.M)
    src=src.replace('  const series={}, labels={}, colors={}, dashes={};','''  const series={}, labels={}, colors={}, dashes={};
  const basis=el("basis").value;
  el("cumulative").disabled=basis==="level";
  const cumulative=basis!=="level"&&el("cumulative").checked;
  function adjusted(rr,policy,event){
    if(basis==="level")return rr;
    let refmode=({uniform:"B113_uniform",b10:"B10",b9:"B9"})[basis]||mode;
    let refrisk=basis==="own"||basis==="sq"?"BACKGROUND":event;
    let refpolicy=basis==="sq"?"SQ":policy;
    const reference=new Map((SPE[route][refmode]||[]).filter(r=>r[2]===refrisk&&r[3]===refpolicy).map(r=>[r[4],r[field]]));
    let total=0, complete=true;
    return rr.map(r=>{
      const v=r[field], b=reference.get(r[4]), out=r.slice();
      if(!Number.isFinite(v)||!Number.isFinite(b)){complete=false;out[field]=null;return out;}
      const diff=v-b;total+=diff;out[field]=cumulative?(complete?total:null):diff;return out;
    });
  }''')
    src=src.replace('series[id]=rr;', 'series[id]=adjusted(rr,policy,event);')
    src=src.replace('  const [title,unit]=fields[metric.value];','''  const [title,baseUnit]=fields[metric.value];
  const unit=cumulative?baseUnit+"・年":baseUnit;''')
    src=src.replace('title+"（"+unit+"）"','title+(basis==="level"?"":" — "+el("basis").selectedOptions[0].textContent)+(cumulative?"・累積":"")+"（"+unit+"）"')
    src=src.replace('el("csv").href=["OFF","ON","B9"].includes(mode)?"Annual_"+route+"_"+mode+".csv":"Representative.csv";',
        'el("csv").href=shown?"Annual/"+route+"__"+mode+"__"+risk+".csv":"Provenance.csv";')
    (out/"Comparison.html").write_text(src,encoding="utf-8")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--template",type=Path,required=True)
    a=p.parse_args()
    build(a.out,a.template)

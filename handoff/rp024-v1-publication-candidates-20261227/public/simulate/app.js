"use strict";
const byId = id => document.getElementById(id);
const form=byId("controls"), policy=byId("policy"), condition=byId("condition"), risk=byId("risk");
const run=byId("run"), stop=byId("stop"), status=byId("status"), elapsed=byId("elapsed");
const config=byId("config"), configDownload=byId("config-download");
let release, catalog, standards, current, preview, lastRows=[], generation=0;
const growth=byId("growth"),share=byId("share"),restore=byId("restore");
const fRelief=byId("f-relief"),n3Corporate=byId("n3-corporate");
const controls=[policy,condition,risk,byId("group"),growth,share,fRelief,n3Corporate,restore];
function policyInputs() {
  for (const [control, route] of [[fRelief, "F"], [n3Corporate, "N3"]]) {
    control.disabled = policy.value !== route;
    byId(control.id + "-label").hidden = control.disabled;
    if (control.disabled) control.value = "";
  }
}
const inputs=()=>({growth:growth.value,share:share.value,fRelief:fRelief.value,n3Corporate:n3Corporate.value});
const rawUrls=new Set();
function discard() {
  urls.splice(0).forEach(URL.revokeObjectURL);
  rawUrls.forEach(URL.revokeObjectURL);rawUrls.clear();
  for(const id of ["downloads","rows","delta-rows","diagnostics","comparison","final-value","result-config"])byId(id).replaceChildren();
  for(const id of ["config-download","annual-download","delta-download"]){byId(id).hidden=true;byId(id).removeAttribute("href");}
  byId("out").hidden=true;lastRows=[];
  const canvas=byId("chart");canvas.width=0;canvas.height=0;
}
const urls=[];
const format=new Intl.NumberFormat("ja-JP",{maximumFractionDigits:3});
const display=value=>value!==null&&value!==undefined&&value!==""&&Number.isFinite(Number(value))?format.format(Number(value)):"—";
const selected=()=>catalog?.cases.find(item=>item.policy===policy.value && item.growth===condition.value && item.risk===risk.value && item.group===byId("group").value);
const specs = new Map();
function specFor(id) {
  if (!specs.has(id)) {
    const task = SPERelease.json(release, "specs/" + id + ".json");
    specs.set(id, task);
    task.catch(() => specs.delete(id));
  }
  return specs.get(id);
}
async function refresh() {
  const seq=++generation,item=selected();
  policyInputs();
  preview=undefined;run.disabled=true;

  if(current)return;
  if(!item){
    byId("selection").textContent="この組合せに対応する公開標準はありません。100%配分の感度は年率−0.5%の平時と複合リスクに限ります。";
    config.textContent="";
    return;
  }
  byId("growth-standard").textContent=(Number(item.growth)*100).toString()+"%";
  growth.placeholder=(Number(item.growth)*100).toString();

  share.disabled=!["TAIWAN","NANKAI","COMPOUND"].includes(item.risk);
  if(share.disabled)share.value="";
  try {
    const spec=await specFor(item.id);
    if(seq!==generation||current)return;
    preview=Experiment.apply(item,spec,inputs());
    byId("selection").textContent=preview.altered?"利用者改変ケース。選択した公開標準と比較します。":"公開標準設定";
    config.textContent=JSON.stringify({engine:catalog.engine,caseId:item.id,overrides:preview.overrides,...preview.launch},null,2);
    run.disabled=false;
  }catch(error){
    if(seq===generation&&!current){byId("selection").textContent="設定を読み込めません。入力を選び直すか、再読込してください。 "+error.message;config.textContent="";}
  }
}
function rawDownload(name,bytes) {
  const button=document.createElement("button");button.type="button";button.textContent=name;
  button.onclick=()=>{
    const link=document.createElement("a"),url=URL.createObjectURL(new Blob([bytes],{type:"text/csv"}));
    rawUrls.add(url);link.href=url;link.download=name;link.click();
    setTimeout(()=>{if(rawUrls.delete(url))URL.revokeObjectURL(url);},1500);
  };
  byId("downloads").append(button);
}
function compare(data) {
  const reference=standards?.engine===data.engine&&standards.cases[data.caseId];
  if(!data.result.complete||!reference){
    byId("comparison").textContent="同じ基準ケースの検証済み標準との差は未表示です。";
    return;
  }
  byId("comparison").textContent="選択した施策・リスク・経済条件の公開標準との差";
  const fields=["real","nominal","disposable","debt"];
  const csv=["year,delta_real_GDP_trn,delta_nominal_GDP_trn,delta_household_disposable_trn,delta_government_debt_trn"];
  const refs=new Map(reference.rows.map(row=>[row.year,row]));
  for(const row of data.result.rows){
    const base=refs.get(row.year);
    if(!base)continue;
    const values=fields.map(k=>row[k]===""||row[k]==null||base[k]===""||base[k]==null?"":Number(row[k])-Number(base[k]));
    if(row.year===2055) byId("comparison").append(
      "。2055年の差（兆円） 実質GDP "+display(values[0])+"、名目GDP "+display(values[1])+
      "、家計可処分所得 "+display(values[2])+"、政府債務 "+display(values[3])+"。");
    csv.push([row.year,...values].join(","));
    const tr=document.createElement("tr");
    [row.year,...values].forEach((v,i)=>{const td=document.createElement("td");td.textContent=i?display(v):v;tr.append(td);});
    byId("delta-rows").append(tr);
  }
  save(byId("delta-download"),data.caseId+"-delta.csv",csv.join("\n")+"\n","text/csv");
}
function save(node,name,bytes,type){
  const link=node||document.createElement("a");
  const url=URL.createObjectURL(new Blob([bytes],{type}));
  urls.push(url);link.href=url;link.download=name;link.hidden=false;
  if(!node){link.textContent=name;byId("downloads").append(link);}
}
function graph(rows) {
  const canvas=byId("chart"), width=canvas.clientWidth, height=canvas.clientHeight;
  if(!width||!height||!rows.length)return;
  const ctx=canvas.getContext("2d"), scale=devicePixelRatio||1;
  canvas.width=width*scale;canvas.height=height*scale;ctx.scale(scale,scale);
  const values=rows.flatMap(row=>[Number(row.real),Number(row.nominal)]).filter(Number.isFinite);
  if(!values.length)return;
  const min=Math.floor(Math.min(...values)/100)*100,max=Math.ceil(Math.max(...values)/100)*100||100;
  const range=max-min||100,left=48,right=width-18,bottom=height-25,top=14;
  ctx.font="12px system-ui";
  for(let tick=0;tick<=4;tick++){
    const y=bottom-(bottom-top)*tick/4;
    ctx.strokeStyle="#c9d9d4";ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(right,y);ctx.stroke();
    ctx.fillStyle="#38504b";ctx.fillText(format.format(min+range*tick/4),0,y+3);
  }
  const x=index=>left+(right-left)*index/Math.max(1,rows.length-1);
  ctx.fillText(rows[0].year,left,bottom+18);
  ctx.fillText(rows.at(-1).year,right-25,bottom+18);
  for(const [field,color] of [["real","#13726a"],["nominal","#9c4f19"]]){
    ctx.strokeStyle=color;ctx.lineWidth=2;ctx.beginPath();
    let connected=false;
    rows.forEach((row,i)=>{
      if(row[field]===null||row[field]===""||!Number.isFinite(Number(row[field]))){connected=false;return;}
      const y=bottom-(bottom-top)*(Number(row[field])-min)/range;
      if(connected)ctx.lineTo(x(i),y);else ctx.moveTo(x(i),y);
      connected=true;
    });
    ctx.stroke();
  }
}
function finish(job,label){
  if(current!==job)return;
  clearInterval(job.timer);job.worker.onmessage=null;job.worker.onerror=null;job.worker.terminate();current=undefined;
  for(const input of controls)input.disabled=false;
  share.disabled=!["TAIWAN","NANKAI","COMPOUND"].includes(risk.value);
  policyInputs();
  status.textContent=label;stop.disabled=true;run.textContent="最初から実計算";run.disabled=!selected();
}
stop.onclick=()=>{if(current){finish(current,"中断しました。");discard();}};
restore.onclick=()=>{growth.value="";share.value="";fRelief.value="";n3Corporate.value="";refresh();};
growth.oninput=refresh;
form.onchange=event=>{if(event.target!==growth)refresh();};
async function delivery() {
  if (!navigator.serviceWorker) throw Error("HTTPSまたはlocalhostで開いてください");
  const service = navigator.serviceWorker;
  let timer, listener;
  try {
    await Promise.race([
      (async () => {
        await service.register("verified-runtime.js", {updateViaCache: "none"});
        await service.ready;
        if (service.controller) return;
        await new Promise(resolve => {
          listener = () => { if (service.controller) resolve(); };
          service.addEventListener("controllerchange", listener);
          listener();
        });
      })(),
      new Promise((_, reject) => {
        timer = setTimeout(() => reject(Error("配信の初期化がタイムアウトしました")), 15000);
      })
    ]);
  } finally {
    clearTimeout(timer);
    if (listener) service.removeEventListener("controllerchange", listener);
  }
}
let starting = false;
form.onsubmit=async event=>{
  event.preventDefault();
  const item=selected();
  if(!item||current||starting||!preview)return;
  starting=true;
  status.textContent="配信の初期化中";
  try { await delivery(); }
  catch(error) {
    status.textContent="実行停止。再試行できます。 " + error.message;
    return;
  } finally { starting=false; }
  if(item!==selected()||current||!preview)return;
  const requested=inputs();
  const started=performance.now();
  discard();
  run.disabled=true;stop.disabled=false;
  for(const input of controls)input.disabled=true;
  status.textContent="実計算を準備中";elapsed.textContent="経過 0秒";
  let worker;
  try { worker=new Worker("worker.js?release="+release.id); }
  catch(error) {
    for(const input of controls)input.disabled=false;
    stop.disabled=true;status.textContent="実行エラー "+error.message;
    refresh();return;
  }
  const job={worker,timer:setInterval(()=>{elapsed.textContent=`経過 ${Math.floor((performance.now()-started)/1000)}秒`;},500)};
  current=job;
  worker.onerror=event=>finish(job,"Workerを開始できません。ページを再読込して再試行してください。 "+event.message);
  worker.onmessage=({data})=>{
    if(current!==job)return;
    if(data.type==="progress"){
      const message=data.message;
      status.textContent=message.includes("RunSelected.py")?"固定ケースの実行設定を適用中":
        message.includes("--anchor")?"初期年の基準を計算中":
        message.includes("--f-worker")?"較正・財政接続・年次計算を実行中":
        message.startsWith("実行中 ")? "固定エンジンを実行中":message;
      return;
    }
    if(data.type==="error"){finish(job,"実行停止（"+data.stage+"）。通信と配信状態を確認し、再試行してください。 "+data.message);return;}
    const result=data.result;
    finish(job,result.complete?"30年の実計算が完了しました":result.stop?"未収束・STOP "+result.stop:"STOP "+(result.error||"30年の年次結果が揃いませんでした"));
    const used={caseId:data.caseId,engine:data.engine,release:release.id,comparisonCommit:release.comparisonCommit,comparisonSource:standards?.cases[data.caseId]?.source,altered:data.altered,overrides:data.overrides,...data.launch};
    const resultConfig=byId("result-config");
    resultConfig.textContent=JSON.stringify(used,null,2);
    save(configDownload,data.caseId+"-settings.json",resultConfig.textContent,"application/json");
    for(const [path,bytes] of Object.entries(data.files))rawDownload(path.split("/").at(-1),bytes);
    byId("diagnostics").textContent=(data.altered?"利用者改変ケース":"標準設定で今回実計算")+"\n"+
      (result.execution||result.error||"")+"\nWASMヒープ確保量: "+(data.memory.after_computation??"取得不能")+" バイト";
    compare(data);
    byId("out").hidden=false;
    byId("final-value").textContent=policy.selectedOptions[0].textContent+"・"+risk.selectedOptions[0].textContent+
      (data.altered?" · 利用者改変":" · 標準設定")+" · "+
      (result.complete?`2055年の実質GDP ${display(result.rows.at(-1).real)}兆円`:`STOP · 途中出力 ${result.rows.length}年分`);
    if(result.rows.length){
      lastRows=result.rows;
      for(const row of lastRows){
        const tr=document.createElement("tr");
        for(const key of ["year","real","nominal","disposable","debt"]){
          const td=document.createElement("td");td.textContent=key==="year"?row.year:display(row[key]);tr.append(td);
        }
        byId("rows").append(tr);
      }
      const fields=["year","real","nominal","disposable","debt"];
      const payload=["year,real_GDP_trn,nominal_GDP_trn,household_disposable_trn,government_debt_trn",
        ...lastRows.map(row=>fields.map(field=>row[field]??"").join(","))].join("\n")+"\n";
      save(byId("annual-download"),data.caseId+"-annual.csv",payload,"text/csv");
      graph(lastRows);
    }
  };
  try { worker.postMessage({type:"run",caseId:item.id,releaseId:release.id,inputs:requested}); }
  catch(error) {finish(job,"実行エラー "+error.message);discard();}
};
window.addEventListener("resize",()=>graph(lastRows));
window.addEventListener("pagehide",()=>{if(current)finish(current,"終了");discard();});
async function initialize() {
  const retry = byId("reload-release");
  retry.hidden = true;
  run.disabled = true;
  status.textContent = "配信台帳・比較結果を取得して検証中";
  try {
    release = await SPERelease.open();
    const [nextCatalog, nextStandards] = await Promise.all([
      SPERelease.json(release, "cases.json"), SPERelease.json(release, "Standards.json")
    ]);
    if (nextCatalog.engine !== release.engine || nextStandards.engine !== release.engine ||
        nextCatalog.cases.some(item => {
          const standard = nextStandards.cases[item.id];
          return item.source !== release.rawCommit || standard?.source !== release.rawCommit ||
            standard.comparisonEngine !== release.engine;
        })) throw Error("比較結果と実行ケースの固定版が一致しません");
    specs.clear();
    catalog = nextCatalog;
    standards = nextStandards;
    status.textContent = "待機中";
    await refresh();
  } catch(error) {
    catalog = undefined;
    standards = undefined;
    status.textContent = "配信確認で停止しました。通信または配備された固定版を確認してください。 " + error.message;
    retry.hidden = false;
  }
}
byId("reload-release").onclick = initialize;
initialize();

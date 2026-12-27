"use strict";
const byId = id => document.getElementById(id);
const form=byId("controls"), policy=byId("policy"), condition=byId("condition"), risk=byId("risk");
const run=byId("run"), stop=byId("stop"), status=byId("status"), elapsed=byId("elapsed");
const config=byId("config"), configDownload=byId("config-download");
let catalog, current, lastRows=[];
const urls=[];
const format=new Intl.NumberFormat("ja-JP",{maximumFractionDigits:3});
const display=value=>value!==null&&value!==undefined&&value!==""&&Number.isFinite(Number(value))?format.format(Number(value)):"—";
const selected=()=>catalog?.cases.find(item=>item.policy===policy.value && item.condition===condition.value && item.risk===risk.value);
async function load(path) {
  const response=await fetch(path);
  if(!response.ok)throw Error(path+" HTTP "+response.status);
  return response.json();
}
async function refresh() {
  const item=selected();
  run.disabled=Boolean(current)||!item;
  byId("selection").textContent=item?`${item.id} · ${item.verification}`:"この組合せは固定Configにありません。";
  if(!item)return;
  try {
    const spec=await load("specs/"+item.id+".json");
    if(selected()===item&&!current) config.textContent=JSON.stringify({engine:catalog.engine,caseId:item.id,...spec},null,2);
  } catch(error) {
    if(selected()===item&&!current){status.textContent="設定取得エラー "+error.message;run.disabled=true;}
  }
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
  clearInterval(job.timer);job.worker.terminate();current=undefined;
  for(const input of [policy,condition,risk])input.disabled=false;
  status.textContent=label;stop.disabled=true;run.textContent="最初から実計算";run.disabled=!selected();
}
stop.onclick=()=>{if(current)finish(current,"中断しました。")};
form.onchange=refresh;
form.onsubmit=event=>{
  event.preventDefault();
  const item=selected();
  if(!item||current)return;
  const started=performance.now();
  delete window.speResult;
  urls.splice(0).forEach(URL.revokeObjectURL);
  byId("downloads").replaceChildren();byId("rows").replaceChildren();configDownload.hidden=true;
  byId("out").hidden=true;byId("annual-download").hidden=true;lastRows=[];
  run.disabled=true;stop.disabled=false;
  for(const input of [policy,condition,risk])input.disabled=true;
  status.textContent="実計算を準備中";elapsed.textContent="経過 0秒";
  const worker=new Worker("worker.js");
  const job={worker,timer:setInterval(()=>{elapsed.textContent=`経過 ${Math.floor((performance.now()-started)/1000)}秒`;},500)};
  current=job;
  worker.onerror=event=>finish(job,"実行エラー "+event.message);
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
    window.speResult={...data,page_total_ms:performance.now()-started};
    if(data.type==="error"){finish(job,"実行エラー "+data.message);return;}
    const result=data.result;
    finish(job,result.complete?"30年の実計算が完了しました":result.stop?"未収束・STOP "+result.stop:"STOP "+(result.error||"30年の年次結果が揃いませんでした"));
    const used={caseId:data.caseId,engine:data.engine,...data.launch};
    config.textContent=JSON.stringify(used,null,2);
    save(configDownload,data.caseId+"-settings.json",config.textContent,"application/json");
    for(const [path,bytes] of Object.entries(data.files))save(null,path.split("/").at(-1),bytes,"text/csv");
    if(result.rows.length){
      byId("out").hidden=false;lastRows=result.rows;
      byId("final-value").textContent=result.complete?`2055年の実質GDP ${display(lastRows.at(-1).real)}兆円`:`途中出力 ${lastRows.length}年分`;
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
  worker.postMessage({type:"run",caseId:item.id});
};
window.addEventListener("resize",()=>graph(lastRows));
load("cases.json").then(value=>{catalog=value;status.textContent="待機中";return refresh();})
  .catch(error=>{status.textContent="ケース取得エラー "+error.message;});

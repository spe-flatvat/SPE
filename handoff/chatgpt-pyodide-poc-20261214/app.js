"use strict";
const byId=id=>document.getElementById(id);
const status=byId("status"), start=byId("start"), cancel=byId("cancel");
const formatter=new Intl.NumberFormat("ja-JP",{maximumFractionDigits:3});
let reference=[], worker=null, showFixed=true;
function display(rows,label){
  byId("view").textContent=label;
  const table=byId("rows");
  table.replaceChildren(...rows.map(row=>{
    const tr=document.createElement("tr");
    for(const key of ["year","real_gdp_trn","tax_revenue_trn","pb","backlog_real_trn"]){
      const td=document.createElement("td");
      td.textContent=row[key]==null||row[key]===""?"N/A":formatter.format(Number(row[key]));
      tr.append(td);
    }
    return tr;
  }));
}
function finish(message){
  worker?.terminate(); worker=null;
  start.disabled=false;cancel.disabled=true;
  status.textContent=message;
}
function fixed(){
  showFixed=true;
  display(reference,"固定済み比較結果");
}
fetch("reference.json").then(r=>{
  if(!r.ok)throw Error(r.status);
  return r.json();
}).then(data=>{
  reference=data.old;
  if(showFixed)fixed();
  if(!worker)status.textContent="固定結果を表示中";
}).catch(e=>{status.textContent="固定結果を取得できませんでした: "+e.message;});
byId("fixed").onclick=()=>{
  fixed();
  if(!worker)status.textContent="固定結果を表示中";
};
cancel.onclick=()=>{
  fixed();
  finish("実計算を中断しました。固定結果を表示しています。");
};
start.onclick=()=>{
  if(worker)return;
  if(typeof Worker==="undefined"||typeof WebAssembly==="undefined"){
    fixed();status.textContent="WASMまたはWorkerに非対応です。固定結果を表示しています。";return;
  }
  try{
    const task=new Worker("worker.js");
    const watchdog=setTimeout(()=>{
      if(worker===task){fixed();finish("制限時間を超えました。固定結果を表示しています。");}
    },180000);
    worker=task;start.disabled=true;cancel.disabled=false;
    status.textContent="実計算を準備しています";
    task.onerror=e=>{
      clearTimeout(watchdog);fixed();finish("実計算を開始できませんでした。固定結果を表示しています。");
    };
    task.onmessage=({data})=>{
      if(worker!==task)return;
      if(data.type==="progress"){status.textContent=data.message;return;}
      clearTimeout(watchdog);
      if(data.type==="result"){
        showFixed=false;
        display(data.result.rows,"ブラウザ内で再計算した結果");
        finish("実計算完了 "+data.result.rows.length+"年次");
      }else{
        fixed();finish("実計算エラー。固定結果を表示しています。");
      }
      window.dispatchEvent(new CustomEvent("spe-execution",{detail:data}));
    };
    task.postMessage({type:"run"});
  }catch(e){
    fixed();finish("Workerを起動できませんでした。固定結果を表示しています。");
  }
};

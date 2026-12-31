"use strict";
(() => {
  const get = id => document.getElementById(id);
  const run=get("run"), stop=get("stop"), status=get("execution"), link=get("export");
  let worker, resultURL, timer, busy=false;
  function clearResult(){
    if(resultURL)URL.revokeObjectURL(resultURL);
    resultURL=undefined;link.hidden=true;link.removeAttribute("href");get("observed").textContent="";
  }
  function finish(message){
    worker?.terminate();worker=undefined;clearInterval(timer);
    busy=false;stop.disabled=true;run.disabled=false;status.textContent=message;
  }
  stop.onclick=()=>{finish("中断しました。最初から再実行できます。");clearResult();};
  addEventListener("pagehide",()=>{if(worker)finish("終了");clearResult();});
  async function controlled(){
    if(!navigator.serviceWorker)throw Error("HTTPSまたはlocalhostで開いてください");
    await navigator.serviceWorker.register("verified-runtime.js",{updateViaCache:"none"});
    await navigator.serviceWorker.ready;
    if(navigator.serviceWorker.controller)return;
    await new Promise((resolve,reject)=>{
      const listener=()=>{if(navigator.serviceWorker.controller){clearTimeout(timeout);resolve();return true;}return false;};
      const onChange=()=>{if(listener())navigator.serviceWorker.removeEventListener("controllerchange",onChange);};
      const timeout=setTimeout(()=>{navigator.serviceWorker.removeEventListener("controllerchange",onChange);reject(Error("配信初期化がタイムアウトしました"));},15000);
      navigator.serviceWorker.addEventListener("controllerchange",onChange);onChange();
    });
  }
  run.onclick=async()=>{
    if(busy)return;
    busy=true;run.disabled=true;clearResult();
    const started=performance.now();
    status.textContent="固定資産の取得を準備中";
    try{
      const release=await SPERelease.open();
      if(release.engine!=="d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74")throw Error("Engine v7.0の固定版が一致しません");
      await controlled();
      worker=new Worker("worker.js?release="+release.id);
      const active=worker;
      stop.disabled=false;
      timer=setInterval(()=>{get("elapsed").textContent="経過 "+Math.floor((performance.now()-started)/1000)+"秒";},500);
      worker.onerror=event=>finish("Worker開始エラー。再試行できます。 "+event.message);
      worker.onmessage=({data})=>{
        if(worker!==active)return;
        if(data.type==="progress"){status.textContent=data.message;return;}
        if(data.type==="error"){finish("実行停止（"+data.stage+"）。再試行できます。 "+data.message);return;}
        if(data.type!=="result")return;
        const result=data.result;
        if(!result.complete){finish("STOP "+(result.stop||result.error||"年次出力不足"));return;}
        finish("標準SQの30年実計算が完了しました");
        const row=result.rows.at(-1);
        get("observed").textContent="2055年度、実質GDP "+Number(row.real).toFixed(3)+"兆円、実質家計可処分所得 "+Number(row.disposable).toFixed(3)+"兆円";
        const csv=["year,real_gdp,household_income_real",...result.rows.map(row=>[row.year,row.real,row.disposable].join(","))].join("\n")+"\n";
        resultURL=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
        link.href=resultURL;link.download="G0_CP_FINAL50_SQ-browser.csv";link.hidden=false;
      };
      worker.postMessage({type:"run",caseId:"G0_CP_FINAL50_SQ",releaseId:release.id,inputs:{}});
    }catch(error){finish("実行停止。再試行できます。 "+error.message);}
  };
  SPERelease.open().then(()=>{run.disabled=false;status.textContent="待機中";}).catch(error=>{
    status.textContent="配信情報を取得できません。ページを再読込してください。 "+error.message;
  });
})();

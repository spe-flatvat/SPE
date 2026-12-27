"use strict";
const run = document.querySelector("#run");
const stop = document.querySelector("#stop");
const status = document.querySelector("#status");
const details = document.querySelector("#details");
const downloads = document.querySelector("#downloads");
let worker;
const urls = [];
function finish(label) {
  worker.terminate();
  worker = undefined;
  run.disabled = false;
  run.textContent = "最初から再実行";
  stop.disabled = true;
  status.textContent = label;
}
stop.onclick = () => finish("中断しました");
run.onclick = () => {
  const started = performance.now();
  urls.splice(0).forEach(URL.revokeObjectURL);
  downloads.replaceChildren();
  delete window.speResult;
  details.textContent = "";
  run.disabled = true;
  stop.disabled = false;
  status.textContent = "準備中";
  const current = new Worker("worker.js");
  worker = current;
  current.onerror = event => {
    if(worker === current)finish("エラー " + event.message);
  };
  current.onmessage = ({data}) => {
    if(worker !== current)return;
    if(data.type === "progress") {
      status.textContent = data.message;
      return;
    }
    window.speResult = {...data, page_total_ms:performance.now()-started};
    if(data.type === "error") {
      finish("実行エラー");
      details.textContent = data.message;
      return;
    }
    const read = name => {
      const entry = Object.entries(data.files).find(([path]) => path.endsWith("/"+name));
      if(!entry)return {headers:[],rows:[]};
      const [header,...lines] = new TextDecoder().decode(entry[1]).trimEnd().split(/\r?\n/);
      return {headers:header.split(","),rows:lines.map(line => line.split(","))};
    };
    const annual = read("Kernel_ON_Annual.csv");
    const year = annual.headers.indexOf("year");
    const complete = year >= 0 && annual.rows.length === 30 &&
      annual.rows.every((row,index) => Number(row[year]) === 2026+index);
    const volume = read("Volume_Measure_Annual.csv");
    const volumeYear = volume.headers.indexOf("year");
    const gdp = volume.headers.indexOf("real_gdp_constant_price");
    const value = Number(volume.rows.find(row => Number(row[volumeYear]) === 2055)?.[gdp]);
    const headline = complete && Number.isFinite(value) ?
      `2055年実質GDP ${value.toLocaleString("ja-JP",{maximumFractionDigits:6})} 兆円\n` : "";
    finish(data.result.returncode === 0 && complete ? "30年の年次計算が終了しました" : "STOP · 30年未完了（未収束または途中停止）");
    details.textContent = `${headline}${data.result.files.length} ファイル · ${(data.worker_total_ms/1000).toFixed(1)} 秒`;
    for(const [path,bytes] of Object.entries(data.files)) {
      const link = document.createElement("a");
      link.download = path.split("/").at(-1);
      link.textContent = link.download;
      link.href = URL.createObjectURL(new Blob([bytes]));
      urls.push(link.href);
      const row = document.createElement("p");
      row.append(link);
      downloads.append(row);
    }
  };
  current.postMessage({type:"run"});
};

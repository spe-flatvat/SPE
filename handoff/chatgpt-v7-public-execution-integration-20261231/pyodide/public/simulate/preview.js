"use strict";
const byId = id => document.getElementById(id);
const colors = {SQ:"#164b70",F:"#aa4e21",N3:"#28744e"};
let release;
function draw(id, column, series) {
  const canvas = byId(id);
  const width = canvas.clientWidth, height = canvas.clientHeight, scale = devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext("2d");
  ctx.scale(scale, scale);
  const values = Object.values(series).flatMap(rows => rows.map(row => row[column])).filter(Number.isFinite);
  const lower = Math.floor(Math.min(...values)/25)*25, upper = Math.ceil(Math.max(...values)/25)*25;
  const x = year => 44 + (year-2026)*(width-57)/29;
  const y = value => height-38-(value-lower)*(height-65)/(upper-lower || 1);
  ctx.font = "11px system-ui";
  ctx.fillText("兆円（固定価格）", 4, 12);
  for(let step=0;step<=4;step++){
    const tick=lower+(upper-lower)*step/4;
    ctx.fillStyle="#17364e";ctx.fillText(tick.toFixed(1),0,y(tick)+4);
    ctx.strokeStyle="#d6e2e8";ctx.beginPath();ctx.moveTo(44,y(tick));ctx.lineTo(width-13,y(tick));ctx.stroke();
  }
  ctx.fillText("2026",44,height-21);ctx.fillText("2055",width-42,height-21);
  Object.entries(colors).forEach(([policy,color],index)=>{
    ctx.strokeStyle=color;ctx.fillStyle=color;ctx.fillText(policy,48+index*40,height-4);
    ctx.lineWidth=2;ctx.beginPath();
    let connected=false;
    for(const [year,...row] of series[policy]){
      const value=row[column-1];
      if(value===null){connected=false;continue;}
      if(connected)ctx.lineTo(x(year),y(value));else ctx.moveTo(x(year),y(value));
      connected=true;
    }
    ctx.stroke();
  });
}
function render(){
  if(!release)return;
  const series=release.annual[byId("rate").value];
  draw("gdp",1,series);draw("income",2,series);
  const display=value=>value==null?"欠測":value.toFixed(2);
  byId("values").textContent="2055年度（実質GDP／実質家計可処分所得、兆円） "+
    Object.entries(series).map(([policy,rows])=>policy+" "+rows.at(-1).slice(1).map(display).join("／")).join("、");
}
byId("rate").onchange=render;
byId("reset").onclick=()=>{byId("rate").value="0";render();};
window.addEventListener("resize",render);
(async()=>{
  const response=await fetch("annual-v7.json",{cache:"no-cache",signal:AbortSignal.timeout(15000)});
  if(!response.ok)throw Error("HTTP "+response.status);
  const bytes=await response.arrayBuffer();
  const digest=[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(byte=>byte.toString(16).padStart(2,"0")).join("");
  if(digest!=="39f55aec1a23f459a40a933dedbcc193b92a352b55a403ee3455382f3849e9ca")throw Error("固定台帳のSHA-256不一致");
  release=JSON.parse(new TextDecoder().decode(bytes));
  byId("status").textContent="固定年次値を表示中";
  render();
})().catch(error=>{byId("status").textContent="表示停止。HTTPSまたはlocalhostで再読込してください。 "+error.message;});

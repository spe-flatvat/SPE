const fs=require('fs');
const html=fs.readFileSync('/tmp/cg/handoff/common-visual-report-20261129/SPE_F_SQ_N3_Visual_Report_DRAFT_20261129.html','utf8');
const a=html.indexOf('<script id="data" type="application/json">')+'<script id="data" type="application/json">'.length;
const b=html.indexOf('</script>',a);const data=html.slice(a,b);
const code=html.slice(html.lastIndexOf('<script>')+8,html.lastIndexOf('</script>'));
const els={};
function El(id){return {id,innerHTML:'',textContent:'',value:'',disabled:false,oninput:null,onchange:null,onclick:null,add(o){(this.opts=this.opts||[]).push(o)}}}
global.document={getElementById:id=>{if(id==='data')return {textContent:data};return els[id]||(els[id]=El(id))}};
global.Option=function(t,v){this.t=t;this.v=v};
const wrapped=code+';\nglobalThis.__api={render,setState:(yy,cc,ss)=>{y=yy;c=cc;s=ss;render()}};';
(0,eval)(wrapped);
const out={};
for(const c of ['A','C','D'])for(const s of ['CENTRAL','LOCAL','SOCIAL_SECURITY','GENERAL_GOVERNMENT']){
 __api.setState(2055,c,s);
 out[c+'|'+s]={detail:els.detail.innerHTML,cumulative:els.cumulative.innerHTML,years:els.years.innerHTML,hero:els.hero.innerHTML,event:els.event.textContent,charts:els.charts.innerHTML.length};
}
// all years render for C, GG
const ev={};for(let y=2026;y<=2055;y++){__api.setState(y,'C','GENERAL_GOVERNMENT');ev[y]=els.event.textContent;}
fs.writeFileSync('/tmp/cv/render.json',JSON.stringify({out,ev}));
console.log('rendered',Object.keys(out).length,'states OK');

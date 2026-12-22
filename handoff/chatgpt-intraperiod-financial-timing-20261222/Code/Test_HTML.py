"""Exercise all selectors in Node with a small DOM adapter for this standalone UI."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

text=Path(sys.argv[1]).read_text()
scripts=re.findall(r"<script>(.*?)</script>",text,re.DOTALL)
assert len(scripts)==1
assert 'name="viewport"' in text and ".scroll{overflow:auto}" in text
adapter=r"""
const assert=require('node:assert/strict');
class Option {constructor(label,value){this.label=label;this.value=value}}
class Select {
  constructor(){this.options=[];this.value=''}
  add(option){if(!this.options.length)this.value=option.value;this.options.push(option)}
}
class Row {
  constructor(){this.cells=[]}
  append(node){this.cells.push(node)}
  insertCell(){const node={};this.cells.push(node);return node}
}
const mock={
 '#series':new Select(), '#metric':new Select(),
 '#table':{rows:[],replaceChildren(){this.rows=[]},insertRow(){let row=new Row();this.rows.push(row);return row}},
 '#chart':{getContext(){return new Proxy({}, {get:()=>()=>{},set:()=>true})}}
};
const document={querySelector:key=>mock[key],createElement:()=>({})};
"""
test=r"""
let count=0;
for(const series of sel.options){
  sel.value=series.value;
  for(const metric of met.options){
    met.value=metric.value;
    render();
    const expected=data.filter(r=>r.series===sel.value);
    assert.equal(table.rows.length,expected.length+1);
    assert.equal(table.rows.at(-1).cells[0].textContent,fmt(expected.at(-1).year));
    count++;
  }
}
console.log('PASS series × metric UI renders', count, 'CSV rows',data.length);
"""
with tempfile.TemporaryDirectory() as directory:
    script=Path(directory)/"ui.cjs"
    anchor="/*UI_VERIFICATION_POINT*/"
    assert scripts[0].count(anchor)==1
    script.write_text(adapter+scripts[0].replace(anchor,test).replace(
        "document.querySelector('header').append(error.message);", "throw error;"))
    subprocess.run(["node",script],check=True)

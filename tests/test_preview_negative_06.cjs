// ATHENA v0.6 local preview negative tests; synthetic data only.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync('research-audit-preview-06.html','utf8');
const js = html.split('<script>')[1].split('</script>')[0];
const nodes = new Map();
function node(id) { if(!nodes.has(id)) nodes.set(id,{textContent:'',innerHTML:'',value:'',addEventListener(type,fn){this.handler=fn}}); return nodes.get(id); }
const context = {document:{getElementById:node}, console, Set, Map, Number, String, Object, Array, Error, Date, JSON};
vm.createContext(context);
vm.runInContext(js,context,{timeout:1000});
const fixture={schema:'athena-research-audit-0.6-candidate',disclosure:'REVIEW_ONLY_NO_TRADING',
  research:[{market:'SOL-USD',metric:'synthetic',status:'ACCESS_DENIED',benchmark:'AWAITING_REVIEW'}],
  audit:{mode:'full',status:'PASS_WITH_GAPS',sections:[{name:'Synthetic',status:'PASS_WITH_GAPS',defects:{},gaps:{missing:2}}]}};
function check(doc,ok){const x=context.validate(doc);if(ok)assert.equal(x.rows,1);return x;}
check(fixture,true);
for(const mutate of [
 d=>d.schema='wrong',
 d=>d.disclosure='EXECUTION_AUTHORIZED',
 d=>d.audit.mode='partial',
 d=>d.audit.sections[0].gaps.missing=-1,
 d=>d.audit.sections[0].name='<img src=x onerror=alert(1)>'.repeat(20),
 d=>d.research[0].market='BTC-USD',
 d=>d.research[0].benchmark='APPROVED',
 d=>d.research[0].status='INVALID<script>'
]){const d=JSON.parse(JSON.stringify(fixture));mutate(d);assert.throws(()=>check(d,false));}
assert.equal(vm.runInContext('esc("<script>\\"&")',context), '&lt;script&gt;&quot;&amp;');
async function testImport(doc,size=100){
 const input=node('file');input.handler({target:{files:[{size,text:async()=>JSON.stringify(doc)}],value:'selected'}});
 await new Promise(resolve=>setImmediate(resolve));
 return node('status').textContent;
}
(async()=>{
 assert.match(await testImport(fixture),/LOCAL PREVIEW/);
 assert.match(await testImport({...fixture,disclosure:'TRADING'}),/IMPORT REJECTED/);
 assert.match(await testImport(fixture,8000001),/IMPORT REJECTED/);
 console.log('ATHENA v0.6 preview synthetic negative tests: PASS');
})().catch(e=>{console.error(e);process.exitCode=1});

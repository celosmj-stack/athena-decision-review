// Exercise the actual browser-side validator against fabricated research/audit data.
// No browser, network, private data, or persistent storage is used.
'use strict';
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');
const html=fs.readFileSync('research-audit-preview-06.html','utf8');
const js=html.split('<script>',2)[1]?.split('</script>',1)[0];
assert.ok(js,'Expected inline preview script');
const validator=js.split("el('file').addEventListener")[0];
const ctx=vm.createContext({document:{getElementById:()=>({})}});
vm.runInContext(validator,ctx,{timeout:1000});
const base=JSON.parse(fs.readFileSync('tests/fixtures/v06_sanitized_research_audit.json','utf8'));
const check=x=>vm.runInContext('validate('+JSON.stringify(x)+')',ctx,{timeout:1000});
const result=check(base);
assert.equal(result.rows,2);
assert.equal(result.auditStatus,'PASS_WITH_GAPS');
assert.equal(result.sections[0].gaps,2);
assert.equal(result.counts.get('NOT_FETCHED'),1);
assert.equal(result.counts.get('ACCESS_DENIED'),1);
for(const mutation of [
 d=>{d.disclosure='ALLOW_TRADING'},
 d=>{d.schema='athena-ledger-projection-0.6-candidate'},
 d=>{d.research[0].market='BTC-USD'},
 d=>{d.research[0].benchmark='APPROVED'},
 d=>{d.audit.sections[0].gaps.MISSING=-1},
 d=>{d.audit.sections[0].gaps.MISSING='PRIVATE'},
 d=>{d.audit.status='NOT_A_REAL_STATUS'},
]){
 const d=JSON.parse(JSON.stringify(base));mutation(d);
 assert.throws(()=>check(d));
}
assert.equal(html.includes('fetch('),false);
assert.equal(html.includes('localStorage'),false);
console.log('ATHENA v0.6 sanitized research/audit browser validator: PASS');

const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('cloudflare/v06-synthetic-worker.js','utf8').replace('export default','globalThis.worker =');
const ctx={Response,Request,URL,TextEncoder,TextDecoder,Uint8Array,crypto:globalThis.crypto};
vm.createContext(ctx);vm.runInContext(source,ctx);
const read='r'.repeat(40),write='w'.repeat(40);
let saved=null,writes=0;
const env={V06_READ_TOKEN:read,V06_WRITE_TOKEN:write,ATHENA_V06_SYNTHETIC_KV:{get:async()=>saved,put:async(k,v)=>{saved=v;writes++}}};
const fixture={schema:'athena-research-audit-0.6-candidate',disclosure:'REVIEW_ONLY_NO_TRADING',synthetic:true,research:[{market:'SOL-USD',metric:'test',status:'ACCESS_DENIED',benchmark:'AWAITING_REVIEW'}],audit:{mode:'full',status:'PASS_WITH_GAPS',sections:[{name:'Synthetic',status:'PASS_WITH_GAPS',defects:{},gaps:{missing:2}}]}};
const url='https://example.test/v06-synthetic';
async function call(method,token,data,origin){const headers={'Content-Type':'application/json'};if(token)headers.Authorization='Bearer '+token;if(origin)headers.Origin=origin;return ctx.worker.fetch(new Request(url,{method,headers,...(data?{body:JSON.stringify(data)}:{})}),env)}
(async()=>{
 assert.equal((await call('GET',null)).status,403);
 assert.equal((await call('PUT',read,fixture)).status,403);
 assert.equal((await call('PUT',write,{...fixture,synthetic:false})).status,422);
 assert.equal(writes,0);
 assert.equal((await call('PUT',write,fixture)).status,200);
 assert.equal(writes,1);
 const response=await call('GET',read);
 assert.equal(response.status,200);
 assert.deepEqual(JSON.parse(await response.text()),fixture);
 assert.equal((await call('DELETE',write)).status,405);
 assert.equal((await ctx.worker.fetch(new Request('https://example.test/evidence'),env)).status,404);
 assert.equal((await call('OPTIONS',null,null,'https://untrusted.example')).status,403);
 assert.equal((await call('OPTIONS',null,null,'https://celosmj-stack.github.io')).status,204);
 const locked={...env,V06_READ_TOKEN:undefined};
 assert.equal((await ctx.worker.fetch(new Request(url),locked)).status,503);
 console.log('ATHENA v0.6 synthetic Worker behavior tests: PASS');
})().catch(e=>{console.error(e);process.exitCode=1});

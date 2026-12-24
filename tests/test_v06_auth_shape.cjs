// Test-only authentication header shape diagnostic. Never send real credentials.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('cloudflare/v06-synthetic-worker.js','utf8').replace('export default','globalThis.worker =');
const ctx={Response,Request,URL,TextEncoder,TextDecoder,Uint8Array,crypto:globalThis.crypto};
vm.createContext(ctx);vm.runInContext(src,ctx);
const url='https://example.test/v06-auth-shape';
const env={};
async function call(method,auth){const headers=auth===undefined?{}:{Authorization:auth};const res=await ctx.worker.fetch(new Request(url,{method,headers}),env);return {code:res.status,body:await res.json()};}
(async()=>{
 const absent=await call('GET');assert.equal(absent.code,200);assert.deepEqual(JSON.parse(JSON.stringify(absent.body)),{status:'DIAGNOSTIC_ONLY',authorization_present:false,bearer_prefix:false,candidate_length_valid:false});
 const valid=await call('GET','Bearer '+'a'.repeat(40));assert.equal(valid.code,200);assert.equal(valid.body.authorization_present,true);assert.equal(valid.body.bearer_prefix,true);assert.equal(valid.body.candidate_length_valid,true);
 const short=await call('GET','Bearer short');assert.equal(short.body.candidate_length_valid,false);
 const wrong=await call('GET','Basic '+'a'.repeat(40));assert.equal(wrong.body.bearer_prefix,false);
 assert.equal((await call('PUT','Bearer '+'a'.repeat(40))).code,405);
 assert.ok(!JSON.stringify(valid.body).includes('a'.repeat(40)),'No credential echoed');
 console.log('ATHENA v0.6 auth header-shape diagnostic: PASS');
})().catch(e=>{console.error(e);process.exitCode=1});

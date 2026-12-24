// Ensure the temporary public auth-shape diagnostic remains removed.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const src=fs.readFileSync('cloudflare/v06-synthetic-worker.js','utf8').replace('export default','globalThis.worker =');
assert.ok(!src.includes("url.pathname==='/v06-auth-shape'"),'Diagnostic route must not be in source');
const ctx={Response,Request,URL,TextEncoder,TextDecoder,Uint8Array,crypto:globalThis.crypto};
vm.createContext(ctx);vm.runInContext(src,ctx);
(async()=>{
 const url='https://example.test/v06-auth-shape';
 const res=await ctx.worker.fetch(new Request(url,{headers:{Authorization:'Bearer '+'x'.repeat(40)}}),{});
 assert.equal(res.status,404);
 assert.deepEqual(JSON.parse(await res.text()),{status:'DENIED'});
 console.log('ATHENA v0.6 removed diagnostic route: PASS');
})().catch(e=>{console.error(e);process.exitCode=1});

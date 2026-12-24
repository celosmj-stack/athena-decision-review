// ATHENA v0.6: isolate Bearer authentication using distinct dashed secrets.
// Offline only: no Cloudflare access, no actual credentials, no KV writes.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const source=fs.readFileSync('cloudflare/v06-synthetic-worker.js','utf8').replace('export default','globalThis.worker =');
const ctx={Response,Request,URL,TextEncoder,TextDecoder,Uint8Array,crypto:globalThis.crypto};
vm.createContext(ctx);vm.runInContext(source,ctx);
const read='read-'+('A1-b2-'.repeat(7));
const write='write-'+('C3-d4-'.repeat(7));
const env={V06_READ_TOKEN:read,V06_WRITE_TOKEN:write,ATHENA_V06_SYNTHETIC_KV:{get:async()=>null,put:async()=>{throw Error('Unexpected write')}}};
const url='https://example.test/v06-synthetic';
async function get(token){const headers=token?{Authorization:'Bearer '+token}:{};return ctx.worker.fetch(new Request(url,{method:'GET',headers}),env)}
(async()=>{
 assert.ok(read.length>=32&&write.length>=32&&read!==write);
 assert.equal((await get()).status,403,'No token denied');
 assert.equal((await get(read)).status,404,'Correct dashed READ token authenticated; empty KV');
 assert.equal((await get(write)).status,403,'WRITE token cannot read');
 // Request/Headers normalizes trailing HTTP whitespace before Worker sees it.
 assert.equal((await get(read+' ')).status,404,'Header-normalized whitespace leaves the valid credential');
 assert.equal((await get('read-'+('A1-b2-'.repeat(6)))).status,403,'Truncated token rejected');
 assert.equal((await get(read.replace('-','_'))).status,403,'Changed dash rejected');
 console.log('ATHENA v0.6 dashed-token authentication offline: PASS');
})().catch(e=>{console.error(e);process.exitCode=1});

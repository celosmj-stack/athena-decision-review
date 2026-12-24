// ATHENA v0.6 candidate: isolated synthetic-only research/audit bridge.
// NOT production-certified. Separate KV binding and tokens; no fallback to v0.2.
const KEY='synthetic-research-audit:v06';
const ORIGIN='https://celosmj-stack.github.io';
const MAX=8000000;
const json=(body,status=200,origin=null)=>new Response(JSON.stringify(body),{status,headers:{'Content-Type':'application/json','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Vary':'Origin',...(origin===ORIGIN?{'Access-Control-Allow-Origin':ORIGIN}:{})}});
async function eq(a,b){
 if(typeof a!=='string'||typeof b!=='string'||!a||b.length<32||a.length>512)return false;
 const hash=async x=>new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(x)));
 const [x,y]=await Promise.all([hash(a),hash(b)]);let n=0;for(let i=0;i<x.length;i++)n|=x[i]^y[i];return n===0;
}
function valid(d){
 if(!d||Array.isArray(d)||d.schema!=='athena-research-audit-0.6-candidate'||d.disclosure!=='REVIEW_ONLY_NO_TRADING'||d.synthetic!==true||!Array.isArray(d.research)||d.research.length>100||!d.audit||d.audit.mode!=='full'||!Array.isArray(d.audit.sections)||d.audit.sections.length>20)return false;
 const keys=new Set(['schema','disclosure','synthetic','research','audit']);
 if(Object.keys(d).some(k=>!keys.has(k)))return false;
 const rkeys=new Set(['market','metric','status','benchmark']);
 for(const r of d.research)if(!r||Object.keys(r).some(k=>!rkeys.has(k))||r.market!=='SOL-USD'||typeof r.metric!=='string'||r.metric.length>80||!['ACCESS_DENIED','PARTIAL','NOT_CONFIGURED','UNAVAILABLE','AWAITING_REVIEW'].includes(r.status)||r.benchmark!=='AWAITING_REVIEW')return false;
 const akeys=new Set(['mode','status','sections']);
 if(Object.keys(d.audit).some(k=>!akeys.has(k))||!['PASS','PASS_WITH_GAPS','FAIL'].includes(d.audit.status))return false;
 for(const s of d.audit.sections){
  if(!s||Object.keys(s).some(k=>!['name','status','defects','gaps'].includes(k))||typeof s.name!=='string'||s.name.length>80||!['PASS','PASS_WITH_GAPS','FAIL'].includes(s.status))return false;
  for(const k of ['defects','gaps']){if(!s[k]||typeof s[k]!=='object'||Array.isArray(s[k])||Object.keys(s[k]).some(n=>!/^[A-Za-z0-9_ -]{1,60}$/.test(n)||!Number.isSafeInteger(s[k][n])||s[k][n]<0))return false;}
 }
 return true;
}
export default {async fetch(request,env){
 const url=new URL(request.url),origin=request.headers.get('Origin');
 // Temporary test-only header-shape diagnostic. No token values, hashes,
 // comparisons, secret metadata, storage access, or credential logging.
 if(url.pathname==='/v06-auth-shape'){
  if(request.method!=='GET')return json({status:'DENIED'},405,origin);
  const auth=request.headers.get('Authorization');
  const bearer=typeof auth==='string'&&auth.startsWith('Bearer ');
  const candidate=bearer?auth.slice(7):'';
  return json({status:'DIAGNOSTIC_ONLY',authorization_present:auth!==null,bearer_prefix:bearer,candidate_length_valid:bearer&&candidate.length>=32&&candidate.length<=512});
 }
 if(url.pathname!=='/v06-synthetic')return json({status:'DENIED'},404,origin);
 if(request.method==='OPTIONS'){
  if(origin!==ORIGIN)return json({status:'DENIED'},403);
  return new Response(null,{status:204,headers:{'Access-Control-Allow-Origin':ORIGIN,'Access-Control-Allow-Methods':'GET','Access-Control-Allow-Headers':'Authorization, Accept','Cache-Control':'no-store','Vary':'Origin'}});
 }
 if(!env.ATHENA_V06_SYNTHETIC_KV||!env.V06_READ_TOKEN||!env.V06_WRITE_TOKEN||env.V06_READ_TOKEN===env.V06_WRITE_TOKEN)return json({status:'LOCKED'},503,origin);
 const raw=request.headers.get('Authorization')||'',token=raw.startsWith('Bearer ')?raw.slice(7):'';
 if(request.method==='GET'){
  if(!await eq(token,env.V06_READ_TOKEN))return json({status:'DENIED'},403,origin);
  const value=await env.ATHENA_V06_SYNTHETIC_KV.get(KEY);
  return value?new Response(value,{headers:{'Content-Type':'application/json','Cache-Control':'no-store',...(origin===ORIGIN?{'Access-Control-Allow-Origin':ORIGIN}:{})}}):json({status:'UNAVAILABLE'},404,origin);
 }
 if(request.method==='PUT'){
  if(!await eq(token,env.V06_WRITE_TOKEN))return json({status:'DENIED'},403,origin);
  if(request.headers.get('content-type')?.split(';')[0].trim()!=='application/json')return json({status:'INVALID'},415,origin);
  const bytes=new Uint8Array(await request.arrayBuffer());if(bytes.length>MAX)return json({status:'TOO_LARGE'},413,origin);
  let d;try{d=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes))}catch{return json({status:'BAD_JSON'},400,origin)}
  if(!valid(d))return json({status:'INVALID_SCHEMA_OR_NOT_SYNTHETIC'},422,origin);
  await env.ATHENA_V06_SYNTHETIC_KV.put(KEY,JSON.stringify(d));
  return json({status:'ACCEPTED_SYNTHETIC_ONLY'},200,origin);
 }
 return json({status:'DENIED'},405,origin);
}};

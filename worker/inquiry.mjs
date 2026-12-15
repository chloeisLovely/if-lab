// Cloudflare Worker: only the IF LAB same-origin inquiry endpoint.
const ORIGIN = 'https://iflabnext.com';
const ASNM = 'ASNM 서비스 문의';
const SERVICES = new Set(['AI·AX 교육 / 워크숍', '데이터 분석 / AI 솔루션', '교육과정 / 콘텐츠 개발', '항공우주·공학·창업 융합교육', ASNM, '기타 협업 / 강연']);
const MAX_BYTES = 16384;
const API_ORIGIN = 'https://inquiry.iflabnext.com';
const CORS = {'access-control-allow-origin':ORIGIN,'vary':'Origin','cache-control':'no-store','x-content-type-options':'nosniff'};
function result(status, code) {
  return Response.json(status === 200 ? {ok:true} : {ok:false,code}, {
    status, headers: CORS
  });
}
async function body(request) {
  if (Number(request.headers.get('content-length')) > MAX_BYTES || !request.body) return null;
  const reader = request.body.getReader();
  const decoder = new TextDecoder('utf-8', {fatal:true,ignoreBOM:false});
  let total=0, text='';
  try {
    while (true) {
      const {done,value}=await reader.read();
      if (done) break;
      total+=value.byteLength;
      if (total>MAX_BYTES) { await reader.cancel(); return null; }
      text+=decoder.decode(value,{stream:true});
    }
    return JSON.parse(text+decoder.decode());
  } catch { return null; }
  finally { reader.releaseLock(); }
}
function fields(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data) || data.consent !== true) return null;
  const out={};
  for (const [key,max,required] of /** @type {Array<[string, number, boolean]>} */ ([['organization',100,true],['name',100,true],['email',160,true],['service',100,true],['message',1800,true],['schedule',100,false],['participants',5,false],['budget',100,false],['token',2048,true]])) {
    if (typeof data[key] !== 'string') return null;
    const value=data[key].trim();
    if ((required && !value) || value.length > max || value.includes('\0')) return null;
    out[key]=value;
  }
  if (!SERVICES.has(out.service) || !/^[^\s@<>\x00-\x1f\x7f,;]+@[^\s@<>\x00-\x1f\x7f,;]+\.[^\s@<>\x00-\x1f\x7f,;]+$/.test(out.email)) return null;
  if (out.participants && (!/^\d+$/.test(out.participants) || +out.participants<1 || +out.participants>10000)) return null;
  if (out.service === '데이터 분석 / AI 솔루션') out.participants='';
  return out;
}
export default {
  async fetch(request,env) {
    const url=new URL(request.url);
    if ((url.origin!==ORIGIN && url.origin!==API_ORIGIN) || url.pathname!=='/api/inquiry' || url.search) return result(404,'not_found');
    if (request.method==='GET') return result(405,'method_not_allowed');
    if (request.headers.get('origin')!==ORIGIN) return result(403,'origin');
    if (request.method==='OPTIONS') return new Response(null,{status:204,headers:{...CORS,'access-control-allow-methods':'POST','access-control-allow-headers':'content-type','access-control-max-age':'600'}});
    if (request.method!=='POST') return result(405,'method_not_allowed');
    if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get('content-type')||'')) return result(415,'content_type');
    try {
      if (!env.TURNSTILE_SECRET || !env.IFLAB_DESTINATION || !env.ASNM_DESTINATION || !env.INQUIRY_LIMIT || !env.SEND_EMAIL) return result(503,'unavailable');
      const ip=request.headers.get('cf-connecting-ip')||'unknown';
      const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(Math.floor(Date.now()/3600000)+':'+ip));
      const key=Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('');
      if (!(await env.INQUIRY_LIMIT.limit({key})).success) return result(429,'rate_limit');
      const data=fields(await body(request));
      if (!data) return result(400,'invalid');
      const check=await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify',{
        method:'POST',body:new URLSearchParams({secret:env.TURNSTILE_SECRET,response:data.token})
      });
      if (!check.ok) return result(503,'unavailable');
      const verified=await check.json();
      if (!verified.success || verified.hostname!=='iflabnext.com' || verified.action!=='project-inquiry') return result(403,'verification');
      const labels=[['기관 / 소속','organization'],['담당자 성함','name'],['회신 이메일','email'],['관심 분야','service'],['희망 일정','schedule'],['참여 인원','participants'],['예산 범위','budget'],['프로젝트 이야기','message']];
      const text=labels.filter(([,key])=>data[key]).map(([label,key])=>label+': '+data[key]).join('\n\n');
      const isAsnm=data.service===ASNM;
      await env.SEND_EMAIL.send({
        from:'contact@iflabnext.com',
        to:env.IFLAB_DESTINATION,
        ...(isAsnm ? {cc:env.ASNM_DESTINATION} : {}),
        subject:'['+(isAsnm?'ASNM':'IF LAB')+' 홈페이지 문의] '+data.service,
        text, replyTo:data.email
      });
      return result(200);
    } catch {
      // Do not log or return personal information, email addresses, or provider errors.
      return result(503,'unavailable');
    }
  }
};

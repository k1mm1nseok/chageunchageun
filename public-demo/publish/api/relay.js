const crypto=require('node:crypto');
const {isIP}=require('node:net');
const {getCache}=require('@vercel/functions');
const prod='chageunchageun.vercel.app';
const cutoff=4194304;
const pause=n=>new Promise(r=>setTimeout(r,n));
const failed='지금은 새 문서를 분석할 수 없어요. 예시 문서는 열어 볼 수 있어요.';
const busy='다른 문서를 읽고 있어요. 잠시 뒤 다시 시도해 주세요.';
const valid=x=>/^[a-f0-9]{32}$/.test(x||'');
const signed=(x,y)=>/^[a-f0-9]{64}$/.test(x||'')&&crypto.timingSafeEqual(Buffer.from(x),Buffer.from(y));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const stamp=()=>Math.floor(Date.now()/1000);
function seal(key,aad,b){
 const iv=crypto.randomBytes(12),c=crypto.createCipheriv('aes-256-gcm',key,iv);
 c.setAAD(Buffer.from(aad));
 return Buffer.concat([iv,c.update(b),c.final(),c.getAuthTag()]);
}
function open(key,aad,b){
 const c=crypto.createDecipheriv('aes-256-gcm',key,b.subarray(0,12));
 c.setAAD(Buffer.from(aad));c.setAuthTag(b.subarray(-16));
 return Buffer.concat([c.update(b.subarray(12,-16)),c.final()]);
}
module.exports=async(req,res)=>{
 const reject=(status,error)=>res.status(status).json({error});
 res.setHeader('Cache-Control','private, no-store');
 res.setHeader('X-Content-Type-Options','nosniff');
 const type=req.headers['content-type'],op=req.query.op,worker=op==='pull'||op==='finish';
 if(req.method!=='POST'||req.headers.host!==prod||(!worker&&(req.headers.origin!=='https://'+prod||req.headers['x-reader-token']!=='public')))return reject(403,'차근차근에서 다시 열어 주세요.');
 if(!((op==='prepare'&&['image/png','image/jpeg'].includes(type))||(op==='notice'&&type==='application/pdf')||(worker&&type==='application/octet-stream')))return reject(415,'PDF 또는 사진을 선택해 주세요.');
 const secret=process.env.CC_GATE_KEY;
 if(!/^[a-f0-9]{64}$/.test(secret||''))return reject(503,failed);
 const mac=t=>crypto.createHmac('sha256',secret).update(t).digest('hex');
 const key=Buffer.from(mac('bridge-v1'),'hex');
 try{
 const chunks=[];let size=0;
 for await(const c of req){size+=c.length;if(size>cutoff+(worker?2048:0))return reject(413,'4MB 이하로 올려 주세요.');chunks.push(c)}
 const body=Buffer.concat(chunks);
 const cache=getCache({namespace:'cc206b-'+mac('room').slice(0,16)});
 const put=(k,v,ttl=30)=>cache.set(k,v,{ttl,name:''});
 const save=async(id,blob)=>{
   const s=blob.toString("base64"),pieces=[];for(let i=0;i<s.length;i+=900000)pieces.push(s.slice(i,i+900000));
   await Promise.all(pieces.map((s,i)=>put(id+i,s)));
   await put(id,pieces.length);
 };
 const take=async(id,n)=>{
   if(!Number.isInteger(n)||n<1||n>8)throw Error();
   let parts=await Promise.all(Array.from({length:n},(_,i)=>cache.get(id+i)));
   if(parts.some(x=>typeof x!=='string'))throw Error();
   await Promise.all([cache.delete(id),...parts.map((s,i)=>cache.delete(id+i))]);
   return Buffer.from(parts.join(''),'base64');
 };
 if(worker){
   const t=req.headers['x-time'],id=req.headers['x-job'];
   if(!valid(id)||!/^\d{10}$/.test(t)||Math.abs(stamp()-Number(t))>30||!signed(req.headers['x-access'],mac([op,t,id,sha(body)].join('|'))))return reject(403,failed);
   if(op==='pull'){
     const job=await cache.get('next');
     if(!valid(job)||await cache.get('picked'+job)){
       if(Number(body.toString())===1)await put('ready',stamp(),20);
       res.statusCode=204;return res.end();
     }
     const count=await cache.get('in'+job);
     if(!count){res.statusCode=204;return res.end()}
     const b=await take('in'+job,count);
     await put('picked'+job,1,45);
     await put('busy',job,205);
     await put('next','-',4);
     res.setHeader('Content-Type','application/octet-stream');res.setHeader('x-job',job);return res.end(b);
   }
   if(id!==await cache.get('busy'))return reject(409,failed);
   await save('out'+id,body);
   await put('busy','-',4);await put('ready',stamp(),20);
   res.statusCode=204;return res.end();
 }
 const ip=(req.headers['x-vercel-forwarded-for']||req.headers['x-real-ip']||'').split(',')[0].trim();
 if(!isIP(ip))return reject(403,'접속 정보를 확인할 수 없어요.');
 if(!size)return reject(400,'빈 파일입니다.');
 if(valid(await cache.get('busy'))||valid(await cache.get('next')))return reject(429,busy);
 if(!(Number(await cache.get('ready'))>=stamp()-19))return reject(503,failed);
 const who=mac('visitor:'+ip+':'+Math.floor((stamp()+32400)/86400));
 const id=crypto.randomBytes(16).toString('hex');
 const header=Buffer.from([op,type,who,stamp()].join('|')+'\n');
 await save('in'+id,seal(key,'in'+id,Buffer.concat([header,body])));
 await put('next',id,21);
 const start=Date.now();
 while(Date.now()-start<195000){
   await pause(Date.now()-start<9000?500:1400);
   const n=await cache.get('out'+id);
   if(n){
     const data=open(key,'out'+id,await take('out'+id,n));
     const idx=data.indexOf(10);if(idx<0||idx>100)throw Error();
     const [code,mime]=data.subarray(0,idx).toString().split('|');
     if(!['application/pdf','application/json','application/x-ndjson'].includes(mime)||!/^[245]\d\d$/.test(code))throw Error();
     res.statusCode=+code;res.setHeader('Content-Type',mime);return res.end(data.subarray(idx+1));
   }
   if(Date.now()-start>22000&&(await cache.get('busy'))!==id&&!await cache.get('out'+id))return reject(503,failed);
 }
 return reject(504,failed);
 }catch(e){console.error('relay',op==='notice'?'notice':worker?'worker':'prepare',e.name);return reject(503,failed)}
};

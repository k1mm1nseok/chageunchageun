"""Outbound-only demo worker. No tunnel, visitor files or credentials written to logs."""
import os,time,secrets,hmac,hashlib,re,json
from pathlib import Path
import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
url='https://chageunchageun.vercel.app/api/relay?op='
secret=(Path(os.environ['CC_STATE'])/'key').read_text().strip().encode()
if not re.fullmatch(b'[0-9a-f]{64}',secret):raise RuntimeError()
def sha(data):return hashlib.sha256(data).hexdigest()
def mac(s):return hmac.new(secret,s.encode(),hashlib.sha256).hexdigest()
cipher=AESGCM(bytes.fromhex(mac('bridge-v1')))
def stamp():return str(int(time.time()))
session=requests.Session()
def post(op,job,body):
    ts=stamp()
    headers={'Content-Type':'application/octet-stream','x-time':ts,'x-job':job,
        'x-access':mac('|'.join([op,ts,job,sha(body)]))}
    r=session.post(url+op,data=body,headers=headers,timeout=(6,18),allow_redirects=False)
    if r.status_code not in (200,204):raise RuntimeError(str(r.status_code))
    return r
def serve(job,b):
    raw=cipher.decrypt(b[:12],b[12:],('in'+job).encode())
    head,content=raw.split(b'\n',1)
    op,t,who,when=head.decode().split('|')
    if op not in ('notice','prepare') or abs(int(when)-time.time())>35:raise ValueError()
    ts=stamp()
    headers={'Content-Type':t,'x-time':ts,'x-once':job,'x-subject':who,
             'x-access':mac('|'.join([op,t,who,ts,job,sha(content)]))}
    r=requests.post('http://127.0.0.1:18876/'+op,data=content,headers=headers,timeout=(2,180),allow_redirects=False)
    mime=r.headers['Content-Type'].split(';')[0]
    if len(r.content)>4194304:raise ValueError()
    return (str(r.status_code)+'|'+mime+'\n').encode()+r.content
def run():
    last=0;errors=0;ready=False
    while True:
        try:
            beat=time.monotonic()-last>7
            r=post('pull',secrets.token_hex(16),b'1'if beat else b'0')
            if beat:last=time.monotonic()
            if not ready:print('connected',flush=True);ready=True
            errors=0
            if r.status_code==204:
                time.sleep(3.2);continue
            job=r.headers['x-job']
            if not re.fullmatch('[a-f0-9]{32}',job):raise ValueError()
            start=time.monotonic()
            try:result=serve(job,r.content)
            except Exception as e:
                print('processing',type(e).__name__,flush=True)
                result=b'503|application/json\n'+json.dumps(dict(error='분석 서버에 연결하지 못했어요. 예시 문서를 열어 주세요.')).encode()
            iv=os.urandom(12)
            data=iv+cipher.encrypt(iv,result,('out'+job).encode())
            for trial in range(3):
                try:post('finish',job,data);break
                except Exception:
                    if trial==2:raise
                    time.sleep(1)
            print(result[:3].decode(),round(time.monotonic()-start,2),flush=True)
            del result,r,data
        except Exception as e:
            errors+=1;ready=False
            if errors<=2:print('waiting',type(e).__name__,str(e)if isinstance(e,RuntimeError) else '',flush=True)
            time.sleep(min(30,errors*3))
if __name__=='__main__':run()

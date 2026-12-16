from http.client import HTTPConnection
import hashlib,hmac,threading,http.client,json,secrets,time,os,tempfile,sys
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory() as d:
 os.environ.update(CC_STATE=d,NOTICE_RUN_BUDGET=d,NOTICE_CAP_MICRO='1000000')
 Path(d,'key').write_text(secrets.token_hex(32))
 import listen as g
 with g.Limited(('127.0.0.1',0),g.Handler)as http:
  threading.Thread(target=http.serve_forever,daemon=True).start()
  def call(body=b'%PDF-1.4',op='notice',who='0'*64,good=True,nonce=None,ts=None):
   nonce=nonce or secrets.token_hex(16)
   t={'prepare':'image/png'}.get(op,'application/pdf')
   ts=ts or str(int(time.time()))
   sig=hmac.new(g.key,'|'.join([op,t,who,ts,nonce,hashlib.sha256(body).hexdigest()]).encode(),hashlib.sha256).hexdigest()
   c=HTTPConnection(*http.server_address,timeout=20)
   c.request('POST','/'+op,body,{'Content-Type':t,'x-time':ts,'x-subject':who,'x-once':nonce,'x-access':sig if good else 'a'*64})
   r=c.getresponse();v=r.read();c.close();return r.status,v
  traces=[]
  def fake(b,p,progress):
   traces.append(p);(p/'input').write_bytes(b);progress({'type':'preview','raw':'PRIVATE'})
   return dict(title='OK',request_id='PRIVATE',retrieval='PRIVATE')
  with patch.object(g.service,'analyze_pdf',fake):
   assert call(good=False)[0]==403 and call(ts='1000000000')[0]==403 and call(op='roles')[0]==404
   assert call(body=b'fake')[0]==422 and len(traces)==0
   nonce=secrets.token_hex(16);res=call(nonce=nonce);assert res[0]==200 and b'PRIVATE' not in res[1] and b'OK'in res[1]
   assert call(nonce=nonce)[0]==429 and call()[0]==200 and call()[0]==200 and call()[0]==429
   assert not any(p.exists()for p in traces)
   g.busy.acquire();assert call(who='1'*64)[0]==429;g.busy.release()
   for _ in range(17):assert call(who=secrets.token_hex(32))[0]==200
   assert call(who=secrets.token_hex(32))[0]==429
   assert len(traces)==20
  http.shutdown()
 print('checked signature, replay, MIME, daily per visitor & shared caps, concurrency, temp cleanup, output redaction')

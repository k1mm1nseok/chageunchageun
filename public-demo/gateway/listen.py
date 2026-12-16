"""Short-lived school demonstration gateway. Only signed, same-site POST requests."""
import os,sys,threading,time,tempfile,json,sqlite3,hmac,hashlib,re,signal,secrets
from pathlib import Path
from contextlib import closing
from http.server import BaseHTTPRequestHandler,HTTPServer
from socketserver import ThreadingMixIn
os.umask(0o077)
import service
from run_spend import transaction
from server import warm_search
limit=4*1024**2
service.MAX_UPLOAD=limit
service.MAX_PAGES=12
base=Path(os.environ['CC_STATE'])
base.mkdir(parents=True,exist_ok=True,mode=0o700)
key=(base/'key').read_text().strip().encode()
if not re.fullmatch(b'[a-f0-9]{64}',key):raise RuntimeError('Missing gateway key')
busy=threading.BoundedSemaphore(1)
def valid(path,t,identity,ts,nonce,payload,signature):
    if not (re.fullmatch('[a-f0-9]{64}',identity) and re.fullmatch('[0-9]{10}',ts) and abs(int(ts)-time.time())<75
            and re.fullmatch('[a-f0-9]{32}',nonce) and re.fullmatch('[a-f0-9]{64}',signature)):return False
    raw='|'.join((path,t,identity,ts,nonce,hashlib.sha256(payload).hexdigest())).encode()
    return hmac.compare_digest(signature,hmac.new(key,raw,hashlib.sha256).hexdigest())
def quota(op,identity,nonce):
    now=int(time.time());day=(now+32400)//86400
    with closing(sqlite3.connect(base/'counts.db',timeout=3))as db,db:
        db.execute('begin immediate')
        db.execute('create table if not exists uses (day integer, who text, kind text, nonce text unique, at integer)')
        db.execute('delete from uses where day<?',(day-1,))
        if db.execute('select 1 from uses where nonce=?',(nonce,)).fetchone():return False
        total,mine=db.execute('select count(*),coalesce(sum(who=?),0) from uses where day=? and kind=?',(identity,day,op)).fetchone()
        if total>=(20 if op=='notice' else 40)or mine>=(3 if op=='notice' else 6):return False
        db.execute('insert into uses values(?,?,?,?,?)',(day,identity,op,nonce,now))
        return True
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,code,data,mime='application/json'):
        if isinstance(data,dict):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def reject(self,code,message):return self.reply(code,dict(error=message))
    def do_POST(self):
        self.connection.settimeout(16)
        if self.path not in ('/notice','/prepare'):return self.reject(404,'주소를 확인해 주세요.')
        op=self.path[1:];h=self.headers;t=h.get('Content-Type','')
        if not ((op=='notice' and t=='application/pdf')or(op=='prepare'and t in ('image/png','image/jpeg'))):return self.reject(415,'파일 형식을 확인해 주세요.')
        if not h.get('x-access'):return self.reject(403,'접근할 수 없어요.')
        length=h.get('Content-Length','')
        if not re.fullmatch('[0-9]{1,8}',length)or not 0<int(length)<=limit:return self.reject(413,'4MB 이하의 파일을 선택하세요.')
        body=self.rfile.read(int(length));who=h.get('x-subject','');nonce=h.get('x-once','')
        if not valid(op,t,who,h.get('x-time',''),nonce,body,h['x-access']):return self.reject(403,'차근차근에서 다시 시도해 주세요.')
        if not body.startswith({'application/pdf':b'%PDF-','image/jpeg':b'\xff\xd8\xff','image/png':b'\x89PNG\r\n\x1a\n'}[t]):return self.reject(422,'문서가 열리지 않아요. 파일 형식을 확인해 주세요.')
        if not busy.acquire(False):return self.reject(429,'다른 문서를 읽고 있어요. 잠시 뒤 다시 시도해 주세요.')
        try:
            if not quota(op,who,nonce):return self.reject(429,'오늘 분석할 수 있는 횟수를 다 썼어요. 예시 문서는 계속 열 수 있어요.')
            if op=='prepare':
                try:data=service.prepare_image(body)
                except Exception:return self.reject(422,'사진을 읽을 수 없어요. 밝고 선명한 사진을 선택해 주세요.')
                if len(data)>limit:return self.reject(413,'사진 크기를 줄여 주세요.')
                return self.reply(200,data,'application/pdf')
            with transaction(os.environ['NOTICE_RUN_BUDGET'])as db:
                cost=db.execute('select coalesce(sum(counted),0) from calls').fetchone()[0]
            if cost+100000>int(os.environ['NOTICE_CAP_MICRO']):return self.reject(503,'시연 분석 한도에 도달했어요. 예시 문서를 열어 주세요.')
            self.send_response(200);self.send_header('Content-Type','application/x-ndjson');self.send_header('Cache-Control','no-store');self.send_header('Connection','close');self.end_headers()
            stop=threading.Event();lock=threading.Lock()
            def send(x):
                with lock:
                    self.wfile.write((json.dumps(x,ensure_ascii=False)+'\n').encode());self.wfile.flush()
            def heartbeat():
                while not stop.wait(12):
                    try:send(dict(type='working'))
                    except OSError:return
            def progress(e):
                if e.get('type') in ('preview','review'):send(dict(type=e['type']))
            threading.Thread(target=heartbeat,daemon=True).start()
            try:
                with tempfile.TemporaryDirectory(prefix='cc-visit-')as d:
                    result=service.analyze_pdf(body,Path(d),progress=progress)
                    for field in ['request_id','retrieval','stage_seconds','model','generation_pipeline']:result.pop(field,None)
                    if '/Users/' in json.dumps(result,ensure_ascii=False):raise ValueError()
                stop.set();send(dict(type='done',result=result))
            except Exception as e:
                stop.set()
                msg='문서를 읽지 못했어요. 글자가 선명한 공개 문서로 다시 시도해 주세요.'
                if isinstance(e,service.ReaderError):
                    if '12쪽' in str(e):msg='PDF는 12쪽 이내로 나누어 올려 주세요.'
                    elif e.status>=500:msg='지금은 새 분석을 이용할 수 없어요. 예시 문서를 확인해 주세요.'
                send(dict(type='error',error=msg))
            finally:stop.set()
        finally:busy.release()
class Limited(ThreadingMixIn,HTTPServer):
    daemon_threads=False
    slots=threading.BoundedSemaphore(8)
    def get_request(self):
        c,a=super().get_request();c.settimeout(16);return c,a
    def process_request(self,c,a):
        if not self.slots.acquire(False):return self.shutdown_request(c)
        super().process_request(c,a)
    def process_request_thread(self,*a):
        try:super().process_request_thread(*a)
        finally:self.slots.release()
    def handle_error(self,*a):pass
if __name__=='__main__':
    if service.MODEL!='gpt-6-luna' or not service.api_key():sys.exit('Luna configuration missing')
    if not Path(os.environ['NOTICE_RUN_BUDGET'],'costs.sqlite3').exists()or int(os.environ['NOTICE_CAP_MICRO'])>50000000:sys.exit('Budget guard missing')
    with Limited(('127.0.0.1',int(os.getenv('CC_PORT','18876'))),Handler) as http:
        print('Gateway ready',flush=True)
        threading.Thread(target=warm_search,daemon=True).start()
        http.serve_forever()

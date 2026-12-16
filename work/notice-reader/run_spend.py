"""Opt-in offline ledger for authorized, bounded Luna evaluations.

Micro USD accounting, atomic reservations between concurrent clients, no
credentials or document contents. A failure without usage keeps its full cap.
"""
from contextlib import contextmanager
import json, os, sqlite3, time, math
from pathlib import Path
LIMIT=50_000_000
class Denied(Exception):pass

def rate(usage):
    i,o=usage['input_tokens'],usage['output_tokens']
    d=usage.get('input_tokens_details',{})
    cached,w=d.get('cached_tokens',0),d.get('cache_write_tokens',0)
    s=d.get('cache_write_tokens_details',{}).get('ttl_30m_tokens',0)
    if not all(type(n)==int and n>=0 for n in (i,o,cached,w,s)) or cached+w>i or w<s:raise ValueError()
    # Rates are USD per million. Charge unknown write lifetimes at the high rate.
    nominal=(i-w-cached)*.10+cached*.01+s*.125+(w-s)*.25+o*.50
    # Keep this stricter charge for budget decisions, including cache writes
    # at up to 0.50 per million, even if ordinary context was billed.
    upper=math.ceil(i*.50+o*.75)
    return nominal,upper
@contextmanager
def transaction(root):
    p=Path(root);p.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(p/'costs.sqlite3',timeout=20,isolation_level=None)
    try:
        db.execute('BEGIN IMMEDIATE')
        db.execute('''CREATE TABLE IF NOT EXISTS calls (id INTEGER PRIMARY KEY,
        initiated INTEGER, group_id TEXT, dest TEXT, cap INTEGER, counted INTEGER, estimated REAL,
        input INTEGER, output INTEGER, state TEXT)''')
        yield db
        db.commit()
    except BaseException:
        db.rollback();raise
    finally:db.close()
def reserve(payload,folder,root):
    if not root:return None
    if (payload.get('model')!='gpt-6-luna' or payload.get('tools') or
        payload.get('service_tier','default')!='default' or payload.get('store')!=False or not isinstance(payload.get('input'),str)):
        raise Denied('설정한 평가 모델과 요청 형식을 확인해 주세요.')
    n=payload.get('max_output_tokens')
    if type(n)!=int or not 0<n<=30000:raise Denied('출력 한도가 범위 밖입니다.')
    # UTF-8 bytes upper bound text token count. Also allow for hidden
    # framing & schema overhead. Minimum cap far exceeds normal request.
    bound=math.ceil((len(json.dumps(payload,ensure_ascii=False).encode())+32768)*.50+n*.75)
    bound=max(bound,100000)
    with transaction(root) as db:
        used=db.execute('SELECT coalesce(sum(counted),0) FROM calls').fetchone()[0]
        ceiling=min(LIMIT,int(os.environ.get('NOTICE_CAP_MICRO',LIMIT)))
        if used+bound>ceiling:raise Denied('이번 평가에 정한 호출 한도에 도달했어요.')
        i=db.execute("INSERT INTO calls(initiated,group_id,dest,cap,counted,state) VALUES (?,?,?,?,?,'unconfirmed')",
            (int(time.time()),os.environ.get('NOTICE_RUN_NAME','run'),str(Path(folder).resolve()),bound,bound)).lastrowid
    return root,i
def settle(ticket,result):
    if ticket is None:return
    root,i=ticket
    if not str(result.get('model','')).startswith('gpt-6-luna'):return
    u=result.get('usage')
    try:nominal,safe=rate(u)
    except (TypeError,KeyError,ValueError):return
    with transaction(root) as db:
        db.execute('UPDATE calls SET counted=?,estimated=?,input=?,output=?,state=? WHERE id=? AND estimated IS NULL',
            (safe,nominal,u['input_tokens'],u['output_tokens'],result.get('status','unknown'),i))
def report(root):
    with transaction(root) as db:
        return [dict(group=a,calls=b,estimated_usd=round((c or 0)/1e6,9),upper_usd=d/1e6,
                unconfirmed=e,input_tokens=f,output_tokens=g) for a,b,c,d,e,f,g in db.execute(
                'SELECT group_id,count(*),sum(estimated),sum(counted),sum(estimated IS NULL),sum(input),sum(output) FROM calls GROUP BY group_id')]
if __name__=='__main__':
 import sys
 print(json.dumps(report(sys.argv[1]),indent=1))

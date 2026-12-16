"""Keep a receipt deadline tied to the actual event that must finish.
No inference from an office's closing time or from an adjacent date.
"""
import re
from fact_checks import normalize

_KIND={
    '도착':'도착해야','수신':'수신되어야','납부':'납부해야',
    '제출':'제출해야','접수':'접수되어야','입금':'입금되어야',
    '신청':'신청해야','결제':'결제해야','등록':'등록해야',
}
_CLOCK=r'(?<![0-9])(?:[01]?\d|2[0-3]):[0-5]\d(?![:0-9])'
_LIMIT=re.compile(r'^[※□▶＊*○●◦\-]?(?P<day>(?:접수|신청|지급|납부|제출|등록)?마감일|마지막날|당일|최종일)?(?P<clock>'+_CLOCK+r')까지(?P<event>'+ '|'.join(_KIND)+r')(?:한것|분|완료분|된것)에한(?:함|합니다)(?:[.(（]?(?P<call>접수(?:여부)?전화확인필수)[)）]?)?[.]?$')
def squeeze(s):return re.sub(r'\s+','',s)
def parse(line):
    if not re.search('한함|한합니다',line) or len(line)>116:return
    # Parse time before joining spaces. + signs, extensions and ranges
    # cannot be treated as times.
    t=squeeze(normalize(line.strip(),''))
    m=_LIMIT.fullmatch(t)
    if m and ('(' in t)==(')' in t):return m.groupdict()
def literal(u):
    if (u.get('kind')!='text' or any(u.get(k)for k in ('ocr','parent_id','unresolved_columns','table_cells','source_quality','diagram_context','layout_quality','form_scope'))):return
    note=parse(u['text'])
    if not note:return
    d=note['day'] or ''
    if d.endswith('마감일') and d!='마감일':d=d[:-3]+' 마감일'
    hh,mm=note['clock'].split(':')
    word='오후' if int(hh)>=12 else '오전'
    clock=f'{word} {int(hh)%12 or 12}시'+(f' {int(mm)}분'if int(mm)else'')
    if int(hh) in (0,12):clock=note['clock']
    text=(d+' '+clock+'까지 '+_KIND[note['event']]+' 해요.').strip()
    if note['call']:text+=' 접수됐는지 꼭 전화로 확인하세요.'
    return note['event']+' 마감 시각',text
def constraint(source):
    if not re.search(r'(?:도착|수신|납부|제출|접수|입금|신청|결제|등록)(?:한것|분|완료분|된것)\s*에\s*한',source):return
    lines=source.strip().splitlines()
    if not 1<=len(lines)<=3:return
    note=parse(lines[-1])
    if not note:return
    prior='\n'.join(lines[:-1])
    if prior and (len(prior)>138 or not re.match(r'^[^가-힣a-zA-Z0-9]*(?:[가-힣]{1,10})?(?:기간|기한|일정|일시|마감)[:：]?',squeeze(prior)) or
       re.search(r'제외|경우|다만|조건|한함|우편|방문|메일|필수|가능|제한|특례|중단|불가|소인|이후|만가능|선착순|\d\s*[:시]\s*\d',prior)):return
    return note
def matches(note,text):
    t=normalize(text,'')
    times=re.findall(_CLOCK,t)
    if len(times)!=1 or tuple(map(int,times[0].split(':')))!=tuple(map(int,note['clock'].split(':'))):return False
    phrase=squeeze(t[t.index(times[0])+len(times[0]):])
    # Accept a locative, never a second route, a conditional result or an
    # attempted delivery. The participle must express the same obligation.
    event=note['event']
    verb=re.escape(event)+r'(?:해|돼|되어|하여|되)야(?:만|하|해|돼|접수|인정|유효|완료|가능)'
    if not re.match(r'까지(?:(?:서류|신청서|지원서|신고서|우편물|원서|자료|신청비|입금액)(?:이|가|을|를))?(?:[가-힣]{1,10}(?:에|으로|로))?'+verb,phrase):return False
    if re.search(r'소인|무관|아니어도|않아도|안해도|상관없|늦어도괜찮|이후에도|다음날|한경우만|발송하면|보내면|보내도|기한이아니|착하지않|분이면|예외|필요없',squeeze(t)):return False
    if note['day']:
        if note['day'].endswith('마감일'):
            if note['day'] not in squeeze(t) and not (note['day']=='마감일' and '마감'in t):return False
        elif note['day'] not in squeeze(t):return False
    return True
def restore(source,text):
    note=constraint(source)
    if note and note['call'] and '전화' not in text and len(text)<475 and not re.search(r'연락|필요없|선택|우편만|이메일만|일부만|방문만',squeeze(text)) and matches(note,text):
        return text.rstrip()+(' ' if text.endswith(('.','!','?'))else '. ')+'접수됐는지 꼭 전화로 확인하세요.'
    return text
def proved(source,text):
    note=constraint(source)
    if not note or not matches(note,text):return False
    if note['call'] and re.search('전화.{0,12}(?:않아도|아니어도|할필요가?없|선택|가능하|경우만|경우에만)',squeeze(text)):return False
    if note['call'] and not re.search(r'(?:꼭|반드시)전화로확인(?:하|해)|전화로(?:꼭|반드시)확인(?:하|해)|전화로확인해야',squeeze(text)):return False
    return True

"""An independent, lossless reading of explicitly labelled submission cells.

Keep separate tasks attached to their documents. The official's own
lookups and prices stay represented by the other columns. This does
not reinterpret arbitrary prose, issue an eligibility ruling, or guess
from the presence of an empty photo, signature or attachment box.
"""
import re
from collections import defaultdict,Counter
from form_fields import roles,tight
from ko_particles import particle
from source_duties import material_missing
from notice_relations import flat

_FORMS=r'(?:신분증명서|신분증|등록증|면허증|증명서|확인서|동의서|신청서|추천서|진단서|수료증|통장|승인서|원본|사본|사진|영수증|위임장|등본|초본|이력서|여권|도장|서약서|증서|자격증|계약서|신고서|지정서|발급증|첨부자료|진술서|확약서|허가증|각서|안내서|이용증|결과서|성적표|성적증명서|증빙자료|명세서|기록부|증명원)'
_ATOM=re.compile(rf'[가-힣0-9 ]{{0,24}}{_FORMS}(?:\s*(?:[1-9]\d?)(?:부|통|장|매|개))?')
_PICTURE=re.compile(r'(?P<clock>신청일|접수일|공고일|발급일|제출일)(?P<ref>부터|기준|전)?(?P<period>\d{1,2}(?:개월|일|달|년))(?P<op>이?내)(?:에)?(?:촬영한|촬영된|찍은)(?P<type>증명|컬러|여권용|반명함)?사진(?P<size>\(\d+(?:[.]\d+)?(?:cm|mm|㎝|㎜|센티미터)[×xX*]\d+(?:[.]\d+)?(?:cm|mm|㎝|㎜|센티미터)\))?\s*(?P<n>[1-9]\d?(?:장|매))')
_RETURN=re.compile(r'(?:(?:신청인|신고인|민원인|신청자)(?:이)?(?:제출한|제출)서류중)?(?P<item>[가-힣]{2,18})(?:은|는|을|를)확인후(?:반환(?:합니다)?|돌려드립니다|돌려줍니다)[.]?')
_PROXY=re.compile(r'(?:대리신청(?:을)?(?:하는경우|시)|대리인(?:이)?신청(?:하는경우|시)|대리인방문시)[:：]?(?P<items>[가-힣0-9,]+)[.]?')
_CUE=re.compile('제외|아닌|만가능|경우|때에만|한정|인경우|대상자만|미성년인|없으면|필요하면|해당되면|예외|미제출|추가로|한함|면제|선택|가능|하지|해당|불가|필요시|없는|않은|제출할|또는|중하나|중택|이나|이하|이상|초과|미만|이외|대체|한하여|의경우|만내|생략|대신|분실시|해당시|공동이용|원칙|신청시|필요한|직접제출')
_NOTE=re.compile(r'(?<![가-힣0-9])(?:[1-9]\d?[.)]|[①-⑳])\s*(?=[가-힣])')
def normal(raw):return ' '.join(raw.split())
def title(raw):
    name=normal(raw)
    if not re.fullmatch(r'[가-힣0-9A-Za-z ()]{2,45}',name) or _CUE.search(tight(name)):return
    return name
def item(s):
    q=tight(s)
    if not q or _CUE.search(q):return
    m=_PICTURE.fullmatch(q)
    if m:
        ref=m['ref']or ''
        if ref=='전':ref=' 전'
        elif ref=='기준':ref=' 기준'
        return (m['clock']+ref+' '+m['period']+' 안에 찍은 '+((m['type']+' ')if m['type']else '')+
            '사진'+(m['size']or '')+' '+m['n'])
    if not _ATOM.fullmatch(normal(s)) and not _ATOM.fullmatch(q):return
    v=re.sub(r'(?<=[가-힣])(?=\d+(?:부|통|장|매|개)$)',' ',normal(s))
    return re.sub(r'(\d)\s+(?=부$|통$|장$|매$|개$)',r'\1',v)

def together(items,particle_key='과'):
    if len(items)==1:return items[0]
    return ', '.join(items[:-1])+particle(items[-2],particle_key)+' '+items[-1]

def unpack(s):
    if not s or len(s)>470 or re.search(r'또는|(?<![가-힣])택\s*\d|\bOR\b|\[표시 없음\]',s):return
    a,*notes=s.split('※')
    positions=list(_NOTE.finditer(a))
    if positions:
        if len(positions)>7 or a[:positions[0].start()].strip():return
        values=[]
        for n,m in enumerate(positions,1):
            if m[0].strip() not in (str(n)+'.',str(n)+')',chr(ord('①')+n-1)):return
            values.append(a[m.end():positions[n].start()if n<len(positions)else None])
    else:values=re.split(r'\s+및\s+|\s*,\s*',a)
    entries=[item(x)for x in values]
    if not entries or not all(entries)or len(set(entries))!=len(entries) or len(entries)>6:return
    extras=[]
    for part in notes:
        q=tight(part);m=_RETURN.fullmatch(q)
        if m and m['item'] in [tight(v)for v in entries]:
            name=m['item'];extras.append(name+particle(name,'는')+' 확인한 뒤 돌려줘요.');continue
        m=_PROXY.fullmatch(q)
        if not m:return
        other=re.split(r'및|,',m['items'])
        if len(other)>4 or not all(item(v)for v in other):return
        who=[]
        for s in other:
            if s.startswith('대리인') and item(s[3:]):s='대신 신청하는 사람의 '+s[3:]
            if s=='위임장':s='신청을 맡겼다는 위임장'
            who.append(s)
        extras.append('다른 사람이 대신 신청하면 '+together(who)+'도 준비하세요.')
    return entries,extras

def parts(unit):
    row=roles(unit)
    if not row:return
    t,application,staff,other=row
    a=unit['responsibility'];cols=unit['table_cells']['columns']
    if cols[1]!=a['apply_title'] or cols[2]!=a['check_title']:return
    if len(other)>1 or other and not re.fullmatch(r'(?:수수료|비용|금액|발급비|요금|신청비|발급수수료)',tight(other[0][0])):return
    if re.search(r'신청인제출|신청자가|본인제출|갈음|대신제출|추가제출|원본지참|첨부|구비서류|준비물|제출서류|생략|미성년|동의하지|한하여|한정(?!보)|미해당|제출하지',tight(staff+''.join(b for _,b in other))):return
    if not (name:=title(t)):return
    if not (items:=unpack(application)):return
    # Cite the exact contiguous row name, applicant header, entire cell
    # and all its notes. Never construct an excerpt from two columns.
    q=unit['text'].partition(a['check_title']+':')[0].strip()
    if tight(q)!=tight(cols[0]+':'+t+cols[1]+':'+application):return
    return name,q,items,tight(application)

def assemble(titles,items):
    primary,notes=items
    owner=together(titles)
    if len(titles)>1:label=f'{owner} 때 공통으로 준비할 서류예요.'
    else:label=f'{owner} 때 준비할 서류예요.'
    subject=together(primary)
    return ' '.join([label,subject+particle(subject,'를')+' 준비하세요.',*notes])

def complete(valid,units,keys,core):
    if not valid or any(x.get('nav_table') for x in valid):return []
    idx={k:j for j,k in enumerate(keys,1)}
    groups=defaultdict(list);seen=Counter()
    for k in keys:
        u=units[k];r=u.get('responsibility')
        if not r:continue
        group=(u['source'],u['page'],k.rsplit('r',1)[0])
        seen[group,tight(r['task'])]+=1
        row=parts(u)
        if not row:continue
        name,quote,items,key=row
        previous=[v['text'] for v in valid if any(s['id']==k for s in v.get('spans',[]))]
        if not material_missing(u,' '.join(previous)):continue
        if any(re.search(r'받지않|내지않|제출하지않|필요없|내면안|가져가지|제외|면제|첨부하지|낼필요|생략|필요하지',flat(t)) for t in previous):continue
        groups[group,key].append((k,name,quote,items))
    trace=[]
    for (group,key),rows in groups.items():
        if len(rows)>5 or any(seen[group,tight(n)]!=1 for k,n,_,_ in rows):continue
        if not all(r[3]==rows[0][3]for r in rows):continue
        msg=assemble([v[1]for v in rows],rows[0][3])
        if len(msg)>340:continue
        support=[dict(i=idx[k],q=quote)for k,name,quote,items in rows]
        verified,bad=core.inspect(dict(t=msg,role='준비물',support=support),keys,units)
        entry=dict(sources=[r[0]for r in rows],state='held',issues=bad)
        trace.append(entry)
        if bad or not verified or verified['text']!=msg:continue
        if {s['id'] for s in verified['spans']}!={v[0]for v in rows}:continue
        if not all(any(s['id']==k and tight(q)==tight(s['quote'])for s in verified['spans'])for k,_,q,_ in rows):continue
        if any(tight(m['text'])==tight(msg)for m in valid):continue
        pos=max((j+1 for j,v in enumerate(valid)if v['role']=='준비물'),default=next((j for j,v in enumerate(valid)if v['role']in ('비용','문의')),len(valid)))
        verified['column_reading']=True
        valid.insert(pos,verified)
        entry['state']='shown'
    return trace

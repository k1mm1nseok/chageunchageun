"""Find an actionable contact only where the current page binds it.

A lone printed public desk number or a labelled row can be suggested to
the reader. Contacts of staff, newsrooms, third parties, personal data,
ambiguous or partial numbers, and directories do not become help lines.
Do not generate a number from a prefix or by filling a ditto mark.
"""
import re

_LOCAL=r'(?:02|0[3-6][1-5]|070)'
_PHONE=r'(?:(?:\('+_LOCAL+r'\)|'+_LOCAL+r'[-.)])\d{3,4}-\d{4}|1[568]\d{2}-\d{4})'
_PLUS=r'(?:[~∼～]\d{1,4})?(?:[,/]\s*\d{4}){0,4}'
_DETAIL=r'(?P<phone>'+_PHONE+_PLUS+r')'
_LINE=re.compile(r'(?:[◯○□●※*-]\s*)?(?P<label>[☎☏]|(?:[☎☏]\s*)?(?:관련\s*)?(?:문의|상담)(?:전화|처)?\s*[:：]?\s*[☎☏]?)\s*'+_DETAIL)
_OFFICE=re.compile(r'(?:[◯○□●※*-]\s*)?(?:관련\s*)?(?:문의|상담)(?:전화|처)?\s*[:：]\s*(?P<desk>[가-힣 ]{1,25}(?:실|팀|과|처|센터|공단|재단|사무국|사업단))\s*\(\s*[☎☏]\s*'+_DETAIL+r'\s*\)')
def sentence(label,num):
    return label+' '+num+('이에요.'if num[-1]in '013678'else '예요.')
_NUM=re.compile(_PHONE)
_WRONG=re.compile(r'기자|보도자료|취재|[팩팍]스|FAX|배포시|제보|담당자성명|전송처|신고전화|예시|작성예|상담시간|업무시간|전화가능시간|문의시간|통화가능시간|제외시간|점심시간|신청예시|비상연락망|긴급전화|전화신청|콜센터이용시간|통화료|전화접수',re.I)
_HELP=re.compile('이용|신청|지참|참가|수강|접수|방문|제출|설치|청구|등록|예약|준비물|검진|신고|지원받')
def flat(t):return ''.join(t.split())
def row_value(cells,title):
    cols=cells.get('columns',[]);values=cells.get('cells',[])
    if len(cols)!=3 or len(values)!=3 or not all(isinstance(x,str)and x for x in [*cols,*values]):return
    label,contact,owner=map(flat,cols)
    if not re.fullmatch('문의(?:사항|내용|분야|유형|구분)?|상담내용',label):return
    if not re.fullmatch('(?:연락처|전화번호|문의전화|연락번호|대표전화)',contact):return
    if not re.fullmatch('담당부서(?:명)?|부서(?:명)?|담당기관|담당팀',owner):return
    what,number,office=(x.strip()for x in values)
    if not re.fullmatch(r'[가-힣]{2,12}',what) or what not in flat(title):return
    if not re.fullmatch(r'[가-힣 ]{1,20}(실|팀|처|과|부|국|관|센터|청|조합|공단|재단)',office):return
    if not re.fullmatch(_PHONE+r'(?:[~∼～]\d{1,4})?(?:,\s*\d{4})?',number):return
    return sentence(f'{what}에 대해 궁금하면 {office}에 전화하세요. 전화번호는',number),number
def standalone(labels):
    if any(_WRONG.search(flat(v))for v in labels.values()):return
    hits=[i for i,t in labels.items()if _NUM.search(flat(t))]
    if len(hits)!=1:return
    i=hits[0];literal=labels[i].strip()
    if len(literal)>40 or '\n'in literal:return
    match=_LINE.fullmatch(literal)
    if not match:
        office=_OFFICE.fullmatch(literal)
        if office:return i,sentence(office['desk']+' 문의 전화는',office['phone']),office['phone']
        return
    if match['label']in('☎','☏') and (len(labels)>35 or i<max(labels)-2):return
    return i,sentence('문의 전화는',match['phone']),match['phone']
def propose(initial,book,keys,units):
    visible=initial['기존안내'];labels=book.labels
    if any(x['role']=='문의'or _NUM.search(flat(x['t']))for x in visible):return
    if not any(_HELP.search(flat(x['t']))for x in visible):return
    if not labels or len(labels)>250 or any(_WRONG.search(flat(v)) for v in labels.values()):return
    choice=[]
    single=standalone(labels)
    for i,t in labels.items():
        if not _NUM.search(flat(t)):continue
        origin=units[keys[book.raw[i]['i']-1]]
        if any(origin.get(k)for k in ('source_quality','unresolved_columns','diagram_context','ocr','ambiguous_panel','column','parent_id')):continue
        if flat(t)!=flat(origin['text']):continue
        if table:=origin.get('table_cells'):
            v=row_value(table,initial.get('제목',''))
            if v and v[1] in t:choice.append((i,*v))
        elif single and single[0]==i:choice.append(single)
    if len(choice)!=1:return
    i,t,phone=choice[0]
    return dict(target=0,role='문의',ids=[i],anchor=phone,problem='빠진 행동',t=t)
def direct(book,refs,proposal):
    if len(refs)!=1 or proposal.get('role')!='문의':return False
    valid=standalone(book.labels)
    if not valid:return False
    i,t,anchor=valid
    return proposal['ids']==[i]and proposal['anchor']==anchor and proposal['t']==t and flat(refs[0])==flat(book.labels[i])
def include(choices,progress,initial,book,keys,units,judge):
    proposal=propose(initial,book,keys,units)
    if not proposal:return
    if any(c['role']=='문의' or proposal['anchor'] in c['t']for c in choices.values()):return
    row,reason=judge(proposal)
    if reason or not row or row['text']!=proposal['t']:return
    # History contains positive action IDs only. The desk is a separate
    # source-based suggestion, never an approval from a previous model.
    key=proposal['ids'][0]
    progress.append(dict(n=-key,state='routed_to_review',kind='printed_contact'))
    choices['h'+str(key)]=proposal

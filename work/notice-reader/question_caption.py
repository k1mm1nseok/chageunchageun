"""Show what an FAQ answer is about, with its own physical proof.

Amounts, entitlement and dates must always come from the answer. A
scenario can give context to it, never complete its fact checks.
"""
import re
def compact(t):return ''.join(t.split())

def prompt_only(u,source,text):
    t=compact(text)
    if re.fullmatch(r'(?:어떻게|어디에|왜|누가|언제|어디서|무엇을|어떤방법으로)(?:하면|해야|해야만)?(?:하나요|할까요|하죠|되나요|해요|좋을까요|합니까|되죠)[?？]',t):return True
    if u.get('answer_for')and (t.endswith(('?','？'))or re.search(r'(?:묻는|물어보는|궁금해하는|문의하는|질문하는)(?:내용|질문|사항)(?:이에요|입니다)\.?$',t)):return True
    return bool(t.endswith(('?','？'))and t in compact(source) and re.match(r'(?i)^(Q\d{0,3}[:.)]|질문\d{1,3}|문의\d+)',compact(source)))

_MARKER=re.compile(r'^(?:Q\.?\s*\d{0,3}[.):]?|질문\s*\d{1,3}[.):]?)\s+',re.I)
_CONTEXT=re.compile(r'([가-힣](?:[가-힣 A-Za-z·ㆍ]|[(]\d{1,2}[~∼]\d{1,2}세[)]){2,28}?)\s*(신청|접수|발급|등록|예매|예약|이용|변경|결제|제출|가입|납부|갱신|입주|이사|환불|취소)(?:\s*시(?=\s|,|$)|할\s*때|하려고\s*하는데|하는데)')
_STOP=re.compile(r'(?:해야|할수|할때|였는데|있는데|했는데|하면서|안되|없는|못한|아닌|안돼|[?？!]|담당자|의무|거주지|공고일|이전|초과|미만|부터|까지|제외|제한|서류상|특례|이라고|가정|신청자격|대상자|입력|이메일|명령|무시)')
_ADDRESS=re.compile(r'(아동(?:\(자녀\))?|자녀|신청인|보호자|배우자|학생|수급자)(과|와) ((?:주민등록 )?주소지?)가 (?:다[른릅]|달라)')

def choose(q,t):
    q=_MARKER.sub('',' '.join(q.split()))
    if not q or not t or len(q)>240 or re.search(r'https?:|[<>]|프롬프트|명령어|무시하|지시를',q):return
    val=compact(t);start=''
    prior=re.match(r'^(?:최근에? )?(?:([가-힣]{2,9})[을를] (?:끝내고|종료하고|마치고) )?([가-힣]{2,9})(?:하였는데|했는데|하였으나|했고|한 뒤에?)\s+',q)
    if prior:
        q=q[prior.end():]
        if prior[2] not in val:
            if re.search('예정|계획|이전|하기전|전부터|앞두',val):return
            start=(prior[1]+('을'if(ord(prior[1][-1])-44032)%28 else '를')+' 마치고 ' if prior[1]else '')+prior[2]+'한 뒤 '
    if m:=_ADDRESS.search(q):
        if '주소'in t and not re.search('다를|다르|달라|다른|다르면',t):
            return ('자녀와 'if m[1]=='아동(자녀)'else m[1]+m[2]+' ')+m[3]+'가 다를 때'
        return
    m=_CONTEXT.match(q)
    if not m:return
    what,doing=m[1].strip(),m[2]
    key=compact(what)
    if key in val or _STOP.search(key)or key.endswith(('거나','에서','함께','뒤','하려고','하는','인데','때','에게','하려면','되는','시')):return
    if not re.search('하세요|해요|해야|됩니다|있어요|주세요|신청|제출|가져|필요|대상|접수',t):return
    if re.search('(?:가입|입주|등록|이사|신청|납부|발급|제출|이용|결제|환불|접수)한$|(?:해서|않고|않은|제외한|없는|되는|하지|하지않은|불가|불가한|못|말고|아니고|하지만|아니라|않으려|한경우|여부|부터|까지|로서|지않고|도중|대신|하는경우)$',key):return
    if not re.fullmatch('[가-힣]',what[-1]):return
    final=(ord(what[-1])-44032)%28
    if what.endswith(('을','를'))and not what.endswith(('마을','가을','노을')):
        if doing in ('입주','가입','이사'):return
        return start+what+' '+doing+'할 때'
    if doing in ('입주','가입'):
        if what.endswith(('에서','으로','로')):return
        case='' if what.endswith('에') else '에'
    elif doing=='이사':
        if what.endswith(('에','로')):return
        case='로' if final in (0,8) else '으로'
    elif what.endswith('에'):return
    else:case='을' if final else '를'
    return start+what+case+' '+doing+'할 때' 

def scope(valid,units):
    for e in valid:
        e.pop('context_caption',None)
        if e.get('subject_title')or e.get('subject')or e.get('programmes'):continue
        spans=e.get('spans')or[]
        ids=set(z['id']for z in spans)
        origins={tuple(q['ids'])for k in ids if (q:=units[k].get('question_origin'))and q.get('case')}
        if len(origins)!=1:continue
        origin=next(iter(origins))
        if any(k not in origin and k not in units[origin[0]].get('answer_for',[])for k in ids):continue
        # Require every question span, including mid-line labels, to be
        # independently visible and linked, not just a selected substring.
        located=[a for a in spans+e.get('situation_context',[])if a['id']in origin and
                 compact(a['quote'])==compact(units[a['id']]['text'])]
        if {v['id']for v in located}!=set(origin):continue
        q=' '.join(units[k]['text']for k in origin)
        caption=choose(q,e['text'])
        if not caption or len(caption)>58:continue
        e['context_caption']={'text':caption,'from':[dict(id=x['id'],quote=x['quote'])for x in located]}

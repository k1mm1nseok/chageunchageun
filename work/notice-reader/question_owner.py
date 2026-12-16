"""Bind an answer to the situation posed by its printed question.

A reader's guess in a question cannot prove an answer. Context travels
beside (not in place of) the answer. Small numbered labels in the first
table column can be vertically centred inside a sentence in another cell.
"""
import re
from collections import defaultdict

_Q=re.compile(r'(?:^|\n)[ \t]*(?:[▶◦○■●□※-]\s*)?(?:(?:질문|질의|물음)[ \t]*(\d{1,3})[.) ]?|(?:문|질문|질의)[ \t]*[:：.]|[QＱ][ \t]*(?:(\d{1,3})(?:[.)：: \t]|$)|[.:：]))',re.I)
_A=re.compile(r'(?:^|\n)[ \t]*(?:[▶◦○■●□※-]\s*)?(?:(?:답변|회신|답)[ \t]*(\d{1,3})[.) ]?|(?:답변|답)[ \t]*[:：.]|[AＡ][ \t]*(?:(\d{1,3})(?:[.)：: \t]|$)|[.:：]))',re.I)
_END=re.compile(r'[?？]|궁금합니다|알고\s*싶|문의드립|안\s*됩니다|인가요|할까요')
_SITUATION=re.compile(r'하는데|는데[요.,]?|다가|했지만|했으나|인데[요.,]?|경우|신청시|이후|이전에|예정|없어도|못한|못했|보이지|보냈|옮긴|안되|되지않|않았|아닌|하여도|있어도|아니라|한다면|했다면|된다면|하고싶|변경하|(?:[0-9a-zA-Z가-힣]+)(?:를|을)신청할때|없다면|아니면')
def flat(t):return re.sub(r'\s+','',t)
def distinct(x):return list(dict.fromkeys(x))
def family(u):
    return u.get('page'),u.get('column'),u.get('section_owner'),u.get('article')
def number(m):return next((int(k)for k in m.groups()if k is not None),None)

def pairs(units):
    stream=[k for k,u in units.items() if not u.get('parent_id')and u.get('kind')!='layout_cell']
    def bad(u):return (u.get('kind')!='text' or u.get('unresolved_columns') or u.get('source_quality')
              or u.get('ocr') or u.get('diagram_context'))
    starts={};answers={};breaks=set()
    for pos,k in enumerate(stream):
        u=units[k];t=u['text']
        if bad(u):breaks.add(pos);continue
        q=list(_Q.finditer(t));a=list(_A.finditer(t))
        if len(a)+len(q)>1:breaks.add(pos);continue
        m=(q or a)
        if not m:continue
        tag=m[0]
        # Two separately printed fields can be fused in extraction.
        # Neither a full answer before this label nor a new section can
        # travel with a later question.
        if tag.start() and not u.get('layout_boxes') and (
            len(flat(t[:tag.start()]))>24 or _END.search(t[:tag.start()]) or
            re.search(r'(?:합니다|제출|가능|경우|이상|만원|예시)',t[:tag.start()])):
            breaks.add(pos);continue
        if q:starts[pos]=number(tag)
        else:answers[pos]=number(tag)
    if not starts:return
    for i,label in starts.items():
        u=units[stream[i]];fam=family(u)
        field=lambda j:family(units[stream[j]])==fam and j not in breaks
        t=lambda j:units[stream[j]]['text']
        same=lambda a,b:units[stream[a]].get('source')==units[stream[b]].get('source')
        left=i
        # A numbered table question may sit in the second physical line.
        if i>0 and u.get('layout_boxes') and same(i-1,i) and field(i-1) and i-1 not in starts and i-1 not in answers:
            if not any(j in starts or j in answers or j in breaks for j in range(max(0,i-5),i)if same(j,i)):left-=1
        last=i+1
        while last<min(i+13,len(stream))and field(last) and last not in starts:last+=1
        if last==i+1:continue
        marks=[j for j in range(i+1,last) if j in answers]
        if marks:
            if len(marks)!=1 or answers[marks[0]]!=label:continue
            a=marks[0]
            if u.get('layout_boxes') or units[stream[a]].get('layout_boxes'):
                if not same(i,a):
                    while a>i+1 and same(a-1,a):a-=1
                    if a>i+1 and any(_END.search(t(z))for z in range(i,a) if same(z,i)):
                        # The answer label may be printed in a lower
                        # numbered paragraph than its opening words.
                        while a>i+1 and not same(i,a-1) and not _END.search(t(a-1)):a-=1
                else:
                    for j in range(i,a):
                        if _END.search(t(j)) and not re.match(r'^\s*(?:어떻게|어디에|무엇을|어떤|왜|해야|할까).*?[?？]',t(j+1)):
                            a=j+1;break
        elif label is not None and len(starts)>=2 and re.match(r'^\s*[ㅇ○◦●▶]\s+\S',t(i+1)):
            a=i+1
        else:continue
        if a-i>3:continue
        question=stream[left:a]
        qt=' '.join(units[k]['text']for k in question)
        if not 7<=len(flat(qt))<=285 or not _END.search(qt):continue
        if any(j in answers or j in starts and j!=i or j in breaks for j in range(left,a)):continue
        first=stream[a];confirmed=[]
        for j in range(a,last):
            if j>a and not same(a,j):
                if marks and marks[0]>=j:pass
                elif label is not None and units[first].get('layout_boxes') and re.match(r'^\s*(?:[Ÿㅇ○●※]|단[,，]|다만)',t(j)):pass
                else:break
            if re.search(r'(?:^|\n)[ \t]*(?:[▣■□◆]|[ⅠⅡⅢⅣⅤⅥⅦ])',t(j)):break
            if j>a and re.search(r'(?:^\s*|[\s\n])Q[ \t]*\d+[.：:)]',t(j)):break
            confirmed.append(stream[j])
        if not confirmed or marks and stream[marks[0]] not in confirmed:continue
        yield question,confirmed,bool(_SITUATION.search(flat(qt)))

def bind(units):
    # Recompute derived links; never infer a pair from an earlier document.
    for u in units.values():u.pop('question_origin',None);u.pop('answer_for',None)
    for question,answers,scoped in pairs(units):
        meta=dict(ids=question,case=scoped)
        for v in question:units[v]['answer_for']=answers
        for v in answers:units[v]['question_origin']=meta

def advice(data,units,index,active,*,guide=False):
    frames=defaultdict(list)
    for k,u in units.items():
        if not (info:=u.get('question_origin')):continue
        q=tuple(info['ids'])
        if not index.get(k) or not all(index.get(v)for v in q):continue
        frames[q].append(k)
    found=[]
    for q,ans in frames.items():
        if active.isdisjoint([*ans,*q]):continue
        found.append(dict(상황=distinct(i for k in q for i in index[k]),답=distinct(i for k in ans for i in index[k]),
            전제가있음=units[ans[0]]['question_origin']['case']))
    if not found:return
    tip='질문자의 생각은 확인된 사실이 아니다. 답변이 맞다고 확인한 내용만 안내한다. 질문에 나온 사정에 따라서만 맞는 답은 어떤 사람이 어떤 일을 할 때인지 문장 맨 앞에서 쉬운 말로 알려 준다. 답변의 공통 규칙과 예외, 다른 시점과 대상을 구분한다. 질문 번호는 본문에 쓰지 않는다.'
    if guide:tip+=' 적용할 사람과 시점을 정한 질문 번호 및 답변의 근거를 같이 연결한다. 다른 질문의 답을 합쳐 한 조건으로 만들지 않는다.'
    else:tip+=' 원문 순서대로 설명하되 각 답을 읽을 때 앞선 질문의 전제가 필요한지 확인한다. 질문 속 가정은 그 사람의 상황으로만 설명한다.'
    tip+=' 질문의 주체, 신청하는 서비스, 신청 전후와 당사자를 계속 구분한다. 질문 일부나 답을 묻는 문장은 독자가 할 일이 아니다. 접수하기 전과 특정 장소에서 신청한 경우는 뜻이 다르다. 질문에 든 사례의 조건을 대답이 적용되는 모든 사람의 자격으로 확대하지 않는다.'
    data['상황별답변']=dict(짝=found,설명=tip)

def attach(valid,units,keys,core):
    # Only annotate the viewer AFTER the answer itself passed verification.
    # A question cannot donate a deadline, amount or other unproved fact.
    if not any(u.get('question_origin')for u in units.values()):return
    locations={k:i for i,k in enumerate(keys,1)}
    for entry in valid:
        ids={z['id']for z in entry.get('spans',[])}
        prompts={tuple(q['ids']) for k in ids if k in units and (q:=units[k].get('question_origin'))and q['case']}
        if len(prompts)!=1:continue
        prompt=next(iter(prompts))
        if any(k not in locations or not ids.intersection(units[k].get('answer_for',[]))for k in prompt):continue
        missing=[k for k in prompt if k not in ids]
        if missing and (extra:=core.original_spans([dict(i=locations[k],q=units[k]['text'])for k in missing],keys,units)):
            entry['situation_context']=[dict(s,context_kind='printed_question')for s in extra]

"""Find source structure before paraphrasing and keep the same owner at review.
No cue below is an answer. All facts still go through the original proof,
coverage, quantity, named entity and relation checks.
"""
from collections import defaultdict
import re
def compact(t):return re.sub(r'\s+','',t)
_HANG=re.compile(r'(?m)^[ \t]*([가나다라마바사아자차카타파하][.）)]|[-–※*•●◯○□◦❍◆▶])[ \t]*\Z')
_SECTION=re.compile(r'(?m)^[ \t]*([가나다라마바사아자차카타파하])[.）)][ \t]+(?=[^ \t\r\n])')
_ALPH='가나다라마바사아자차카타파하'
def series_indices(text):
    pieces=list(_SECTION.finditer(text))
    return {m.start()for i,m in enumerate(pieces) if (
        i>0 and _ALPH.index(m[1])==_ALPH.index(pieces[i-1][1])+1 or
        i+1<len(pieces)and _ALPH.index(m[1])+1==_ALPH.index(pieces[i+1][1]))}
def outlines(chunks):
    """A split on the full stop of an outline label separated 가. from
    its payment or exception. Keep every printed character in order."""
    old=[x for x in chunks if x.strip()]
    out=[];pending=''
    # Document fonts also emit half-width black squares. Split before
    # those at line starts, not inside a sentence or an amount.
    revised=[s for c in old for s in re.split(r'(?m)(?=^[ \t]*[￭▣◈■❖◼◾➢]\s*(?=[(<\[가-힣A-Za-z0-9]))',c)if s.strip()]
    for chunk in revised:
        cur=(pending+'\n'+chunk if pending else chunk).strip()
        pending=''
        tail=_HANG.search(cur)
        if tail and tail.end()==len(cur):
            pending=cur[tail.start():]
            cur=cur[:tail.start()].strip()
        if not cur:continue
        # Extra list captions can be printed on the penultimate line of a
        # previous footnote or a new column. Only isolate a closed label.
        last=cur.rsplit('\n',1)
        if len(last)==2 and caption_type(last[1]) and re.fullmatch(r'\s*[<〈〔【\[(].{1,21}[>〉〕】\])]\s*',last[1]):
            out.extend(s.strip()for s in last);continue
        cuts=[0]+sorted(i for i in series_indices(cur) if i>0)+[len(cur)]
        out.extend(cur[a:b].strip()for a,b in zip(cuts,cuts[1:]))
    if pending:out.append(pending)
    if compact(''.join(out))!=compact(''.join(old)):return old
    return out

def span_series(text):
    """Separate neighbouring choices at true bullet markers only, with
    preserved references and a single role per address. Dots inside
    compounds, conjunctions, amounts and addresses must remain intact."""
    markers=list(re.finditer(r'(?m)^[ \t]*[•․ㆍ·○◦◇▪‣▶▸●\u25AA][ \t]+(?=[가-힣\[(])',text))
    ss=series_indices(text)
    if len(markers)>=2:ss.update(m.start()for m in markers)
    if len(ss)<2 or len(ss)>12:return
    cuts=[0]+sorted(x for x in ss if x)+[len(text)]
    vs=[text[a:b].strip()for a,b in zip(cuts,cuts[1:])]
    # A short lead is the scope of the nested list, not its own option.
    if len(vs)>2 and not any(m.start()==0 for m in markers)and len(compact(vs[0]))<10:return
    if (any(len(compact(v))<7 or compact(text).count(compact(v))!=1 or
            re.match(r'^[·•ㆍ○◦\s]*(?:다만|단,|이때|이에|예외|제외|그러나|또는|및\s|하고|경우|해당|대신|단서|[가-힣]{1,8}은\s*제외)',v) for v in vs)
        or ''.join(map(compact,vs))!=compact(text)):return
    return vs

def links(book):
    """Adjacent context only in the same original paragraph or at least
    under a clear dependent cue on the same page and physical column."""
    starts={int(n)for n in book.payload.get('page_starts',{})}
    table=set(book.payload.get('table_row_ids',[]))
    columns=book.payload.get('independent_columns',{})
    low=set(book.payload.get('lower_confidence',[]))
    def eligible(i,j):
        return (i>0 and j in book.labels and j not in table|low and i not in table|low
            and not any(k in starts for k in range(min(i,j)+1,max(i,j)+1)) and
            columns.get(i)==columns.get(j))
    attached={}
    for i,t in book.labels.items():
        if i in low|table:continue
        prior=[]
        for j in range(i-1,max(i-5,0),-1):
            if not eligible(i,j):break
            s=book.labels[j]
            if not re.search('[가-힣a-zA-Z0-9]',s):continue
            prior.append(j)
            if re.match(r'^\s*(?:[■□]|\d+[.)])\s*[가-힣]',s):break
        if not prior:continue
        x=compact(t)
        if re.match(r'(?:[-※•◯○*]|\w[.)])?(?:단,|다만|이때|그러나|위의|이경우|이후제출|그이후|이기간|그래도|한편|그중|이경우|앞의|유효기간은)',x):
            attached[i]=prior[:2]
        if re.search(r'(?:일|날)(?:기준|로부터)?\d+(?:일|주|개월|시간|영업일)(?:전|후|이내)',x):
            attached[i]=prior
    return attached
def attach_exceptions(data,book):
    if not hasattr(book,'raw') or not hasattr(book,'payload'):return
    ids=set(map(int,data.get('sources',{})))
    adjacent={i:[n for n in v if n in ids] for i,v in links(book).items() if i in ids and any(n in ids for n in v)}
    if adjacent:data['check_neighboring_subject']={i:v for i,v in list(adjacent.items())[:24]}

def repair_context(job,target,book):
    """Remove a misleading paraphrase from a semantic retry. Retain every
    source address. No second opinion is inferred from the first answer."""
    errors=job.get('errors')or[]
    if any('다른 안내로 넘긴' in str(k) for k in errors):
        return dict(n=job['n'],read_again=dict(ids=target.get('ids',[]),role=target['role']),errors=errors)
    from condition_links import extra_context
    context=extra_context(target.get('ids',[]),book)
    if context and re.search('예외|주체|기준|다르게|관계|바뀌|제외|신청|표 중간|기한|기간|다른 절차',str(errors)):
        return dict(n=job['n'],read_again=dict(ids=target.get('ids',[]),role=target['role'],
          related_source_ids=context),errors=errors)
    if re.search(r'주체|기준이|바뀌|붙었|거꾸로|접수할|달라요|scope|필수|조건|경우|제외|금지|의무|대상|피하는지|관계|예외|전액|확정|선택|귀속|요일이|polarity|limited_table',str(errors)):
        return dict(n=job['n'],read_again=dict(ids=target.get('ids',[]),role=target['role']),errors=errors)
    return dict(n=job['n'],line=target,errors=errors)

from condition_links import READING
repair_prompt=READING+"""
read_again에는 잘못된 추정을 되풀이하지 않도록 근거 번호와 항목만 있다. 이 번호들의 원문을 다시 읽어 누가 할 일인지, 어느 날이 기준인지, 무엇을 기준으로 바뀌는지부터 확인한다. 원칙과 예외를 한 줄에 함께 써서 fix에 완전한 쉬운 문장과 해당 ids를 반환한다. 각 조건을 함께 충족해야 하는지 하나만 충족해도 되는지 그대로 살린다. 원문의 및을 임의로 또는이나 나로 바꾸지 않는다. 기한이 무엇을 하는 날을 기준으로 한 것인지 제목과 앞뒤 일정을 확인한다. 그 근거 없이는 대상이나 날짜 이름을 옮기지 않는다. 기준이 되는 시점을 더 분명하게 밝히지 못하면 원문에서 사용한 시점의 표현을 그대로 남긴 뒤 누가 무엇을 해야 할지만 더 쉽게 풀어라. 출처가 다른 날을 기준으로 삼지 말 것. check_neighboring_subject는 이어지는 조건이나 회의 이름이 있는지 확인할 앞부분의 원문 번호다. 실제로 적용되는지 대조하고, 쓰지 않은 근거는 넣지 않는다. 표시가 다른 두 기준이 있으면 둘을 나란히 적고 어느 쪽인지 담당 기관에 물어보라고 한다. 괄호로 묶인 면제나 제외 대상은 빠짐없이 옮겨야 한다. 반기별은 한 해를 여섯 달씩 나눈 각 기간에, 분기별은 석 달씩 나눈 각 기간에 한다는 뜻이다. 기간이 바뀌는 시점을 함께 설명한다.
"""
# Recognise a fully preserved condition only with a named controller and
# a named outcome, in the same clause with the same (uncertain) modality.
# A free-standing "따라" or "수 있어요" alone can never satisfy this test.
def guards_variable(a,b):
    if not re.search(r'다만|단[,，]',a):return False
    if len(re.findall(r'다만|단[,，]',a))!=1:return False
    if re.search(r'제외|아니|안\s*됨|한해|한정|특례|금지|제한|한함|한하|경우에만|불가|필수|[0-9]만\s*원',a):return False
    tail=re.split(r'다만|단[,，]',a)[-1].strip(' ,')
    match=re.fullmatch(r'([가-힣·\s]{2,42}?)에\s*따라\s*([가-힣 ]{2,15}?)\s*(조정|변경|연장|단축|취소|연기|중단|축소|확대)\s*(?:될|할)\s*수\s*(?:있음|있습니다|있다)[.]?',tail)
    if not match:return False
    control,object_,verb=map(compact,match.groups())
    if re.search(r'^(?:정|것|그|이|무엇|따라)$',control):return False
    controls={control}
    if control.count('및')==1 and not re.search(r'또는|혹은',control):
        controls.update([control.replace('및','과'),control.replace('및','와')])
    outcomes={object_}
    if len(object_)>=4 and object_.endswith(('시간','기간','날짜','장소','일정','기한')) and object_[:-2] in compact(b):outcomes.add(object_[-2:])
    accept='(?:'+'|'.join(map(re.escape,controls))+')에따라(?:'+'|'.join(map(re.escape,outcomes))+')(?:이|가|은|는|을|를)?'+verb+'(?:될|할)수있'
    return bool(re.search(accept,compact(b)))

def logic_issues(source,answer):
    if not re.search(r'또는|혹은|및|둘\s*다|동시에|모두',source):return []
    out=[]
    # A named pair is necessary. Do not convert dates, ordinary lists or
    # a joint agency name into eligibility requirements.
    for m in re.finditer(r'(?<![가-힣])([가-힣]{2,13})\s+(및|또는|혹은)\s+([가-힣]{2,13}?)(?=의\s*경우|에\s*따라|에\s*한해|만\s*(?:신청|지원|참여|가능)|[을를]\s*(?:제출|보유|지참|모두|충족|갖|구비|첨부))',source):
        left,join,right=m.groups()
        if left==right or left in ('내용','대상','방법','절차','제출','기간'):continue
        changed=r'(?:이?나|또는|혹은|중하나)'if join=='및'else r'(?:과|와|및)'
        x=left+changed+right
        if re.search(x+r'(?:을|를|에따라|만|의경우|두|모두|까지만|에한)',compact(answer)) and not re.search(x,compact(source)):
            out.append('같은 두 가지를 함께 반영하는지 하나만 선택하는지가 바뀌었어요. 원문의 연결 관계를 살려 주세요.')
    return out

# A list owner does not follow the nearest noun. We require a separate
# printed heading, then consecutive siblings, and a page / column boundary.
_MARKED=re.compile(r'^[\s<\[(〔〈《【○□※\u25cb*•\-]*((?:해당(?:하는)?(?:대상)?자(?:만)?|해당시|해당되는경우|해당하는경우|해당자에한함|해당자만제출|해당자제출|해당자에한하여|해당자제출서류|해당자만제출하는서류|해당자추가제출|해당자가제출할서류|해당되는사람만|해당되는분만)|공통(?:사항|서류|제출서류)?|필수(?:서류|제출서류)?|선택(?:서류|사항)?|면제대상|제외대상|지원제외대상|신청제외대상)[\s>\])〕〉》】*：:]*$')
_CLAUSE=re.compile(r'^\s*(?:\d{1,2}\)|\(?[가나다라마바사아자차카타파하]\)|\([0-9]+\)|[①-⑳•▪○●◯◦▣▸]|[-‐–―]\s*|[·ㆍ*]\s+|[가나다라마바사아자차카타파하]\.\s+)')
_MATERIAL=re.compile('제출|제공|보관|준비|구비|지참|확인서|증명|서류|동의서|신청서|등본|초본|통장|자격증|사본|등본|영수증|사진|증빙|이력서|면허|부본|원본|증서|계약서|가족관계|등록증|각[0-9]+부|[0-9]+부')
def caption_type(t):
    tail=t.strip().split('\n')[-1] if t.strip() else ''
    if re.fullmatch(r'[<〈【〔\[(]해당[>〉】〕\])]',compact(tail)):return 'conditional'
    m=_MARKED.fullmatch(compact(tail))
    if not m:return
    label=m[1]
    if label.startswith('해당'):return 'conditional'
    if label.startswith(('공통','필수')):return 'common'
    if label.startswith('선택'):return 'option'
    if '제외'in label:return 'excluded'
    return 'exempt'

def captions(units):
    found={}
    owner=None;town=None;last=None;count=0;in_list=False
    for k,u in units.items():
        if u.get('parent_id'):continue
        if u.get('kind')not in ('text','section_heading') or any(u.get(x)for x in('source_quality','table_cells','unresolved_columns','coordinate_reading_lines','diagram_context','photo_review')):
            owner=None;continue
        here=u.get('page'),u.get('column')
        if here!=last:owner=None
        last=here
        raw=u['text'].strip()
        if part:=caption_type(raw):
            town=part;owner=k;count=0;in_list=False;previous=0
            continue
        if not owner:continue
        if re.search(r'(?m)^\s*[\[【<〈〔].{1,18}[\]】>〉〕]\s*$',raw):
            owner=None;continue
        if (m:=re.match(r'^\s*(?:([①-⑳])|\(?(\d+)\))',raw)):
            n=ord(m[1])-ord('①')+1 if m[1]else int(m[2])
            if previous and n<=previous:
                owner=None
                continue
            previous=n
        if (_CLAUSE.match(raw) or raw.startswith('■') and u.get('caption_sibling')==owner) and len(raw)<=480 and count<26 and (
             town in ('excluded','exempt') or _MATERIAL.search(compact(raw))):
            found[k]=(town,owner);count+=1;in_list=True
        elif in_list and re.match(r'^(?:※|[*]|단,|다만)\s*',raw)and len(raw)<160:
            continue
        else:owner=None
    return found

def index(blocks):
    for u in blocks.values():
        u.pop('printed_subject',None);u.pop('subject_annex',None)
    detailed_index(blocks)
    import printed_subject
    printed_subject.index(blocks)
    printed_subject.liaison_index(blocks)
def detailed_index(blocks):
    for u in blocks.values():
        u.pop('section_owner',None);u.pop('list_role',None);u.pop('list_ref',None)
    for k,(role,p)in captions(blocks).items():
        blocks[k]['list_role']=role;blocks[k]['list_ref']=p
    # Identify genuinely independent programmes by multiple sibling
    # titles AND restarted numbered subheadings. No institution list.
    eligible=[(k,v)for k,v in blocks.items() if not v.get('parent_id')]
    starts=[]
    for i,(k,u) in enumerate(eligible):
        raw=u['text'].strip()
        if u.get('column') or u.get('kind')not in ('text','section_heading') or any(u.get(x)for x in ('source_quality','unresolved_columns','diagram_context')):continue
        m=re.fullmatch(r'(?:([①-⑳])|(?:제\s*)?(\d{1,2})[.）)]|[【\[]\s*(?:사업|유형|분야|과정)\s*(\d{1,2})\s*[】\]])\s*([가-힣A-Za-z0-9ㆍ· ~()\-]{5,48})',raw)
        if not m or not re.search(r'사업|프로그램|학과|과정|지원|유형|부문|캠프|서비스|교육|모집|전형|클래스|공모|신청|임대|대출|공급|이용',m[4]):continue
        if re.search('대상$|서류$|방법$|내용$|조건$|절차$|지침$|할수|기타사항|기간$|문의$|예정|신청서$|심사기준',compact(m[4])):continue
        seq=ord(m[1])-ord('①')+1 if m[1]else int(m[2]or m[3])
        starts.append((i,k,m[4].strip(),seq,1 if m[1]else 2 if m[2]else 3))
    layers=defaultdict(list)
    for row in starts:layers[row[-1]].append(row)
    viable=[v for v in layers.values() if len(v)>=2 and [a[3]for a in v]==list(range(1,len(v)+1))]
    if len(viable)!=1:return
    starts=viable[0]
    segments=[]
    for j,(i,k,title,seq,layer)in enumerate(starts):
        if seq!=j+1 or layer!=starts[0][4]:return
        end=starts[j+1][0] if j+1<len(starts)else len(eligible)
        group=eligible[i+1:end]
        if len(group)<3:return
        found=[];stop=len(group)
        for p,(x,v)in enumerate(group):
            if v.get('column')or re.match(r'^\s*(?:붙임|별첨|별지|서식\s*[0-9]|첨부|[【\[]공통[】\]])',v['text']):stop=p;break
            g=re.match(r'^\s*([1-9])\.\s+(?:[가-힣]\s*){2}',v['text'])
            if g:found.append((int(g[1]),p))
        if len(found)<2 or found[0][0]!=1 or found[0][1]>=3 or found[1][0]!=2:return
        # End before any new restarted sequence or a common annex.
        for a,b in zip(found,found[1:]):
            if b[0]<=a[0]:stop=min(stop,b[1]);break
        segments.append((k,title,group[:stop]))
    for k,title,group in segments:
        for a,v in group:
            if not any(v.get(x)for x in ('source_quality','unresolved_columns','diagram_context')):
                v['section_owner']=k

def roles(book,units,keys):
    loc={k:j for j,k in enumerate(keys,1)}
    groups=defaultdict(list);owners=defaultdict(list)
    for n,entry in book.raw.items():
        item=units[keys[entry['i']-1]]
        for x,out in [('section_owner',owners),('list_ref',groups)]:
            if item.get(x)not in loc:continue
            links=book.index.get(loc[item[x]],[])
            if len(links)==1:out[links[0]].append(n)
            elif x=='section_owner' and units[item[x]].get('printed_subject'):
                title=[a for a in links if compact(units[item[x]]['printed_subject']) in compact(book.labels[a])]
                if len(title)==1:out[title[0]].append(n)
    if owners:
        book.payload['programme_sections']={head:[a for a in ids if a!=head]for head,ids in owners.items()}
    if groups:book.payload['list_caption_and_rows']=dict(groups)

HINTS=READING+"""
programme_sections와 list_caption_and_rows는 맨 앞 번호가 원문 제목, 이어지는 번호들이 그 제목 아래 줄들이다. 사업마다 누구에게 언제 무엇을 요구하는지 다를 수 있다. 제목을 해당 근거와 함께 보고 같은 날짜도 어느 사업의 것인지 밝혀라. 공통 서류와 해당하는 사람만 내는 서류를 구분하고 다른 사업에서 내는 서류를 끌어오지 마라. 제목만으로 목록에 없는 목적이나 절차를 만들지 않는다. 한 행에서 처리 단계가 괄호 안에 있으면 모든 경우에 필요한지 아래 유형별 구분을 먼저 본다. 서식의 끝에 있는 직책과 귀하 표시는 받는 사람이고 접수할 주소나 전달 방법을 뜻하지 않는다.
"""
def attach_to_guide(spans,keys,units,core):
    seen={p['id']for p in spans}
    refs=[units[k].get('list_ref')for k in seen]
    extra=[]
    for k in dict.fromkeys(refs):
        if k in seen or k not in units or k not in keys:continue
        raw=units[k]['text'].strip().splitlines()[-1]
        proof=core.original_spans([dict(i=keys.index(k)+1,q=raw)],keys,units)
        if proof:extra+=proof
    return spans+extra

def label_groups(result,lines,units,keys,core):
    """Attach a labelled reference only after every amount, condition and
    date passed without the heading. Retain links to all owners."""
    used={u['section_owner']for u in units.values()if u.get('section_owner') in units}
    if not used:return
    import printed_subject
    def head(ref):return re.sub(r'^(?:[①-⑳]|\d+[.)])\s*','',printed_subject.label_quote(ref,units).strip())
    for a in result.get('items',[]):
        for c in a.get('clauses',[]):
            targets={units.get(k,{}).get('section_owner')for k in c.get('fact_ids',[])}
            if len(targets)==1 and next(iter(targets))in used:
                k=next(iter(targets))
                c['programme']=head(k)
                c['programme_source']=units[k]['source']
    for line in lines:
        owners={units[s['id']].get('section_owner') for s in line['spans'] if s['id']not in used}
        if None in owners or not owners:continue
        if any(units[k].get('printed_subject')for k in owners):
            if len(owners)!=1 or printed_subject.ownership_errors([s['id']for s in line['spans']],units):continue
        support={s['id']for s in line['spans']}
        labels=[]
        for k in (k for k in keys if k in owners):
            v=core.original_spans([dict(i=keys.index(k)+1,q=printed_subject.label_quote(k,units))],keys,units)
            if not v or v[0]['ref']not in result['passages']:continue
            if k not in support:line['spans']+=v
            label=head(k)
            if compact(label) not in compact(line['text']):labels.append(label)
        if labels and len(labels)==len(owners):line['programmes']=labels

_SOME=re.compile('해당(?:자|하|되)|경우|라면|이라면|자만|사람만|분만|만내|만제출|때만|받으면|이면|있으면|하는분|인사람|인경우')
_NEED=re.compile('필요|내야|내요|내세요|준비|가져|제출|첨부|챙|발급|증명서|서류|사본|확인서|동의서|책임|신고서|신청서')
_MUST=re.compile('모든|전원|누구나|모두가|반드시|예외없이|빠짐없이|전부|공통')
def qualify(text,children):
    """Only a whole instruction with one clear owner may be qualified.
    Never overwrite a contradictory universal or infer entitlement."""
    if not children or {x.get('list_role')for x in children}!={'conditional'} or len({x.get('list_ref')for x in children})!=1:return text
    s=compact(text)
    if not text or _SOME.search(s) or _MUST.search(s) or re.search('면제|제외|필요없|불필요|하지않|[0-9]일|[0-9]시|신청기간|선정|신분증도',s):return text
    if len(text)>115 or not _NEED.search(s)or len(re.split(r'(?<=[다요][.])\s+',text))>1:return text
    return '해당하는 사람만 '+text

def caption_errors(children,text):
    marked=[u for u in children if u.get('list_role')]
    if not marked:return []
    s=compact(text)
    discrepancies=[]
    kinds={u['list_role']for u in marked}
    if 'conditional'in kinds and _NEED.search(s) and (_MUST.search(s) or not _SOME.search(s)):
        if len(kinds)==1 or not _SOME.search(s):
            discrepancies.append('해당하는 사람만 내는 서류가 모두 내는 서류처럼 읽혀요. 목록 제목의 조건을 밝혀 주세요.')
    if 'option'in kinds and 'common' not in kinds and re.search('반드시|필수|내야|해야|의무',s) and not re.search('원하면|선택|희망|의무가아니',s):
        discrepancies.append('선택 항목이 의무로 읽혀요.')
    return discrepancies

def recipient(s):
    return bool(re.fullmatch(r'[\s_\-가-힣A-Za-z0-9()（）、·.,/\[\]]{2,65}(?:귀하|귀중)\s*',s.strip()))
def direction(source,answer):
    a,b=compact(source),compact(answer)
    issues=[]
    if any(recipient(x)for x in source.splitlines()) and re.search(r'(?:에게|한테|으로|에|에가서)(?:직접|서류를|신청서를|작성한서류를)?(?:내|보내|제출|접수|가져|전달)',b):
        without=compact('\n'.join(v for v in source.splitlines()if not recipient(v)))
        if not re.search('제출|보내|송부|접수|우편|방문|제출처',without):
            issues.append('서식 아래에 적힌 수신인만으로 어디에 낼지 알 수 없어요.')
    # Preserve the comparator, even when the printed age is inside brackets
    # and the preceding words carry the greater-than direction.
    for m in re.finditer(r'([가-힣]{1,10})[을를]?(?:넘[어긴었은]|도과|초과)[가-힣]{0,5}[(（](만)?(\d{1,3})세[)）]',a):
        n=m[3]
        if re.search(r'(?<![0-9])'+n+r'세(?:인|이면|만|에해당|부터|이상|미만|이하)',b)and not re.search(r'넘|지난|지났|초과|도과',b):
            issues.append('기준 나이를 넘긴 경우와 바로 그 나이인 경우는 달라요. 경계와 기준일을 유지하세요.')
    if re.search(r'\s{3,}\([^)]+(?:신청|발급|접수|작성|심사|인증|등록|가입|제출|이용|사전예약)[^)]*\)\s{3,}',source):
        claims=re.findall(r'[(（]([가-힣]{2,10})(?:신청|발급|접수|작성|심사|인증|등록|가입|제출|이용)[^()]{0,24}[)）]',a)
        for x in claims:
            forms=[x]
            if x.endswith(('서','증','장'))and len(x)>=3:forms.append(x[:-1])
            if len(x)<2 or not any(t in b for t in forms):continue
            sentences=re.split(r'(?<=[요다][.!?])\s+',answer)
            for sent in sentences:
                if not any(t in compact(sent) for t in forms):continue
                if re.search(r'신청하|신청해|신청하세요|받아야|발급해야|발급받|제출하|제출해|등록하|제출해야',sent)and not re.search(r'경우|하면|해(?:야|서)하는사람|때만|통해|필요한|면|한해|사용할때|대상자|담보로|선택|받으려|쓰는|이용하|대상인',compact(sent)):
                    issues.append('표 중간 단계가 괄호 안에 있어요. 적용되는 유형을 확인하고 해당할 때만 안내해 주세요.')
    return list(dict.fromkeys(issues))

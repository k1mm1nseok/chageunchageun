"""Identify lost decisions before the last evidence check.

A citation, or 'same as that paragraph', does not prove that a reader can see
the decision. A cue may request a second reading of a source. It cannot turn
a discarded or unreviewed draft into an explanation. All text at delivery is
still checked by the ordinary guide guard and re-bound on opening the page.
"""
import re
from collections import defaultdict,Counter
from notice_relations import flat
from required_actions import marks,SKIP
from action_reconcile import enough


# A feature is deliberately weaker than a fact. There is no vocabulary
# replacement here. Synonyms are used to avoid redundant questions.
FACETS={
    '대신 신청':r'대리(?:인|신청|발급|수령)|위임장|위임을|대신(?:해|신청|받|찾|내|작성|오|할)',
    '동의와 허락':r'(?:보호자|친권자|부모|법정대리인|후견인|세대주).{0,19}(?:동의|허락|승인)|동의서',
    '원본과 사본':r'원본|사본|복사본|복사해|복사한',
    '서명이나 도장':r'서명|날인|도장|직인|자필|서약서',
    '신분 확인':r'신분증|신분확인|본인(?:임을|인증|확인)|주민등록증|공동인증서',
    '도착과 발송 기준':r'소인(?:분|이|까지|을|만)|도착(?:분|하면|해야|해야만|일시|일자|한것|한서류|했|이기준|할것|기준)|도달(?:한|해야)',
    '여러 번 하면 생기는 일':r'중복(?:으로|수령|접수|신청|지원|참여|하면|수혜|등록|제출)|이중(?:지원|신청)|한사람(?:당|은)|한번만|한곳만|하나만|한가지만|두번이상',
    '추가 신청':r'별도(?:로)?(?:신청|제출|청약|접수|등록)|따로(?:신청|제출|접수|등록|청약)|다시(?:신청|제출|청약|접수|등록)|재신청|추가(?:등록|접수|신청|모집|제출)',
    '접수가 끝나는 기준':r'선착순|(?:예산|재원|수량|인원|물량).{0,8}(?:소진|차면|다쓰|떨어)|조기(?:종료|마감)|일찍(?:끝|마감)',
    '늦거나 하지 않으면':r'아니한(?:경우|때)|않으?면|않을경우|안하면|않으면|미(?:제출|납|신청|등록|수령|이행|신고|입금|결제|접수)|이행하지|기한을넘|기간이지나',
    '자격과 당첨에 미치는 영향':r'지위(?:를)?(?:상실|잃)|자격(?:이|을)?(?:사라|잃|없어지|상실|취소|박탈)|(?:당첨|선정|합격|신청|추천|결정|승인|등록|계약|접수)(?:이|을|은|를|가)?(?:자동(?:으로)?)?(?:무효|취소)|탈락|뽑히지|당첨되지|무효(?:가|처리)',
    '내지 않아도 되는 경우':r'면제|면해|내지않아도|낼필요가없|안내도|제출(?:하지않아도|을생략|생략)|생략가능',
    '신청자가 준비할 증명':r'주민등록(?:표)?(?:등본|초본)|등록(?:등본|초본)|등본|초본|증명서|확인서|증빙자료|증빙서류|증명할(?:수있는)?서류',
    '내야 하는 돈':r'자부담|본인부담|별도(?:로)?(?:결제|지급|납부|부담)|따로(?:내|결제|지불)|본인이(?:내|부담)|직접(?:내|지불)',
    '돈을 돌려받거나 돌려줄 때':r'환급|환불|환수|반환|돌려(?:받|주|줘|드|주지|내)|되돌려',
    '직접 갈 때':r'현장(?:에|방문|등록|접수|신청|발급|수령)|직접(?:가야|방문|가서|오|찾아|가면|내야|내세)|방문(?:해|할|신청|접수|수령|하|만|해야)',
    '이용할 수 없는 때':r'휴무|운휴|운행중지|미운행|운행하지않|무정차|정차하지|쉬는날|휴관|휴장|이용(?:할수없|불가|중단)|문을닫|운영하지않|다니지않',
    '안전하게 행동하는 방법':r'대피|피하세|피난|피해야|벗어나|피해가|하지마세|진입하지|접근하지|전원을(?:끄|차단)|치우|환기|막아야|제거해야',
}
FORM={
    '연락 방법':r'전화번호|연락처|휴대전화|핸드폰|휴대폰|이메일|메일주소|전자우편',
    '주소':r'주소|소재지|사는곳|있는곳|위치',
    '소속과 관계':r'와의관계|과의관계|과어떤관계|와어떤관계|관계를|관계도|어떤사이|근무처|소속',
    '누구의 정보인지':r'성명|이름|국적|생년월일|태어난날|등록번호',
    '쓰거나 가져올 물건':r'물품|장비|시설물|용품|기자재|물건|도구|준비물',
    '사람 수':r'인원|명수|참여자수|참가자수|참석자수|총원|몇명|사람수',
    '신청하는 이유와 용도':r'사유|이유|용도|사용목적|이용목적|쓰는목적|사용내용|이용내용|활동내용',
    '가격의 단위':r'원[/／](?:㎡|m²|m2|제곱미터|명|개|일)|(?:㎡|m²|m2|제곱미터|명|개|일)당(?:가격|얼마|금액|원)|제곱미터마다',
    '번호나 구분':r'지목|지번|종류|구분항목|종별|발급통수|신청매수|신청부수|장수|필요한수량',
}
RX={k:re.compile(v,re.I)for k,v in {**FACETS,**FORM}.items()}
OPERATIVE=re.compile('해야|하세요|하세|내면|필요|낼수|못하|수없|제외|일에|해야만|매주|먼저|이상|이하|초과|미만|신청|서류|제출|이내|시까지|접수|운행|출발|등록|선택|준비|금지|적어|쓰세|적으|방문|입장|결제|받아|피해|취소|예약|바뀌|다르|해당|신고|조건|이용|의무|가입|발급|마감')
def facets(x,form=False):
    s=flat(x)
    return frozenset(k for k,rx in RX.items()if(form or k not in FORM)and rx.search(s))
def _anchors(t):
    # Do not compare an event count against a date fragment; the full
    # number and date ledger remains in required_actions and inspect().
    return {a for a in marks(t)if a[0] in ('day','clock','route')
            or a[0]=='count'and a[-1] not in ('일','년')}
def _scan(a,raw,source,global_facets,global_marks,form):
    wanted=facets(a,form)&facets(raw,form)
    unique=wanted-global_facets
    numbers=(_anchors(a)&_anchors(raw))-global_marks
    return [(k,flat(q))for k,q in source if facets(q,form)&unique or _anchors(q)&numbers],unique,numbers

def questions(result,checks,v,book,main=()):
    """Audit claimed equivalence against the *retained text*. A number
    shared by a different programme is not proof of coverage or absence.
    Only reopen when the point was printed AND the second pass saw it.
    Ownership, numbers and correctness are tested again at delivery.
    """
    rows=result['lines']
    visible='\n'.join(x['text']for x in rows)
    form=result.get('purpose')=='서식'
    got=facets(visible,form);values=_anchors(visible)
    active={x.get('proposal'):x for x in rows if x.get('proposal')}
    todo=[];seen=set()
    table=dict(v.get('reconciliation')or{})
    extra=[]
    for k,into in (v.get('suppressed')or{}).items():
        if type(k)==int and 1<=k<=len(main):
            extra.append(main[k-1]);table[str(k)]=dict(disposition='same',into=into)
    for t in list(checks)+extra:
        decision=table.get(str(t['n']))or{}
        if decision.get('disposition') not in ('same','join'):continue
        line=t['line'];text=line['t']
        source=[(i,book.labels[i]) for i in dict.fromkeys(line['ids']) if i in book.labels and not SKIP.search(flat(book.labels[i]))]
        if not source or not OPERATIVE.search(flat(text)) or not 10<=len(text)<=480:continue
        candidate='\n'.join(q for _,q in source)
        direct,terms,nums=_scan(text,candidate,source,got,values,form)
        recipients=[active[k]for k in decision.get('into',[])if k in active]
        missing=not recipients
        # A second channel about another programme with the same amount
        # still needs evidence. Inspect routing locally before asking.
        shared=facets(text,form)&facets(candidate,form)
        distinct=shared-set().union(*(facets(z['text'],form)for z in recipients))
        if not terms and not nums and distinct and recipients:
            absent=set()
            for i,q in source:
                # Only words sharing a source address with the selected
                # action. Broader overlaps are too weak to justify a query.
                if any(flat(q)in flat(s['quote']) for x in rows for s in x['spans'] if facets(x['text'],form)&distinct):continue
                if any(flat(q)in flat(s['quote']) for x in recipients for s in x['spans']):absent|=distinct&facets(q,form)
            if len(absent)>=2 and not enough(text,visible):
                terms=absent;direct=[(i,flat(q))for i,q in source if facets(q,form)&absent]
        if not direct or (not nums and enough(text,visible)):continue
        if not nums and len(terms)==1 and terms<={'원본과 사본','직접 갈 때','서명이나 도장','신청자가 준비할 증명'} and not missing:continue
        # Review original identifiers rather than the discarded rewording.
        anchors=[k for k,_ in direct]
        token=tuple(anchors),tuple(sorted(terms)),tuple(sorted(nums))
        if token in seen:continue
        seen.add(token)
        priority=0 if missing or terms&{'늦거나 하지 않으면','자격과 당첨에 미치는 영향','접수가 끝나는 기준','동의와 허락'} else 1 if nums else 2
        todo.append((priority,t['n'],dict(anchor=anchors,read_with=[i for i,_ in source],focus=sorted(terms),values=sorted(nums),previous=t['n'],no_receiver=missing)))
    return [x for _,_,x in sorted(todo)[:7]]

RULES="""
최종 대조는 독자의 입장에서 처음부터 끝까지 할 수 있는지를 본다. 같은 근거나 같은 단어가 있어도 답이 완성되지 않았을 수 있다. 준비 후 실제 제출, 접수 후 확인, 선정 후 별도 신청이나 납부처럼 앞 행동을 마쳐도 다음에 해야 하는 일이 있는지 본다. 둘 이상의 행동에 같은 제한을 붙인 경우 한쪽만 설명하지 않는다. 날짜를 지웠다면 누가 무슨 일을 시작하고 마치는 때인지, 예상 결과나 제한까지 언제 어떤 조건에서 적용되는지 전부 원문에서 다시 확인한다. 질문이 문서와 맞지 않으면 그 주제에 대답을 만들지 않는다. 앞에 적었거나 단지 참고, 홍보, 사례, 담당 부서용 절차라면 덧붙이지 않는다.
추가대조에는 같은 내용으로 합치려던 안내나 긴 원문에서 잃기 쉬운 결정이 있다. 확인할 번호마다 대조결과를 하나씩 적어라. anchor는 반드시 원문에서 새로 읽을 번호, read_with는 함께 읽을 문맥이다. focus는 확인할 주제일 뿐이고 정확하지 않을 수 있다. 다른 안내가 같은 원문을 인용하거나 같은 숫자를 쓰더라도 같은 사람의 같은 조건이 실제 글에 있어야 전달된 것이다.
retained와 이번 answers, complete에 그 사람의 행동과 예외까지 이미 있으면 present, 실제 이용자에게 부수적인 정보는 secondary, 원문만으로 확실하지 않으면 uncertain이다. 제목이나 사례를 되풀이하거나 문의처만 보충하지 않는다. 빠져 있으면 {add:한 가지 결정에 관한 짧은 문장과 정확한 ids}을 쓴다. 반드시 anchor 중 직접 근거와 대상, 단서를 정하는 다른 번호도 함께 붙인다. 같은 일을 다시 요약하지 말고 어떤 사람이 언제 어떤 방법으로 무엇을 해야 하는지 빠진 부분만 자연스럽게 풀어라. 서식은 누가 어떤 칸에 무엇을 어떤 단위로 쓰는지, 서류는 유효기간과 제출 조건을 포함한다. 작성 예와 기관에서 채울 칸을 지시로 바꾸지 마라. 같은 내용을 다른 대조결과나 complete로 두 번 보충하지 않는다.
"""
def request(data,form,slots,line_schema,result):
    if not slots:return form
    from service import obj
    # Field IDs are independent of model plan counters and repairs.
    names=['q'+str(i+1)for i in range(len(slots))]
    defs=dict(form.get('$defs',{}))
    defs['slotAnswer']=dict(anyOf=[dict(type='string',enum=['present','secondary','uncertain']),obj(dict(add=line_schema))])
    fields=dict(form['properties'])
    fields['대조결과']=obj({n:{'$ref':'#/$defs/slotAnswer'}for n in names})
    data['추가대조']={n:{k:s[k]for k in ('anchor','read_with','focus')}for n,s in zip(names,slots)}
    for n,s in zip(names,slots):
        if s.get('origin')=='source_contract':
            from action_manifest import small
            data['추가대조'][n]['find']=[small(r) for r in s['pieces']]
    data['retained']=[z['text']for z in result['lines']]
    return dict(obj(fields),**{'$defs':defs})

def fulfill(result,slots,response,book,keys,units,core):
    if not slots:return
    answer=(response or {}).get('대조결과') if isinstance(response,dict)else {}
    if not isinstance(answer,dict):answer={}
    log=[];result['decision_checks']=log
    form=result.get('purpose')=='서식'
    for i,q in enumerate(slots,1):
        key='q'+str(i)
        x=answer.get(key)
        row=dict(id=key,source=q['anchor'],proposal=q['previous'],focus=q['focus'],status='unresolved')
        log.append(row)
        if x in ('secondary','present','uncertain'):
            row['status']=x;continue
        if not isinstance(x,dict)or set(x)!={'add'} or not isinstance(x['add'],dict):continue
        line=x['add'];ids=line.get('ids')
        if (not isinstance(ids,list)or not ids or any(type(j)!=int or j not in book.raw for j in ids)
            or not set(ids).intersection(q['anchor']) or not isinstance(line.get('t'),str)):continue
        valid,errors=core.inspect(book.convert(line),keys,units)
        if not valid or errors:
            row['errors']=errors;continue
        t=valid['text']
        if not 9<=len(t)<=285 or re.match('^(?:이때|이 경우|이 기간|또한|이후 |위의 |이것|그중|이 중|단,|다만 |그 밖에|다음과 같|그때|이 안내)',t):continue
        if re.search('없어서|기재되어 있지|확인할 수 없|모르겠|문의해 보|추가로 확인|적혀 있지|참조해|보여주지|위 안내|위와 같이|해당 문서',t):continue
        original=set()
        for j in set(ids).intersection(q['anchor']):
            pos=keys[book.raw[j]['i']-1]
            if any(s['id']==pos and flat(book.labels[j]) in flat(s['quote']) for s in valid['spans']):
                original.add(j)
        if not original:continue
        proof='\n'.join(book.labels[j]for j in original)
        printed=facets(proof,form)&set(q['focus'])
        numbers=_anchors(proof)&set(q['values'])
        prior='\n'.join(z['text'] for z in result['lines'])
        fresh=facets(t,form)&printed-facets(prior,form)
        new_numbers=_anchors(t)&numbers-_anchors(prior)
        if q.get('origin')=='source_contract':
            import action_manifest
            if not any(action_manifest.fresh(entry,t,proof,result['lines'])for entry in q['pieces']):
                row['status']='no_new_detail';continue
            fresh=True
        if q.get('origin')=='source_step':
            import action_trace
            if not action_trace.fresh(q,t,proof,result['lines'],form):
                row['status']='no_new_step';continue
            fresh=True
        if not fresh and not new_numbers:
            row['status']='no_new_anchor';continue
        if enough(t,prior) or any(enough(t,z['text'])for z in result['lines']):
            row['status']='overlap';continue
        if not (OPERATIVE.search(flat(t))or form):continue
        if valid['role']=='문의' or re.search('담당자에게문의|문의할수|참고용|예시로|예를들어',flat(t)):continue
        if len(t)>70 and any(enough(z['text'],t)and len(z['text'])>=.72*len(t)for z in result['lines']):
            row['status']='overlap';continue
        # No overwriting a different action, its page link or its condition.
        addresses={s['id']for s in valid['spans']}
        rows=result['lines']
        nearby=[i for i,v in enumerate(rows) if addresses.intersection(s['id']for s in v['spans'])]
        j=max(nearby)+1 if nearby else next((k for k,v in enumerate(rows)if v['role']=='문의'),len(rows))
        rows.insert(j,dict(valid,review='address_review'))
        row['status']='added'
    result['counts']['accepted']=len(result['lines'])

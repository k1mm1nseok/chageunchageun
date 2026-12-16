"""Bind explicit continuations without borrowing facts from surrounding text."""
import re
from collections import defaultdict
from fact_checks import normalize,dates,quantities

CONTINUATION=re.compile(r'^(?:[※＊*○●❍\-]\s*)?(?:다만(?=[\s,，:：]|$)|단\s*[,，:：]|예외\s*[:：]|그럼에도 불구하고|이 경우(?=[\s,，]|에는))')
QUALIFYING_NOTE=re.compile(r'^(?:※|\*|＊)\s*[^\n.]{0,96}(?:제외|제한|면제|한정|에\s*한함|불가(?!피)|경우에만|변경될\s*수|달라질\s*수|대신|받지\s*않)')
HEADING=re.compile(r'^(?:제\s*\d+\s*[장절]|(?:별지|별표|붙임)\s*\d|[ⅠⅡⅢⅣⅤⅥⅦ]+\s)')
def qualifies_previous(previous,unit):
    if previous.get('page')!=unit.get('page'):return False
    raw=unit['text'].strip()
    if re.match(r'^[＊*•▸▶]\s*(?:또는|혹은|해당 |이 경우|이를 )',raw):return True
    if not (QUALIFYING_NOTE.match(raw) or re.match(r'^(?:※|[*＊])\s*[^.\n]{0,70}(?:연령|나이|상한|기한|기간)[^.\n]{0,26}(?:연장|완화|특례)',raw)):return False
    # A leading note inside a new labelled block may be its own caption.
    # Two neighboring bullet markers by themselves are not a dependency.
    if re.search(r'\n[ \t]*[가-힣 ]{2,18}[:：]',raw):return False
    if previous['text'].lstrip().startswith(('※','*','＊')) and not QUALIFYING_NOTE.match(previous['text'].strip()):return False
    return True

def linked_runs(units):
    """Adjacency is a co-reading constraint, never authority for a new fact."""
    runs=[];prev=None
    for k,u in units.items():
        if u.get('parent_id'):continue
        if (u.get('kind')!='text' or u.get('source_quality') or u.get('coordinate_reading_lines')
                or HEADING.match(u['text'].strip())):
            prev=None
            continue
        if prev and units[prev].get('article')!=u.get('article'):prev=None
        if prev and (units[prev].get('column') or u.get('column')) and (
            units[prev]['page']!=u['page'] or units[prev].get('column')!=u.get('column')):
            prev=None
        if (prev and 0<=u['page']-units[prev]['page']<=1 and (
                CONTINUATION.match(u['text'].strip()) or
                qualifies_previous(units[prev],u))):
            if runs and runs[-1][-1]==prev:runs[-1].append(k)
            else:runs.append([prev,k])
        prev=k
    return runs

def keep_together(jobs,runs):
    # Move the split after a protected run. Moving whole jobs avoids losing
    # source order or splitting other same-paragraph units.
    owner={k:i for i,job in enumerate(jobs) for k in job}
    cuts=set()
    for run in runs:
        idx=[owner[k] for k in run if k in owner]
        if idx:cuts.update(range(min(idx),max(idx)))
    out=[]
    for i,job in enumerate(jobs):
        if i-1 in cuts:out[-1].extend(job)
        else:out.append(job[:])
    return out

def package(rows,runs,blocked,ordinals):
    """Each response was checked on its IDs first. Never expose a detached
    permission if its explicit exception failed, or a dangling exception."""
    for run in runs:
        keys=set(run)
        parts=[r for r in rows if keys.intersection(r['ids'])]
        if not parts:continue
        covered={k for r in parts for k in r['ids']}
        if not keys<=covered:
            for r in parts:
                blocked[ordinals[r['ids'][0]]]=['함께 읽어야 하는 조건이나 예외를 확인하지 못했어요.']
            rows=[r for r in rows if r not in parts]
            continue
        if len(parts)==1:
            parts[0]['linked_rule']=True
            continue
        # Joined rows keep the original order, source IDs and explicit exception.
        # This also prevents compile_result regrouping by a repeated heading.
        first=parts[0]
        first.update(body='\n'.join(r['body'] for r in parts),ids=[k for r in parts for k in r['ids']],
                     context=list(dict.fromkeys(k for r in parts for k in r['context'] if k not in covered)),
                     linked_rule=True)

        rows=[r for r in rows if r not in parts[1:]]
    return rows

def compact(s):return re.sub(r'\s+','',s)

OWNER_HEADERS=('대상','대상자','적용대상','지원대상','신청대상','이용대상','이용자','모집대상','학년','지역','지역명','지원항목','신청방법','접수방법','신청유형','유형','신청구분','모집구분','종류','항목','구분')
VALUE_HEADER=re.compile('지원액|금액|한도|가격|인원|요금|금$|비용|기간|기한|일자|일정|날짜|정원|신청일|접수일|마감|시각|시간|횟수|수량|지원내용|이용료|부담액|단가|연령|나이')
def labelled_rows(rows):
    fields=[[(compact(h),v.strip()) for h,v in zip(row['columns'],row['cells'])] for row in rows]
    def label(row,h):
        names={compact(v) for name,v in row if name==h}
        if len(names)==1 and re.fullmatch('[가-힣A-Za-z0-9]{2,20}',next(iter(names))):
            return next(iter(names))
    options=[[label(row,h) for row in fields] for h in OWNER_HEADERS]
    labels=max((col for col in options if all(col)),key=lambda col:len(set(col)),default=[])
    return fields,labels

def other_row_errors(ids,units,answer):
    # A one-row claim may use all the right numbers, yet name a different
    # row. Only check explicit labels from the same table and source ID.
    if len(ids)!=1 or not units[ids[0]].get('table_cells'):return []
    key=ids[0]
    group=re.fullmatch(r'(.+:t\d+r)\d+',key)
    if not group:return []
    keys=[k for k,v in units.items() if k.startswith(group[1]) and v.get('table_cells')]
    if len(keys)<2:return []
    rows=[units[k]['table_cells'] for k in keys]
    fields,labels=labelled_rows(rows)
    if not labels or len(set(labels))<2:return []
    idx=keys.index(key)
    if not any(VALUE_HEADER.search(h) and typed_values(v) for h,v in fields[idx]):return []
    expected=labels[idx]
    found={compact(m[0]) for m in owner_pattern(set(labels)).finditer(answer)}
    if found and expected not in found and not any(n in compact(units[key]['text']) for n in found):
        return ['설명에 같은 표의 다른 행에 있는 대상이 들어갔어요. 적용 대상을 다시 확인하세요.']
    return []

def table_errors(rows,answer):
    if not rows:return []
    # Select one consistent column across the rows. No guessing for merged
    # headers, missing cells, duplicates or multiple independent subject axes.
    fields,labels=labelled_rows(rows)
    profiles=defaultdict(set)
    for who,row in zip(labels,fields):
        for h,v in row:
            if VALUE_HEADER.search(h):profiles[who].update(typed_values(v))
    if len(profiles)==1 and len(rows)==1:
        who=next(iter(profiles))
        if profiles[who] and not owner_pattern(profiles).search(answer) and re.fullmatch(r'[가-힣]+(?:학생|교사|회원|가구|주민|단체|기업|부모|장애인|공무원|사업자|종사자|가입자)',who):
            return ['표의 수치가 누구에게 적용되는지 설명에 밝혀 주세요.']
    if len(profiles)>=2 and mismatched(profiles,answer,strict=True):
        return ['표에서 대상별 금액, 인원 또는 날짜가 맞게 연결됐는지 확인해야 해요. 대상별로 문장을 나눠 주세요.']
    return []

def typed_values(text):
    s=normalize(text)
    result={('q',v) for v in quantities(s)}|{('day',y,m,d) for y,m,d in dates(s)}
    result.update(('clock',int(h),int(m)) for h,m in re.findall(r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)',s))
    result.update(('count',int(n),u) for n,u in re.findall(r'(?<![\d.])(\d+)\s*(회선|회(?!선|원|사)|권(?!리)|매(?!일))',s))
    return result

def owner_pattern(profiles):
    return re.compile(r'(?<![가-힣0-9A-Za-z])(?:'+'|'.join(r'\s*'.join(map(re.escape,k)) for k in sorted(profiles,key=len,reverse=True))+r')(?=$|[^가-힣A-Za-z0-9]|은|는|의|에게|이|가|을|를|만|부터|에|도|으로|로|과|와)')

def statements(text):
    return re.split(r'(?<=[다요][.!?])\s+|[\n;；]|[,，]\s*(?=[가-힣]{2,18}(?:은|는|에게|[:：])\s*)',text)

def mismatched(profiles,answer,strict):
    found=defaultdict(set)
    pattern=owner_pattern(profiles)
    years={f[1:] for values in profiles.values() for f in values if f[0]=='day'}
    for sentence in statements(answer):
        owners={compact(m[0]) for m in pattern.finditer(sentence)}
        if len(owners)!=1:continue
        who=owners.pop()
        for fact in typed_values(sentence):
            if fact[0]=='day':
                matches=[date for date in years if date[1:]==fact[2:] and (not date[0] or not fact[1] or date[0]==fact[1])]
                if len(matches)==1:fact=('day',*matches[0])
            found[who].add(fact)
    for owner,facts in profiles.items():
        others=set().union(*(v for k,v in profiles.items() if k!=owner))
        if (found[owner] & others)-facts:return True
        if strict and (facts-others)-found[owner]:return True
    return False

def prose_errors(source,answer):
    # Only an explicit assignment to a different named subject is a conflict.
    # Do not penalize paraphrases or infer an owner from a nearby paragraph.
    profiles=defaultdict(set)
    for sentence in statements(source):
        m=re.match(r'^\s*[-•○]?\s*([가-힣]{2,15})(?:은|는|에게는|에게|\s*[:：])\s*(.{1,80})$',sentence)
        if not m or re.search(r'경우|다만|대신|또는|제외|[가-힣]{2,}(?:은|는)\s',m[2]):continue
        facts=typed_values(m[2])
        if facts:profiles[m[1]].update(facts)
    if len(profiles)>1 and mismatched(profiles,answer,strict=False):
        return ['다른 대상에 해당하는 날짜나 수치가 이 대상의 설명에 들어갔어요.']
    return []

# Test the noun governing the exclusion, rather than any negative in the answer.
OWNER=r'(?:대리인|본인|신청인|신청자|보호자|이용자|학생|재학생|휴학생|졸업생|직장가입자|지역가입자|신규\s*신청자|기존\s*이용자|미성년자|성인|법인|개인|세대주|세대원|사업자|참여자|수급자|주말|토요일|일요일|공휴일|외국인|재직자|퇴직자|[가-힣]{2,8}(?:기관|시설|단체|사업자))'
EXCLUSION=re.compile(r'(?<![가-힣])('+OWNER+r')(?:[은는을를]|의 경우)?\s*(?:(?:신청|지원|접수|선정|참여)\s*대상에서\s*)?(?:제외(?!하지|되[지])|신청\s*불가)')
def scope_errors(source,answer):
    errors=[]
    for m in EXCLUSION.finditer(source):
        if re.match(r'\s*(?:하지|되지|하지는|대상이\s*아)',source[m.end():]):continue
        who=compact(m[1])
        segments=re.split(r'(?<=[다요][.!?])\s+|\n|[，;]|(?:지만|반면|하는데|가능하고|할 수 있고)\s*|,\s*(?=[가-힣]+(?:은|는)\s)',answer)
        if not any(not re.search('제외하지|제외되지|제외하지는|불가능하지|제외 대상이 아니',s) and re.search(r'(?<![가-힣])'+r'\s*'.join(map(re.escape,who))+r'(?![가-힣]{2,}(?:자|인))',s) and
            re.search(r'제외(?!\s*(?:하지|되지))|안\s*돼|받지\s*못|할\s*수\s*없|받을\s*수\s*없|아니|되지\s*않|않아|빼고|뺀|빼요|불가',s)
            for s in segments):
            errors.append(who+'에 적용되는 제외 조건을 확인해야 해요.')
    # Two alternatives can be present while the common gate has been lost.
    a,b=compact(source),compact(answer)
    if re.search(r'(?:모두|전부)\s*(?:충족|해당|갖추|만족|필요)',a) and re.search(r'하나만|어느하나|중하나|하나이상',b) and not re.search(r'모두|전부|동시에|함께|다갖|둘다',b):
        errors.append('모두 필요한 조건을 선택 조건으로 바꿨어요.')
    for item in re.finditer(r'(?:다만|단[,，])([^.!?\n]{1,130})',source):
        tail=compact(item[1])
        if re.search(r'면제|생략가능|필요없|않아도',tail) and not re.search(r'면제|생략|필요없|필요가없|않아도|안해도|안내도',b):
            errors.append('예외로 하지 않아도 되는 일이 빠졌어요.')
    return errors

# Printed list captions are context only. Keep them out of eligibility evidence
# for unrelated paragraphs, even when the same noun appears elsewhere.
RESTRICT=r'(?:(?:제외|금지|불가|면제)(?:\s*(?:대상자?|서류|항목))?|다음\s*중\s*(?:어느\s*)?하나|다음\s*(?:조건을?\s*)?모두)'
CAPTION=re.compile(r'^(?:\d{1,2}[.)]|[가-힣][.]|[○❍□●■])?\s*([가-힣 ]{0,18}(?:'+RESTRICT+r'|제한|예외|유의사항|우선순위|우선선발|신청자격|신청조건|지원대상|제출서류|접수방법|신청방법))\s*[:：]?$')
def list_context(units):
    contexts={}
    current=None
    for k,u in units.items():
        if u.get('parent_id'):continue
        if u.get('kind') not in ('text','section_heading') or u.get('source_quality'):
            current=None
            continue
        line=u['text'].strip()
        if current and units[current].get('column')!=u.get('column'):current=None
        if current and (units[current]['source']==u['source'] or
                        (units[current].get('page')==u.get('page') and u.get('page') and
                         not u.get('coordinate_reading_lines') and not units[current].get('coordinate_reading_lines') and
                         re.search(RESTRICT+r'\s*[:：]?$',units[current]['text']))) and re.match(r'^(?:[-–](?!\d)|[•▪]|[①-⑳])',line):
            contexts[k]=current
        else:
            current=k if '\n' not in line and CAPTION.fullmatch(line) else None
    if any(v.get('list_ref') for v in units.values()):
        from clause_links import captions
        contexts.update({k:p for k,(_,p) in captions(units).items() if p==units[k].get('list_ref')})
    return contexts

def check_list_context(r,units,contexts):
    errors=[]
    for k in r['ids']:
        parent=contexts.get(k)
        if not parent:continue
        caption=compact(units[parent]['text']).rstrip(':：')
        text=compact(r['body'])
        if re.search(r'(제외|금지|불가)(대상자?|서류|항목)?$',caption):
            if not re.search(r'제외|할수없|받을수없|금지|안돼|해당하지않|대상이아니|못해|못받|불가',text) or re.search('제외(?:되지|하지|되지는|하지는)않|제외대상이아니|금지하지않|불가능하지않',text):
                errors.append('목록 제목의 제외 또는 금지 조건을 다시 확인해야 해요.')
        if re.search('면제(대상자?|서류|항목)?$',caption):
            if not re.search('면제|않아도|안내도|안해도|필요없|필요가없',text) or re.search('면제(?:되지|하지|되지는|하지는)않|면제대상이아니|면제불가',text):
                errors.append('목록 제목의 면제 조건을 다시 확인해야 해요.')
        if re.search('다음중(어느)?하나$',caption) and re.search('모두필요|모두갖|둘다필요|모두충족',text):
            errors.append('하나만 필요한 목록을 모두 필요한 것으로 바꿨어요.')
        if re.search('다음(조건을?)?모두$',caption) and re.search('하나만|중하나|하나이상',text):
            errors.append('모두 필요한 목록을 하나만 필요한 것으로 바꿨어요.')
    return errors

def split_sense(s):
    # Only affirmative comparatives, with their exact unit. A negative
    # or concessive ending is not interchangeable with an open boundary.
    s=re.sub(r'(\d+(?:\.\d+)?\s*(?:만원|원|명|개월|세|일|%|㎡))\s*보다\s*(적|낮|작|많|높|크)(?=으면|을\s*경우|은\s*(?:사람|경우|가구|때)|아요|습니다)',
             lambda m:m[1]+('미만' if m[2] in ('적','낮','작') else '초과'),s)
    # A particle in 'N원을 초과하면' does not change the open bound.
    s=re.sub(r'(\d+(?:\.\d+)?\s*(?:만원|원|명|개월|세|일|%|㎡))(?:을|를)\s*초과(?=하(?:면|는|여|고)|할\s*경우|한\s*경우)',r'\1초과',s)
    # Use a bound comparator only when it is affirmative. Do not treat
    # "넘지 않으면", "넘어도" or an approximate range as an open boundary.
    return re.sub(r'(\d+(?:\.\d+)?\s*(?:만원|원|명|개월|세|일|%|㎡))(?:을|를)?\s*넘(?:으면|는 경우|을 경우|는다면)',r'\1초과',s)

def split_problems(r,units,runs,contexts):
    ids=set(r['ids'])
    errors=check_list_context(r,units,contexts)
    for run in runs:
        if not ids.intersection(run):continue
        if ids-set(run):
            errors.append('조건과 단서가 다른 주제에 섞였어요.')
    return errors

# A restriction at the end of an otherwise independent paragraph can get
# attached to the beginning of the next response. Require evidence on both
# sides of "or", and never use another page or table as a donor.
def boundary_move(first,second,units):
    if len(first['ids'])!=1 or len(second['ids'])!=1:return
    a,b=(units[r['ids'][0]] for r in (first,second))
    if a['source']!=b['source'] or any(u['kind']!='text' or u.get('source_quality') or
        u.get('coordinate_reading_lines') for u in (a,b)):return
    left,right=first['body'],second['body']
    if not left or not right or not re.search(r'제한|제외|금지|불가',a['text']):return
    if re.search(r'거나|또는|혹은',left+b['text']):return
    tail=a['text'].strip().splitlines()[-1]
    options=re.split(r'\s+(?:또는|혹은)\s+',tail)
    if len(options)!=2 or re.search(r'\d',tail) or not re.match(r'[-•○]',tail):return
    sentences=re.split(r'(?<=[다요][.!?])\s+',right,maxsplit=2)
    if len(sentences)<2:return
    parts=re.split(r'거나,?\s+|\s+(?:또는|혹은)\s+',sentences[0])
    if len(parts)!=2 or not re.search(r'할 수 없|받을 수 없|제외돼|하지 못|신청 불가|안 돼',parts[1]):return
    if re.search(r'않는 경우|제외하지|불가능하지|(?:할|받을) 수 없지',sentences[0]):return
    # Require an exclusive anchor carried over from the original last bullet,
    # plus distinct matching spans on each side of the connective.
    def spans(s):
        s=compact(s)
        return {s[i:i+3] for i in range(len(s)-2) if re.fullmatch('[가-힣]{3}',s[i:i+3])}
    common=[spans(x)&spans(y) for x,y in zip(options,parts)]
    if not all(common) or not (set.union(*common)-spans(b['text'])-spans(left)):return
    if any(not (m-spans(other)) for m,other in zip(common,parts[::-1])):return
    if len(sentences)==3 and CONTINUATION.match(sentences[1]):
        if not re.search(r'[(（].*(?:가능|제외|예외|허용|불가)[)）]',tail):return
        if '가능' in tail and not re.search('수 있어|가능|돼요',sentences[1]):return
        qualifier=tail[tail.rfind('(')+1:] if '(' in tail else tail[tail.rfind('（')+1:]
        if '가능' not in qualifier or re.search('불가능|제외|금지|불가',qualifier):return
        if re.search(r'없|못|않|불가|금지',sentences[1]):return
        # Match the actual object of the permission, including same vs different.
        norm=lambda v:compact(v).replace('상이','다른').replace('동일','같은')
        subject=re.sub(r'(?:은|는|도)?가능[)）]$','',norm(qualifier))
        if len(subject)<2 or subject not in norm(sentences[1]):return
        portion=' '.join(sentences[:2]);remaining=sentences[2]
    else:
        if re.search('[（(]',tail):return
        portion=sentences[0];remaining=' '.join(sentences[1:])
    if re.search(r'\d',portion) or CONTINUATION.match(remaining) or not remaining:return
    if not spans(remaining)&spans(b['text']):return
    if re.search('미도래|미경과',tail):
        if not re.search(r'지나지 않|도래하지 않|경과하지 않|지나지 않은|미도래|미경과',portion):return
    for side,wording in zip(options,parts):
        for label in re.findall(r'(?<![가-힣])'+OWNER,side):
            if label not in wording:return
        if '동일' in side and not re.search(r'동일|같은',wording):return
    return dict(first,body=left+'\n'+portion),dict(second,body=remaining)

def equivalent_exclusion(source,answer):
    """Accept an exclusion tied to the same action and beneficiary, not a stray '제외'."""
    actions=re.findall(r'(지원|접수|신청|참여|이용|선정)불가(?!피)',compact(source))
    if len(actions)!=1 or len(re.findall(r'금지(?!원|급)|불가(?!피)|하지마십|할수없',compact(source)))!=1:
        return False
    action=actions[0]
    line=next((s for s in source.splitlines() if action+'불가' in compact(s)),'')
    owner=re.search(r'([가-힣]{2,12})(?:은|는|의 경우)\s*'+action+r'\s*불가',line)
    if not owner:return False
    before=compact(line).split(action+'불가')[0]
    groups=[('동절기','겨울철','겨울'),('하절기','여름철','여름'),('상반기',),('하반기',),('신규',),('기존',)]
    for part in re.split(r'[.!?\n,]|지만|반면|대신',answer):
        s=compact(part)
        if owner[1] not in s or not re.search(action+r'(?:대상|대상자)(?:에서|에선|으로부터)?제외(?:돼요|됩니다|해요|합니다|되며|되고|된다|$)',s):continue
        if any(any(term in before for term in g)!=any(term in s for term in g) for g in groups):continue
        return True
    return False

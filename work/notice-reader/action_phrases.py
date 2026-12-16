"""Source-scoped verb phrases. No generation facts, example amounts or old document text."""
from functools import lru_cache
from pathlib import Path
from collections import defaultdict
import hashlib,re
from term_matching import lexical_text, matches_term,sense_allowed
from expression_bank import unquoted
CARDS=Path(__file__).with_name('action_phrases.tsv')
SIG=hashlib.sha256(CARDS.read_bytes()).hexdigest()
# Some earlier library entries are for boundary validation only. They remain
# in local evidence and check logic, not in the rewrite instruction budget.
SIMPLE=set('이내에 내역 사항 즉시 해당자 동의 참고 사항 다양한 에이아이,AI 가드레일 링크 공고일자 서류 준비물 사유 안내 이용방법 주의사항 신청서류 접수기간 신청자격 모집기간 원본 작성 신청자 제출방법 문의처 접수처 이상 이하 이내 이전 이후 초과 미만 또는 그리고 중 해당 필수 불가 신청 신청기간 제출서류 공고 주소 전화 제출 접수 링크 가드레일 버스 온라인 홈페이지 이메일 사진 문자 수강료 이름 문의 준비물 연락처 모집인원'.split())
SPLIT=re.compile(r'\n|[!?。;]|(?<=[다요함음])\.(?:\s|$)|\t| {3,}')
def compact(s):return re.sub(r'\s+','',s)
@lru_cache(maxsize=1)
def bank():
    db={}
    for x in CARDS.read_text().splitlines():
        if not x or x.startswith('#'):continue
        term,yes,no,hint=x.split('\t')
        if re.search(r'\d|https?://|@',hint) or compact(term) in db:raise ValueError('term data')
        db[compact(term)]=(term,re.compile(yes),re.compile(no) if no!='-' else None,hint)
    return db

def soft_wraps(key,term,text):
    """Join a single soft wrap *inside* a known long noun only.
    Never borrow context for a complete ambiguous word from the next
    line. Ignore strong gaps, shifts, and column boundaries.
    """
    from term_matching import _pattern
    if len(key)<4 or '\n' not in text or not re.fullmatch('[가-힣a-zA-Z]+',key):return
    pat=_pattern(term)
    lines=text.splitlines()
    for a,b in zip(lines,lines[1:]):
        if abs(len(a)-len(a.lstrip())-(len(b)-len(b.lstrip())))>4:continue
        if '\t' in a+b:continue
        x,y=a.strip(),b.strip()
        if not x or not y or '   ' in x or '   ' in y or '|' in x+y:continue
        if not re.search('[가-힣a-zA-Z]$',x) or not re.match('[가-힣a-zA-Z]',y):continue
        # Never join an isolated data cell to the next named one.
        joined=x+' '+y
        for m in pat.finditer(joined):
            # A particle alone may wrap. It is not part of the noun.
            if not m.start()<len(x)<m.end() or len(compact(x[m.start():]))>=len(key):continue
            pair=SPLIT.split(x)[-1]+' '+SPLIT.split(y)[0]
            if not matches_term(pair,[term]):continue
            yield compact(pair)
            break

def scan(text):
    """An ambiguous term with both meanings in one unit is withheld."""
    cleaned=unquoted(lexical_text(text))
    parts=[(p,compact(p)) for p in SPLIT.split(cleaned) if p.strip()]
    whole=compact(cleaned)
    for key,(term,yes,no,tip) in bank().items():
        if key in SIMPLE:continue
        if key not in whole:continue
        observed=[p for s,p in parts if key in p and matches_term(s,[term])]
        observed.extend(soft_wraps(key,term,cleaned))
        if not observed:continue
        # A technical noun may occupy its own line in a curriculum
        # cell. Its positive context must be within the same short unit.
        if key in ('조건부서식',) and len(whole)<=245 and yes.search(whole) and not (no and no.search(whole)):
            observed=[whole]
        if not all(yes.search(p)and not(no and no.search(p))for p in observed):continue
        if key!='본인부담금' and not sense_allowed(term,cleaned):continue

        yield term,tip
def covered_here(key,chosen,text):
    """Test containment of occurrences, not of the words in a lexicon.
    A provisional round and an additional round may share one schedule.
    Ordinary Korean word boundaries and inflected stems are still required
    by the local matcher. Ambiguous evidence can never qualify a new card.
    """
    if key in chosen:return True
    longer=[x for x in chosen if key in x]
    if not longer:return False
    if len(key)<2 or not re.fullmatch('[가-힣A-Za-z0-9]+',key):return True
    from term_matching import _pattern
    view=unquoted(lexical_text(text))
    # A short word in a separate part of this very same address is useful.
    # Do not infer such a word from two adjacent table cells.
    ranges=[m.span() for t in longer for m in _pattern(t).finditer(view)]
    return all(any(a<=m.start() and b>=m.end() for a,b in ranges)
               for m in _pattern(key).finditer(view) if not re.search(r'\n|\t| {3,}',m[0]))

def retrieve(units,keys,baseline):
    """Prefer a supported phrase to the definition of a single component."""
    found=defaultdict(list)
    active={}
    for k in keys:
        u=units[k]
        if u.get('source_quality') or u.get('unresolved_columns') or u.get('kind')=='section_heading' or u.get('diagram_context'):continue
        items=sorted(scan(u['text']),key=lambda v:-len(compact(v[0])))
        active[k]=[]
        for t,hint in items:
            key=compact(t)
            if covered_here(key,active[k],u['text']):continue
            active[k].append(key);found[t,hint].append(k)
    additions=[]
    for loc,t,hint in baseline:
        key=compact(t)
        if key in SIMPLE or key in bank():continue
        if len(key)<2:continue
        remaining=[k for k in loc if k in units and not covered_here(key,active.get(k,()),units[k]['text']) and
                    not units[k].get('source_quality') and not units[k].get('diagram_context')
                    and applicable(t,units[k]['text'],hint)]
        if remaining:additions.append((remaining,t,hint))
    return [(ids,t,hint) for (t,hint),ids in found.items()]+additions

def priority(term):
    k=compact(term)
    if k in bank() and len(k)>3:return 0
    if k in bank():return 1
    return 2

STYLE=re.compile(r'연납|선수\s*과목|이수\s*학기|이수\s*대상|업력|공동\s*이용|세대\s*구성원|법정\s*대리인|명의인|제\s*(?:3|삼)\s*자\s*제공|납부\s*필증|예산\s*소진|미납|소정\s*양식|유선\s*확인|임대차\s*계약서|공시\s*송달|전액\s*환불|(?<![가-힣])상정(?!보|상|리)|직계\s*존속|직계\s*비속|행정정보|직권|유관|이첩|이행|귀속|(?<![국실시항장도관])내외|소지자|[미부]제출|모집인원|미충족|미준수|귀책|결격|지참|[기표]재|날인|구비|제반|별도[로의]?\s*(?:고지|안내|통보)|유의|공람|사전승인|증빙|가산세|경유|수령|고지서|체납|사본|우대|전형|구비서류|허위|납부|감면|동파|서행|가결|익일|익월|소명|신속히|자제|이용에\s*참고|전입|적용대상|유예|제출처|상환|출품|우회|행정구역|전년|제출분|해당자|취약계층|서류상|분기별|경과조치|보유|지급대상|해촉|채무불이행|징수|주민등록상|(?<![가-힣])(?:위임받는\s*사람|위임하는\s*사람|본인\s*명의|기명\s*등록|통장\s*사본|기관\s*추천)')
def harder(t):
    s=unquoted(t)
    import reader_language as lang
    specific=lang.difficult(s,list(lang.EASY))
    other=[k for k in re.findall(STYLE,s) if not lang.explained(k,s) and not any(compact(k) in compact(v) for v in specific)]
    return list(dict.fromkeys(specific+other or (['열거'] if s.count('·')>=2 else [])))[:5]

def check_aids(hints,units,keys,numbers=None,existing=()):
    """All supplemental routes share the same sense gate. No example
    supersedes an already chosen in-sentence action hint."""
    covered=defaultdict(set)
    lookup={numbers[k] if numbers else k:k for k in keys}
    for loc,t,*_ in existing:
        for label in loc:covered[label].add(compact(t))
    for section in ('풀이','표현 예시','풀어쓸 말'):
        kept=[]
        for labels,term,*tail in hints.get(section,[]):
            key=compact(term)
            if key in SIMPLE:continue
            loc=[]
            for label in labels:
                if label not in lookup or covered_here(key,covered[label],units[lookup[label]]['text']):continue
                txt=units[lookup[label]]['text']
                if not applicable(term,txt,tail[0]if tail else ''):continue
                if key in bank():
                    # The pinned examples may use a different sense, a
                    # generic noun, or a tense unsuitable for the sentence.
                    hit=next((h for t,h in scan(txt) if compact(t)==key),None)
                    if not hit:continue
                    if section=='표현 예시' and key=='선발인원':continue
                loc.append(label);covered[label].add(key)
            if loc:kept.append((loc,term,*tail))
        if kept:hints[section]=kept
        elif section in hints:del hints[section]

def interleaved(term,text):
    # A very short isolated cell is sometimes pasted into the middle of
    # another column's condition. Descriptions must not imply the nested
    # noun has anything to do with that condition.
    lines=text.splitlines()
    if len(lines)<3 or '            ' not in text:return False
    k=compact(term)
    return any(len(line)-len(line.lstrip())>=18 and compact(line)==k and
               re.search('[가-힣]$',lines[j-1].strip()) and re.match('[가-힣]',lines[j+1].strip())
               for j,line in enumerate(lines) if 0<j<len(lines)-1)
def applicable(term,text,hint=''):
    """Test again after segmentation. A larger parent paragraph matching
    a word is not proof that every address inside it has that meaning.
    """
    k=compact(term)
    if not k or k in SIMPLE or interleaved(term,text):return False
    if k in bank():return any(compact(t)==k and (not hint or tip==hint) for t,tip in scan(text))
    if len(k)<2 or not sense_allowed(term,lexical_text(text),hint):return False
    s=unquoted(lexical_text(text))
    if not s:return False
    aliases=[x.strip() for x in re.split('[,，]',term) if len(compact(x))>=2]
    if matches_term(s,aliases):return True
    # Inflected printed forms are allowed only with an intact noun stem.
    if k.endswith('하다') and len(k)>3:
        stem=k[:-2]
        return bool(matches_term(s,[stem]) or re.search(r'(?<![가-힣])'+re.escape(stem)+r'(?:받|되|됐|해|하|했|한|할|합)',s))
    return False

def addressed(rows,labels,low=()):
    items=defaultdict(set);cached={};used=defaultdict(set)
    for x in sorted(rows,key=lambda x:(priority(x['term']),-len(compact(x['term'])))):
        key=compact(x['term'])
        for i in x.get('ids',[]):
            if i not in labels or i in low or key in SIMPLE or covered_here(key,used[i],labels[i]):continue
            s=labels[i]
            if interleaved(x['term'],s):continue
            if key in bank():
                if i not in cached:cached[i]={compact(t):h for t,h in scan(s)}
                ok=cached[i].get(key)==x.get('tone')
            else:ok=applicable(x['term'],s,x.get('tone',''))
            if not ok:continue
            used[i].add(key)
            items[x['term'],x['tone']].add(i)
    # Retain an assignment per occurrence; no neighbouring-source examples.
    # Leave room for distinct terms when a document spans multiple steps.
    # Bound this by actual text size. Never drop the first 32 verified
    # entries. Filling a shorter list with generic words is not a goal.
    group=[dict(ids=sorted(v),term=t,tone=h)for (t,h),v in items.items()]
    limit=32
    if len(group)>limit:
        chars=sum(len(z['tone'])+len(z['term'])+len(z['ids'])*4 for z in group[:limit])
        for extra in group[limit:40]:
            chars+=len(extra['tone'])+len(extra['term'])+len(extra['ids'])*4
            if chars>2200:break
            limit+=1
    return group[:limit]

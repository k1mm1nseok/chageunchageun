"""Source-linked Korean editorial help, separate from eligibility evidence."""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import hashlib
import re
from term_matching import matches_term

DIR=Path(__file__).parent
TERMS=DIR/'supplemental_terms.txt'
PAIRS=DIR/'phrase_pairs.txt'
DIGEST=hashlib.sha256(TERMS.read_bytes()+b'\0'+PAIRS.read_bytes()).hexdigest()
QUOTE=re.compile(r'http[s]?://|[\[\]“”「」『』<>\x22\x27‘’]|(?:버튼|메뉴|클릭|누르세요)')
PROTECTED=re.compile(r'https?://\S+|www\.\S+|\[[^\]\n]*\]|<[^>\n]*>|“[^”\n]*”|‘[^’\n]*’|「[^」\n]*」|『[^』\n]*』|\x22[^\x22\n]*\x22|\x27[^\x27\n]*\x27')
def unquoted(text):
    # An unrelated hyperlink or law title must not remove an entire paragraph.
    masked=PROTECTED.sub(' ※ ',text)
    return '\n'.join(line for line in masked.splitlines() if not QUOTE.search(line))

def compact(s):return ''.join(s.split())

def records(path):
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.strip(): yield line.split('|')

def extras():
    result={}
    for term,easy,*conditions in records(TERMS):
        yes,no=(conditions+['',''])[:2]
        if term in result or len(conditions)>2 or not re.fullmatch('[가-힣 ]{2,65}',easy):
            raise ValueError(term)
        result[term]=(easy,yes.replace('/','|'),no.replace('/','|'))
    return result

# Match the whole expression, not arbitrary substrings in a longer noun.
@lru_cache(maxsize=200)
def expression(term):
    pattern=r'\s*'.join(re.escape(ch) for ch in compact(term))
    suffix=r'(?:은|는|이|가|을|를|로|으로|의|에|에는|와|과|도|만|및|입니다|인|나|이나|까지|부터|시에|시|으로만|하세요|해야|하여야|하고|하면|하는|한|할|하지|하고|합니다|된다|해요|했습니다|하여|함)?'
    if term.endswith(('합니다','습니다','경우','때','하며','음','않고','시까지','에 한함','아니라','않으니','불가','불가능','시','필요 없음')):
        suffix=''
    return re.compile(r'(?<!\w)'+pattern+suffix+r'(?!\w)')

class Examples:
    def __init__(self,db):
        self.support={}
        self.groups=defaultdict(list)
        for n,term,easy in records(PAIRS):
            row=db.execute("select evidence from cases where kind='조건' and item=?",(int(n),)).fetchone()
            if not row or compact(term) not in compact(row[0]) or term in self.support or not re.fullmatch('[가-힣 ]{2,65}',easy):
                raise ValueError(term)
            self.support[term]=int(n)
            self.groups[compact(term)[:2]].append((term,easy))

    def find(self,text):
        if QUOTE.search(text) or 'www.' in text:text=unquoted(text)
        s=compact(text)
        pool=[]
        for k in {s[i:i+2] for i in range(len(s)-1)}:
            for term,easy in self.groups.get(k,()):
                if compact(term) in s and (hit:=expression(term).search(text)):
                    pool.append((hit.start(),hit.end(),term,easy))
        found=[]
        for start,end,term,easy in sorted(pool,key=lambda v:(v[0],-v[1],v[2])):
            if found and found[-1][0]>start:continue
            found.append((end,term,easy))
        return [(term,easy) for _,term,easy in found]

    def hints(self,units,keys,numbers,known):
        # Allocate the first example per unit before second examples.
        ranked=defaultdict(list)
        for key in keys:
            unit=units.get(key,{})
            if unit.get('source_quality') or unit.get('kind')=='section_heading':continue
            label=numbers[key] if numbers is not None else key
            hits=self.find(unit.get('text',''))
            for rank,(term,easy) in enumerate(sorted(hits,key=lambda v:-len(v[0]))[:3]):
                if (label,compact(term)) not in known:
                    ranked[(term,easy)].append((rank,label))
        chosen=sorted(ranked,key=lambda pair:(min(x[0] for x in ranked[pair]),-len(pair[0])))[:8]
        return [([label for _,label in ranked[t,e]],t,e) for t,e in chosen]

# Only self-contained noun glosses qualify for display. A phrase such as
# "내지 않아도 돼요" is never displayed as a definition or a new instruction.
NOUN_NOTES=set('위임장 재직증명서 통장사본 자부담금 증빙자료 필수서류 기수혜자 부정수급 자격요건 누리집 유의사항 서류심사 방문접수 미납내역 구비서류'.split())

def add_notes(clause,source,references,lib):
    if not lib or not source or clause.get('state')!='generated' or clause.get('review_failure'):return
    notes=clause['reading_notes']
    if len(notes)>=3 or QUOTE.search(clause['text']):return
    seen={compact(n['term']) for n in notes}
    for ref in references:
        if ref.get('role')=='keep_original_name':
            seen.update(compact(t) for t in [ref.get('term',''),*(ref.get('aliases') or [])] if t)
    text=clause['text']
    candidates=[(t,e,'review-term/'+str(n)) for t,e,n in lib.terms_for(source) if e and t in lib.extra]
    candidates.extend((t,e,'review-phrase/'+str(lib.examples.support[t])) for t,e in lib.examples.find(source) if compact(t) in NOUN_NOTES)
    for term,easy,rid in sorted(candidates,key=lambda r:-len(r[0])):
        if compact(term) in seen or not matches_term(text,[term]):continue
        if any(compact(term) in name or name in compact(term) for name in seen if len(name)>1):continue
        if easy in text or re.search(expression(term).pattern+r'\s*(?:즉|[(（:]|이?란|[^.]{0,35}(?:뜻이에요|뜻합니다|말해요|말합니다))',text):continue
        notes.append(dict(term=term,explanation=easy,origin='retrieved_glossary',reference_id=rid,
                          sources=clause.get('direct_sources') or clause['sources']))
        seen.add(compact(term))
        if len(notes)>=3:break

# Advice only for rows already undergoing an evidence review. Reading difficulty
# alone must never turn a supported condition into a missing explanation.
def editorial_checks(text,source):
    if QUOTE.search(text):return []
    checks=[]
    if any(len(s.strip())>58 for s in re.split(r'[!?\n]|(?<=[다요음함])\.(?=\s|$)',text)):
        checks.append('대상과 조건을 먼저 밝히고 다음 문장에 할 일을 쓴다. 예외가 어디에 붙는지 남긴다.')
    if re.search(r'(?<!\w)(?:미제출|미충족|지참|자격상실|구비서류|해당자에\s*한함|불이행|기수혜자|소명|증빙|미납|준수|기재|재교부|일괄\s*지급)|(?:하여야|에\s*의거|여부를\s*확인|에\s*한하여|에\s*갈음|에\s*해당하는\s*자\b)',text):
        checks.append('어려운 명사나 행정 표현을 누가 무엇을 해야 하는지 알 수 있게 동사로 풀어 쓴다.')
    if re.search(r'또는|혹은|중\s*(?:어느\s*)?하나',source) and re.search(r'모두|및|동시에|다만|제외|예외',source):
        checks.append('모두 필요한 조건과 선택할 수 있는 조건을 따로 설명한다. 예외를 다른 대상에 붙이지 않는다.')
    if re.search(r'(?<=\.)\s*(?:다만|단,)|(?:은|는)\s*제외',source) and not re.search(r'다만|하지만|제외|대신|예외|경우에는',text):
        checks.append('예외를 적용할 대상과 면제하거나 제외하는 일을 명확히 쓴다.')
    sentences=[compact(s) for s in re.split(r'[!?\n]|(?<=[다요음함])\.(?=\s|$)',text) if s.strip()]
    if len(set(sentences))<len(sentences):
        checks.append('똑같은 문장이 반복된다. 대상과 적용 범위가 같을 때만 한 번 쓴다.')
    return checks[:2]

# Complete sentence patterns only. The reader must check the candidate against
# the same IDs, numbers, subjects, and logic after this pass.
DOC=r'(?:주민등록등본|주민등록초본|재직증명서|소득금액증명서|가족관계증명서|신청서|동의서|위임장|증빙서류|구비서류|신분증|신분증 사본|통장 사본|서류)'
WHEN=r'(?:(?:\d{4}년 )?\d{1,2}월 \d{1,2}일(?: \d{1,2}시(?: \d{1,2}분)?)?까지|기한 내에?)'
WHO=r'(?:신청자|신청인|대리인|참여자|대상자|선정자|보호자|수급자|계약자|지원자|응시자|이용자|본인)'
SEND=re.compile(rf'(?:(?P<who>{WHO}[은는]) )?(?P<doc>{DOC}(?: 또는 {DOC})?[을를]) (?:(?P<when>{WHEN}) )?(?P<act>제출|지참)(?P<end>하여야 합니다|해야 합니다|해야 해요|할 수 있습니다|하지 않아도 됩니다|할 필요가 없습니다|하세요)\.?')
DUAL=re.compile(rf'(?P<subject>{WHO}[은는]) (?P<one>{DOC})[을를] (?P<verb>지참|작성)하고 (?P<two>{DOC})[을를] 제출(?:하여야 합니다|해야 합니다|해야 해요)\.?')
EXEMPT=re.compile(rf'(?P<group>{WHO})(?:의 경우|은|는) (?P<doc>{DOC}) 제출이 면제(?:됩니다|돼요)\.?')
QUALIFY=re.compile(r'(?P<what>소득|재산|나이|연령|거주|자격) ?(?:기준|요건|조건)을 (?:충족하는|만족하는) (?:자|사람)(?P<only>만|은|는) 신청(?P<mode>할 수 있습니다|할 수 있어요|이 가능합니다| 가능합니다)\.?')
REGISTERED=re.compile(r'(?P<day>신청일|공고일|모집 공고일|접수일) (?:기준|현재) 주민등록(?:상|표상) 주소지가 (?P<place>[가-힣]{2,10}(?:특별자치도|시|군|구|도))인 (?:자|사람)(?P<only>만|은|는) 신청(?:할 수 있습니다|할 수 있어요|이 가능합니다| 가능합니다)\.?')
EITHER=re.compile(r'(?P<scope>아래|다음|위) (?:요건|조건) 중 (?:어느 )?하나(?: 이상)?에 해당하는 (?:자|사람)(?P<only>만|은|는) 신청(?:할 수 있습니다|할 수 있어요|이 가능합니다| 가능합니다)\.?')
def object_form(s):
    return s+('을' if (ord(s[-1])-0xac00)%28 else '를')
def as_sentence(text,source):
    if QUOTE.search(source) or QUOTE.search(text) or '\n' in source:return text
    # Do not use a neighbouring table, a second sentence or an expanded draft.
    if compact(text).rstrip('.')!=compact(source).rstrip('.'):return text
    body=' '.join(source.split())
    for pattern in (QUALIFY,REGISTERED,EITHER):
        m=pattern.fullmatch(body)
        if not m:continue
        end='사람만' if m['only']=='만' else '사람은'
        if pattern==QUALIFY:
            name='나이' if m['what']=='연령' else m['what']
            return f'{name} 기준에 맞는 {end} 신청할 수 있어요.'
        if pattern==REGISTERED:
            day={'신청일':'신청하는 날','공고일':'공고를 낸 날','모집 공고일':'모집 공고를 낸 날','접수일':'접수한 날'}[m['day']]
            return f"{day}을 기준으로 주민등록에 적힌 주소가 {m['place']}인 {end} 신청할 수 있어요."
        return f"{m['scope']} 조건 중 하나 이상에 해당하는 {end} 신청할 수 있어요."
    m=DUAL.fullmatch(body)
    if m:
        verb='가져가야' if m['verb']=='지참' else '작성해야'
        return f"{m['subject']} {object_form(m['one'])} {verb} 해요. 또 {object_form(m['two'])} 내야 해요."
    m=EXEMPT.fullmatch(body)
    if m:
        topic='은' if (ord(m['group'][-1])-0xac00)%28 else '는'
        return f"{m['group']}{topic} {object_form(m['doc'])} 내지 않아도 돼요."
    m=SEND.fullmatch(body)
    if m:
        when=m['when'] or ''
        if when.startswith('기한 내'):when='정해진 때까지'
        give=m['act']=='제출'
        doc=m['doc']
        # Preserve alternatives and all official document names.
        if doc=='구비서류를':doc='준비할 서류를'
        if doc=='증빙서류를':doc='사실을 증명하는 서류를'
        ending=m['end']
        if ending=='할 수 있습니다':verb='낼 수 있어요' if give else '가져갈 수 있어요'
        elif ending in ('하지 않아도 됩니다','할 필요가 없습니다'):verb='내지 않아도 돼요' if give else '가져가지 않아도 돼요'
        elif ending=='하세요':verb='내세요' if give else '가져가세요'
        else:verb='내야 해요' if give else '가져가야 해요'
        return ' '.join(part for part in [m['who'],when,doc,verb+'.'] if part)
    return text

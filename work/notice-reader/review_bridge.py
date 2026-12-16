"""Local secondary lookup. Never copy another notice, its decisions or its numbers."""
import hashlib
import expression_bank
import role_hints
import pair_lookup
import logging
import os
import re
import sqlite3
from collections import defaultdict, Counter
from contextlib import closing
from functools import lru_cache
from pathlib import Path
from term_matching import local_match, lexical_text

INDEX=Path(__file__).resolve().parents[2]/'outputs/dev-search/index.sqlite'
# Only use the inspected snapshot. A changed developer DB requires a new review.
SNAPSHOT='532c6ebfa21815f45012a04055e69395656f7ed94d1926c6f23ce9e5f0992eb2'
INSTRUCTION=("""
review_aids는 해당 원문 번호에서만 쓰는 편집 참고다. 사실의 근거로 쓰거나 안내에 점검 지시를 출력하지 않는다.
풀이가 문맥에 맞을 때만 참고한다. 풀어쓸 말은 원문으로 뜻을 확인할 수 있을 때만 쉽게 설명한다.
표현 예시는 각 번호의 낯선 표현을 어떻게 풀어 쓸지 보여 준다. 예시를 그대로 붙여 넣거나 다른 원문 번호로 옮기지 않는다. 원문에서 부정, 의무, 가능성, 시점, 예외를 그대로 살려 문장 전체를 다시 쓴다.
점검 항목은 원문에 실제로 적힌 관계만 살피고 없는 제도, 대상, 기한, 예외를 만들지 않는다.""")
# All checks are generic, independently worded instructions. A cue must occur in
# this unit AND a textually similar reviewed passage. No foreign prose leaves here.
RULES=[
 (r'또는|혹은|거나|중(?:어느)?하나|택1','함께 필요한 조건과 하나만 맞아도 되는 조건을 구별한다.'),
 (r'예산(?:이)?(?:소진|범위)|접수순|선착순','접수 순서나 예산 제한이 있으면 신청만으로 지급을 약속하지 않는다.'),
 (r'면제|생략|갈음|제출할필요가없','면제하거나 생략할 수 있는 범위와 남은 의무를 나눈다.'),
 (r'제외|예외|에한함|에한하여|에한해|해당자만','특정 요건의 예외인지 대상 자체의 제외인지 구별한다.'),
 (r'주민등록|거주지|소재지|주소지|주사업장','주소 기준이 있으면 누구의 주소인지 확인한다.'),
 (r'중복|중도해지','중복이나 중도해지 관련 조건이 적용되는 범위를 확인한다.'),
 (r'소멸|상실|무효|박탈','무엇이 어떤 시점에 효력을 잃는지 밝힌다.'),
 (r'환불|취소불가|취소되지','취소 가능 여부와 돈을 돌려받을 수 있는지를 혼동하지 않는다.'),
 (r'각각|합산','기준을 각각 적용하는지 합쳐서 적용하는지 구별한다.'),
 (r'\d+(?:세|원|만원|명|개월|일|년|%|회)?(?:미만|초과|이상|이하)','경계값을 포함하는지 확인한다.'),
 (r'(?:일|날|일자|시점)(?:로)?부터|기준일|마감일기준|일현재','기간을 세기 시작하는 날과 최종 기한을 각각 확인한다.'),
 (r'될수있|할수있|할수도|할수없','가능성이나 금지를 확정 사실로 바꾸지 않는다.'),
 (r'신청일|계약일|공고일|선정일|접수일|지급일','자격을 확인하는 시점과 절차를 진행하는 시점을 섞지 않는다.'),
 (r'필수|의무|반드시|하여야|해야한|해야합','누가 무엇을 꼭 해야 하는지 밝힌다.'),
 (r'우선순위|우선선정|우선지원|차순위|순위|가점','우선순위와 필수 자격을 구별한다.'),
 (r'한도|이내|최대|범위내','한도나 최대치를 실제 확정된 값으로 쓰지 않는다.'),
 (r'제한하지|불가(?!피|결|항력|분)|금지|제한기업|불인정','제한하는 행위와 제한하지 않는 행위를 구별한다.'),
 (r'해당하는|대상자|수급자|신청자|가구원|세대원','누구에게 적용되는 조건인지 원문과 대조한다.'),
 (r'구비서류|증빙서류|필요서류|제출서류','각 서류를 누가 내야 하는지 확인한다.'),
 (r'^(?=.*(?:경과|이전|직전))(?=.*(?:개월|년))(?=.*기간)','전체 확인 기간과 그 안에서 채워야 하는 기간을 나눈다.'),
 (r'(?:전년도|이전|기존).*(?:이용자|수혜|참여자|선정자)','이전에 참여한 사람에 대한 규정의 부정 표현을 살핀다.'),
 (r'특례기간|특례적용|종료후','특례가 적용되는 기간과 그 전후의 기준을 구별한다.'),
 (r'가점|우선선발|우대형|상품별|유형별','한 유형에만 해당하는 내용을 전체에 적용하지 않는다.'),
 (r'발급은가능|발급불가|발급가능|가능한서류','발급 방법과 발급 대상 서류의 범위를 구별한다.'),
 (r'중지|중단|정지|취소|철회','변경되는 상태와 변경되지 않는 상태를 따로 확인한다.'),
 (r'^(?=.*(?:이상|이하))(?=.*(?:미만|초과))','여러 기준의 포함 여부를 각각 해당 항목에 연결한다.'),
 (r'^(?=.*(?:일로부터|날부터))(?=.*(?:일로부터|날부터).+(?:일로부터|날부터))','서로 다른 날부터 세는 기간이 함께 적용되는지 확인한다.'),
]
PATTERNS=[re.compile(p) for p,_ in RULES]

# Selected general glosses in the pinned snapshot. Context-specific examples,
# contact details, full sentences from notices and notes are never glosses.
GENERAL=set("""지방세 수수료 법령 국세 인건비 지방비 구청장 부담금 임차료 소득공제 날인 도지사 휴직 직인
취득세 소송 거소 의결 원천징수 만료 납세자 다세대주택 상환조건 선거일 세액 과반수 관행 내규
산업재해예방 매칭펀드 선거인 급량비 한정승인 지방정부 세액공제 특별회계 철회 국외여비 차입금
기각 목적세 법익 보통세 사임 진정서 임기 개정안 연임 선거인명부 본예산 부과징수 납세고지서
명예훼손 선거권 서면보고 세액감면 주요골자 무기명투표 분리과세 가부동수 결산상잉여금 광역행정
광역행정기능 교통망 구두답변 국정조사 궐위 담세능력 답변기간 답변기한 도시개발기금 동시상정
로지스틱스 문헌정보 물품재물조사 발안권 법률체계 법정기간 법정대리 보충답변 불평등선거
불확정기한 비례세율 비밀선거 성문법 소급효 실비변상 실효세율 예산총계주의원칙 잔임기간
재판청구권 재회부 정지조건 조건부승인 지체상금""".split())
GENERAL.update(['기간의 기산일','납세의무의 소멸','의안의 회부','법률안의 이송'])
CONTEXT={
 '공포':('법률|조례|규칙|시행령','불안|두려|영화|공포증'),
 '경비':('출장|소요|지출|예산|집행|정산','경비원|경비실|경비업|경비인력|경비근무|경비용역|경비초소'),
 '위임':('권한|대리인|위임장|사무',''),
 '조문':('조례|법률|법령|조항','장례|부고|빈소'),
 '이의':('결정|처분|통지|결과|심사',''),
 '상정':('의회|안건|회의',''),
 '전보':('인사발령|근무지|공무원|직급',''),
 '제정':('법령|법률|조례|규정|시행령',''),
 '의장':('의회|본회의|총회',''),
 '심사기간':('신청|심사결과',''),
 '제척':('위원|심사|의결','제척기간|제척사유가없'),
 '심사':('서류|신청|대상|선정|자격|심사결과',''),
 '대리':('본인|위임|신청|수령','직급|대리점|대리운전'),
 '기한':('제출기한|서류제출|신청서제출','납부|상환|사용|유효|환급'),
}
STOP={'합니다','됩니다','습니다','입니다','대상자','신청자','경우에','있습니','대하여','하거나','하여야','해야합','해당하','지원대','원대상','신청시','경우는'}
def norm(s):return ''.join(s.split())
def grams(s):
    return {w[i:i+3] for w in re.findall('[가-힣]{3,}',s) for i in range(len(w)-2)}-STOP
def cues(s):
    found={i for i,p in enumerate(PATTERNS) if p.search(norm(s))}
    # Do not join the end of a conditional or a document name to the
    # following word, as in 이라면 제한 or 서면 제출.
    if 2 in found and not re.search(r'생략|갈음|제출할\s*필요가\s*없|면제(?!출|한(?:없이|이|을|은)|작|시|공|도)',s):
        found.remove(2)
    if 4 in found and not re.search(r'주민등록(?!표|등본|초본|증)|거주지|소재지|주소지|주사업장',norm(s)):
        found.remove(4)
    return found

class Library:
    def __init__(self,db):
        self.extra=expression_bank.extras()
        self.examples=expression_bank.Examples(db)
        self.context=dict(CONTEXT)
        self.words=defaultdict(list)
        self.by_gram=defaultdict(list)
        self.patterns={}
        counts=Counter()
        for n,t,draft in db.execute("select item,term,draft from cases where kind='용어'"):
            counts['terms']+=1
            key=norm(t)
            if not re.fullmatch('[가-힣]{2,24}',key):continue
            simple=draft if t in GENERAL or t in CONTEXT else ''
            if simple and re.search(r'[^가-힣 .,()]',simple):simple=''
            if t in self.extra:
                if simple:raise ValueError('duplicate reviewed term')
                simple,yes,no=self.extra[t]
                if yes or no:self.context[t]=(yes or '.',no)
                counts['supplemental_glosses']+=1
            if simple:counts['glosses']+=1
            # Unverified terms can only be requests to explain a literal
            # expression in the current source. Avoid everyday short words.
            if simple or (len(key)>=4 and not draft):
                self.words[key[:2]].append((key,t,simple,n))
                counts['lookup_terms']+=1
        if counts['supplemental_glosses']!=len(self.extra):raise ValueError('unlinked term')
        counts['phrase_pairs']=len(self.examples.support)
        for n,ev in db.execute("select item,evidence from cases where kind='조건'"):
            counts['spans']+=1
            signals=cues(ev)
            if not signals:continue
            keys=grams(norm(ev))
            if len(keys)<2:continue
            self.patterns[n]=signals
            for key in keys:self.by_gram[key].append(n)
        # Only count records with enough distinctive phrases to retrieve.
        usable=Counter(n for ids in self.by_gram.values() if len(ids)<=450 for n in ids)
        self.patterns={n:s for n,s in self.patterns.items() if usable[n]>=2}
        self.by_gram={k:tuple(n for n in ids if n in self.patterns)
                      for k,ids in self.by_gram.items() if len(ids)<=450}
        counts['lookup_spans']=len(self.patterns)
        self.counts=dict(counts)

    def terms_for(self,text):
        compact=norm(text)
        terms=[]
        safe_text=expression_bank.unquoted(text) if expression_bank.QUOTE.search(text) else text
        for prefix in sorted({compact[i:i+2] for i in range(len(compact)-1)}):
            for key,term,easy,n in self.words.get(prefix,()):
                local=safe_text if term in self.extra else text
                if key not in compact or not local_match({'term':term},local):continue
                if term in self.context:
                    yes,no=self.context[term]
                    parts=[norm(p) for p in re.split(r'[。!?;\n]|\.(?!\d)',local) if key in norm(p)]
                    if not parts or not all(re.search(yes,p) and not(no and re.search(no,p)) for p in parts):continue
                terms.append((term,easy,n))
        return terms

    def find(self,text):
        terms=self.terms_for(text)
        compact=norm(text)
        signals=cues(text)
        support={}
        if signals:
            overlaps=Counter()
            for gram in grams(compact):
                overlaps.update(self.by_gram.get(gram,()))
            for item,count in sorted(overlaps.items(),key=lambda x:(-x[1],x[0])):
                if count<2:break
                for i in sorted(signals & self.patterns[item]):
                    support.setdefault(i,item)
                if len(support)==len(signals):break
        return terms,support


@lru_cache(maxsize=1)
def load():
    if os.getenv('NOTICE_REVIEW_INDEX','1')=='0':return None
    try:
        with INDEX.open('rb') as stream:
            h=hashlib.sha256()
            for part in iter(lambda:stream.read(1024*1024),b''):h.update(part)
            digest=h.hexdigest()
        if digest!=SNAPSHOT:raise ValueError('unexpected snapshot')
        with closing(sqlite3.connect(INDEX.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
            db.execute('pragma query_only=on')
            lib=Library(db)
        if lib.counts['terms']!=1999 or lib.counts['spans']!=11965:raise ValueError('incomplete snapshot')
        return lib
    except (OSError,sqlite3.Error,ValueError,TypeError) as e:
        logging.warning('검수 검색 DB를 사용할 수 없어 기존 RAG만 사용합니다 (%s)',type(e).__name__)
        return None


def status():
    lib=load()
    return dict(enabled=bool(lib),wording_version=expression_bank.DIGEST if lib else '',version=SNAPSHOT if lib else '',counts=lib.counts if lib else {})


def retrieve(units,keys,refs=(),hints=()):
    """Return scoped candidates with local provenance. Never store user text in caches."""
    lib=load()
    if not lib:return {}
    covered=defaultdict(set)
    by_source=defaultdict(list)
    for key in keys:
        if key in units:by_source[units[key].get('source')].append(key)
    for ref in refs:
        places=ref.get('eligible_units') or [k for src in ref.get('eligible_source_ids',[]) for k in by_source.get(src,())]
        names={norm(t) for t in (ref.get('term'),ref.get('original_example'),*(ref.get('aliases') or [])) if t}
        for k in places:covered[k].update(names)
    for loc,term,_ in hints:
        for key in loc:covered[key].add(norm(term))
    result={}
    memo={}
    for key in keys:
        if key not in units:continue
        unit=units[key]
        if unit.get('source_quality') or unit.get('kind')=='section_heading':continue
        text=lexical_text(unit['text'])
        if text not in memo:memo[text]=lib.find(text)
        terms,checks=memo[text]
        terms=[t for t in terms if norm(t[0]) not in covered[key]]
        if terms or checks:result[key]=(terms,checks)
    return result


def aids(found,keys,numbers=None):
    """Only safe term hints and fixed checks; never expose supporting IDs or text."""
    labels=defaultdict(list)
    for k in keys:
        if k not in found:continue
        terms,checks=found[k]
        label=numbers[k] if numbers is not None else k
        for term,gloss,_ in sorted(terms,key=lambda t:(not t[1],-len(t[0])))[:4]:
            labels[('풀이' if gloss else '풀어쓸 말',term,gloss)].append(label)
        for i in sorted(checks,reverse=True)[:4]:
            labels[('점검',RULES[i][1],'')].append(label)
    output={}
    for kind,limit in [('풀이',12),('풀어쓸 말',8),('점검',10)]:
        rows=[([*dict.fromkeys(ids)],term,*([gloss] if gloss else []))
              for (category,term,gloss),ids in labels.items() if category==kind]
        if rows:output[kind]=rows[:limit]
    return output


def attach(body,found,keys,numbers=None,units=None,*,role_plan=None,pair_plan=None):
    hints=aids(found,keys,numbers)
    lib=load()
    if lib and units:
        known={(label,norm(term)) for labels,term,*_ in list(body.get('hints',[]))+hints.get('풀이',[]) for label in labels}
        for ref in body.get('wording_references',[]):
            names=[ref.get('term') or ref.get('original_example') or '',*(ref.get('aliases') or [])]
            known.update((k,norm(t)) for k in ref.get('eligible_units',[]) for t in names)
        pairs=lib.examples.hints(units,keys,numbers,known)
        # If the same exact example is also an approved action hint, place
        # it once with the verified examples. Keep every other location.
        if body.get('hints') and len(pairs)<8:
            direct=[]
            for loc,name,tone in body['hints']:
                if name not in lib.examples.support or len(pairs)>=8:
                    direct.append((loc,name,tone))
                    continue
                from action_phrases import applicable
                allowed=set(loc)
                shared=[]
                for k in keys:
                    label=numbers[k] if numbers is not None else k
                    if label not in allowed:continue
                    unit=units[k];text=unit.get('text','')
                    if unit.get('source_quality') or unit.get('kind')=='section_heading':continue
                    if (name,tone) in lib.examples.find(text) and applicable(name,text,tone):shared.append(label)
                if shared:pairs.append((shared,name,tone))
                remain=[i for i in loc if i not in shared]
                if remain:direct.append((remain,name,tone))
            body['hints']=direct
        if pairs:hints['표현 예시']=pairs
    if role_plan and numbers:
        # Keep explanations scoped to the assigned source IDs. Use only vetted
        # editorial directions, never inferred facts or another service's data.
        tips=role_hints.aids(role_plan,keys,numbers)
        if tips:
            checks=hints.get('점검',[])
            covered={n for ids,guide in tips if guide==role_hints.GUIDES['순서'] for n in ids}
            kept=[]
            for ids,guide in checks:
                if guide=='우선순위와 필수 자격을 구별한다.':
                    ids=[n for n in ids if n not in covered]
                if ids:kept.append((ids,guide))
            hints['점검']=tips+kept
    if pair_plan:pair_lookup.attach(hints,body,keys,numbers,pair_plan)
    if units:
        from action_phrases import check_aids
        check_aids(hints,units,keys,numbers,body.get('hints',[]))
    if not hints:return ''
    body['review_aids']=hints
    return INSTRUCTION

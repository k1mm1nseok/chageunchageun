"""Conserve whether a consequence is required, possible or a recommendation.

Only edit a grammatical predicate with a single direction, an explicit
printed action and the corresponding cause. A sentence about another
penalty cannot set its modality. Never turn a possibility into certainty
by assuming a document genre. Ambiguous contrasts go to independent review.
"""
import re,event_agreement,applied_limits,predicate_join

def plain(s):return ''.join(s.split())
_ADVICE=r'(?:권장|권고|가능|예정|계획|검토|심사|여부|고려|가급적|원칙|재량|예상|하지않|아닐|하지못|협의|제외하고|제외하되|않음|예외|면제|하지아니|보류)'
_PROTECTED=re.compile(r'https?://|「|」|“|”|『|』|[<>]|(누르|클릭|버튼|메뉴|원문에.{0,10}적혀)')
_SOFT=re.compile('(?:수(?:도|는|가)?있|가능|예정|할지도|권고|권장|수도없)')
def segments(s):
    return [z for x in re.split(r'(?:[.!?。]\s+|\n(?=[ \t]*(?:[▪※◦○●□—–\-∨▶]|[0-9]+[.)]))|[;；])',s) if (z:=plain(x))]

# Positive matches refer to a predicate with a narrowly defined cause.
# The same action repeated in the other direction disables the rewrite.
_SOURCES=[
 ('reduction','감액',r'감액(?:하여|해|후)(?:지원금[을은]?|보조금[을은]?)?지급(?:함|합니다|한다|됨|됩니다|된다|[.。]|$)',r'이미|중복|지원받|지급받|받은|지원이력'),
 ('repay','환수',r'환수(?:조치)?(?:항목|대상|처리함|함|합니다|한다|됨|됩니다|된다|[.。]|$)',r'부정|거짓|위조|허위|표절|위반|중복|도용|속이'),
 ('remove','제적',r'제적(?:으로)?(?:처리)?(?:함|합니다|한다|됨|됩니다|된다|[.。]|$)',r'미납|미등록|미완납|납부하지|완납하지|납입하지'),
 ('payagain','다시납부|재납부',r'(?:다시납부|재납부)(?:하여야|해야)(?:하|함|합|할)',r'무효|잘못|과오납|부적법'),
 ('cutoff','조기마감',r'(?:신청|신청접수|접수)(?:를)?조기마감(?:함|합니다|한다|됨|됩니다|된다|[.。]|$)',r'예산|한도|예정보다|소진'),
 ('lose','제외[(]취소[)]|취소통보',r'(?:대상(?:자)?에서)?(?:제외[(]취소[)]|취소)통보(?:함|합니다|한다|됨|됩니다|된다|[.。]|$)',r'기한미준수|기한내미|기간미준수|기간내미|기한을지키지|기간을지키지')
]
_FRAMES=[(tag,re.compile(word),re.compile(op),re.compile(trigger)) for tag,word,op,trigger in _SOURCES]

def frames(src):
    by_clause=segments(src);out={}
    # A printed title can repeat an event. Strip only a standalone
    # nonmodal title that has a separate matching declarative clause.
    if '조기' in src and '\n' in src:
        heading=r'(?m)^[^\n]{0,65}조기[ \t]*마감[ \t]*안내[ \t]*$'
        h=re.search(heading,src)
        if h and not re.search(_ADVICE+'|시행시|할경우|여지가|연장|폐지|철회|변경|중단|재개|정정|취소|아닌|다른|시조기|시에는',plain(h[0])):
            tail=re.sub(heading,'',src,count=1)
            if len(re.findall('조기마감',plain(tail)))==1:by_clause=segments(tail)
    for tag,action,pred,trigger in _FRAMES:
        pool=[z for z in by_clause if action.search(z)]
        if len(pool)!=1 or re.search('하지않을수|경우에따라|사안에따라|가능성이|검토후|여부를|부득이한|다만|예외',pool[0]):continue
        s=pool[0]
        m=pred.search(s)
        if not m or len(action.findall(s))!=1 or not trigger.search(s[:m.start()]):continue
        # Scope exception words only to the outcome. A distinct
        # subsequent action can be optional or prohibited.
        if re.search(_ADVICE,rtrim(s[m.start():]))or re.search(r'할경우에만제외|하지않|불가|취소하지|제외하지|아닐|하지아니|면제|정당한사유|예외|않는경우제외',s[max(0,m.start()-14):m.start()]):continue
        after=re.split(r'^(?:며|고|니다[,.]|함[,.])|[,.]',s[m.end():m.end()+12],1)[0]
        if re.search('여부|예정|수(?:도|가)?있|가능|제외|검토|하지않|아니|수도|보류',after):continue
        out[tag]=s
    return out
def rtrim(s):
    return re.split(r'(?:[,.]|이므로|따라서|및)',s,1)[0]

_END=r'(?:할\s*)?수(?:도|가|는)?\s*있(어요|습니다|고|으며|어|으니)(?=[ .,…!?]|$)'
def finish(match,end):
    return dict(zip(['어요','습니다','고','으며','어','으니'],end))[match.groups()[-1]]
def form(t,pattern,verbal):
    def edit(m):
        return finish(m,verbal)
    return re.sub(pattern+_END,edit,t)
def rewrite(t,f):
    # Never change the force on both sides of a choice, an exception or
    # an instruction describing a form. Keep the agent and the time.
    if _PROTECTED.search(t)or re.search(r'일부만|하기도|아닐|라고 적|수 없|에 따라 달|할 수도 있고|예외|원칙|거나\s+.*수\s*있',t):return t
    z=plain(t)
    if not _SOFT.search(z):return t
    if 'reduction'in f and re.search('중복|지원받|지원을받|이미받|지급받',z):
        t=form(t,r'(?<=금이 )줄어들\s*',['줄어들어요','줄어듭니다','줄어들고','줄어들며','줄어들어','줄어드니'])
        t=form(t,r'감액될\s*',['줄어들어요','줄어듭니다','줄어들고','줄어들며','줄어들어','줄어드니'])
    if 'repay'in f and re.search('거짓|부정|허위|표절|도용|위반|위조|중복|속이',z)and re.search(r'(?:지급금|지원금|보조금|상금|시상금|돈|수당|장려금|학자금|급여)',z):
        if re.search('돌려(?:줘야|주어야)할수',z):
            t=form(t,r'돌려(?:줘야|주어야)\s*할\s*',['돌려줘야 해요','돌려줘야 합니다','돌려줘야 하고','돌려줘야 하며','돌려줘야 해서','돌려줘야 하니'])
        t=form(t,r'반환해야\s*할\s*',['돌려줘야 해요','돌려줘야 합니다','돌려줘야 하고','돌려줘야 하며','돌려줘야 해서','돌려줘야 하니'])
    if 'remove'in f and re.search('내지못|다내지|내지않|못내|미등록|미납|납부하지',z):
        t=form(t,r'(?<=자격을 )잃을\s*',['잃어요','잃습니다','잃고','잃으며','잃어','잃으니'])
        t=form(t,r'제적될\s*',['제적돼요','제적됩니다','제적되고','제적되며','제적돼','제적되니'])
    if 'payagain'in f and re.search('무효|잘못|효력|인정되지|문제가',z):
        t=form(t,r'다시\s*내야\s*할\s*',['다시 내야 해요','다시 내야 합니다','다시 내야 하고','다시 내야 하며','다시 내야 해서','다시 내야 하니'])
    if 'cutoff'in f and re.search('예산|소진|한도',z)and not re.search('(?:다면|되면|경우|갈리|여부|하면|되었을때|소진시|예상만)',z):
        t=form(t,r'(?:조기|일찍)\s*마감할\s*',['일찍 마감해요','일찍 마감합니다','일찍 마감하고','일찍 마감하며','일찍 마감해','일찍 마감하니'])
    if 'lose'in f and re.search('기한|기간|때까지|제때',z)and re.search('어기|미준수|지키지|놓치|넘기|늦|못하|않으면',z):
        t=form(t,r'(?<=지원이 )취소될\s*',['취소돼요','취소됩니다','취소되고','취소되며','취소돼','취소되니'])
    return t

def restore(src,t):
    """Only checked, explicit predicate replacements. Do not join new facts."""
    import claim_limits
    import formula_order
    t=formula_order.restore(src,t)
    t=predicate_join.restore(src,claim_limits.restore(src,t))
    t=applied_limits.repair(src,event_agreement.repair(src,printed_fields(src,t)))
    if not re.search(r'수(?:도|가|는)?\s*있',t)or not re.search(r'환수|조기\s*마감|감액|재납부|다시\s*납부|제적|취소',src):return t
    f=frames(src)
    if not f:return t
    if 'lose' in f and '제외(취소)통보' in f['lose'] and not _PROTECTED.search(t):
        # A parenthetical outcome, a single notified decision. Do not
        # collapse two separately offered alternatives or other actions.
        left=r'((?:기한|기간)을 (?:지키지 (?:못하|않으)면|넘기면|어기면|놓치면) (?:사업 )?지원 대상에서 )'
        right=r'제외되거나 선정이 취소될 수 있어요(?=[.]|$)'
        if ('지원대상에서제외(취소)통보' in f['lose'] and
            not re.search(r'원칙|수도|서로|사유|경우에|또는|예외|다만|면제|예정|권고|취소사유|출석',f['lose']) and
            not re.search('경우에 따라|예외|원칙|다만|때에 따라|일부만|예정',t) and t.count('제외되거나')==1):
            t=re.sub(left+right,r'\1제외된다는 안내를 받아요. 선정이 취소된다는 뜻이에요',t)
    return ''.join(rewrite(p,f) for p in re.split(r'(?<=[.!?])(?=\s+)',t))

def assess(t,src):
    """Return narrow editorial questions, never additions to the source."""
    s,z=plain(src),plain(t)
    import claim_limits
    import formula_order
    hints=formula_order.issues(src,t)+claim_limits.hints(src,t)+event_agreement.advice(src,t)+applied_limits.advice(src,t)+predicate_join.advice(src,t)
    # A quantity per installment is not a frequency of installments.
    if (re.search(r'매월|매달|달마다|한달에한번|월마다|월별',z)and '원씩'in s and
        not re.search(r'매(개?월|달)|월(?:납|[액간금별])|개월(?:마다|에한번)|달마다|월마다|월\d|월1회|월한도|다달이',s)):
        hints.append('금액 뒤의 씩은 낼 때마다의 금액일 수 있다. 근거에 없는 주기는 쓰지 않는다.')
    for a,b in re.findall(r'([가-힣]{2,13}(?:서|증|표|원|장|금))\(([가-힣]{2,13}(?:서|증|표|원|장|금))\)',s):
        if re.search(re.escape(a)+r'(?:와|과|및)'+re.escape(b),z)and \
           not re.search(re.escape(a)+r'(?:와|과|및|,|·|ㆍ)'+re.escape(b),s):
            hints.append('괄호 표기를 두 가지 의무로 나누지 않는다. 원문 표기를 그대로 둔다.')
    if _SOFT.search(z) and re.search('환수|제적|감액|취소|미등록|무효|조기마감|도로지정|지원제외',s):
        if any(k in s for k in ('환수','제적','감액','재납부','취소','조기마감','다시납부')):
            if frames(src):hints.append('결과마다 원문에서 정한 조치와 할 수도 있는 조치를 나눠 확인한다. 조건과 적용 대상을 그대로 둔다.')
    return hints

def printed_fields(src,t):
    if _PROTECTED.search(t):return t
    # A borrowed name inside parentheses is not an additional filing
    # obligation. Preserve both names under the original punctuation.
    if '('in src or '（'in src:
        for x in re.finditer(r'(?<![가-힣])(?P<a>[가-힣]{2,12}(?:서|증|표|원|장|금))\s*[（(](?P<b>[가-힣]{2,12}(?:서|증|표|원|장|금))[）)]',src):
            a,b=x['a'],x['b']
            s=plain(src)
            if re.search(re.escape(a)+r'(?:와|과|및|,|·|ㆍ|하고|또는)'+re.escape(b),s):continue
            if a==b or s.count(b)!=1 or s.count(a)!=1:continue
            # Never combine two distinct decisions, two agents or two file counts.
            pattern=r'(?<![가-힣])'+a+r'(?:와|과| 및)\s+'+b+r'(은|는|이|가|을|를)(?=\s|[.,])'
            if not re.search(pattern,t)or re.search('둘|각각|모두|각 |서로|두 (?:개|부|종류)|다른',t):continue
            from ko_particles import particle
            t=re.sub(pattern,lambda m:a+'('+b+')'+particle(b,m[1]),t)
    if '원씩'in plain(src) and re.search('매월|매달|달마다|월마다',t):
        if re.search('매달|매월|월(납|별|간|액|당|마다|한도|분할|로|단위)|개월(에|마다)|월[0-9]|달마다|씩[0-9가-힣]+개월|월정|월급|[월달]에한번|월로|월세|월차',plain(src)):return t
        def single(m):
            amt=plain(m[1])
            return m[1] if plain(src).count(amt)==1 and re.search(r'(?<![\d.,])'+re.escape(amt),plain(src)) else m[0]
        t=re.sub(r'(?<![가-힣])(?:매월|매달|달마다|월마다)\s+(\d[\d,]*(?:\.\d+)?\s*(?:만|천|억)?\s*원씩)',single,t)
    return t

GUIDE="""
한 문장에 여러 결과가 있어도 각각 붙은 말대로 쓴다. 정해진 조치를 그럴 수도 있다고 약하게 쓰지 않는다. 반대로 가능성, 권고, 검토나 예정은 확정하지 않는다. 명칭 뒤 괄호를 별도의 준비물로 늘리지 않는다. 금액 뒤의 씩만으로 매달 등 주기를 만들지 않는다.
"""

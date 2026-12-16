"""Render the action behind a Korean status, preserving the governing verb.

This is a proposal, not an alternative trust path. A source cue in the same
reading, preserved form names, numbers, obligations and a second check of
the entire sentence are still required. Never send glossary definitions to
the UI. Do not fuse a condition in one sentence with another's outcome.
"""
import re, ko_particles
from plain_review import preserves
B=r'(?<![가-힣a-zA-Z0-9/ㆍ·‧])'
END=r'(?=[ .,!?]|$)'
_CTRL=re.compile(r'칸(?:에|이|은|을|에는)|(?:명칭|이름|항목|파일명|제목|명단|직책|직인|공식명|선택지|기재란|버튼|동의란|입력란|신청란|여부란|자격란|양식명|인증번호|경로|메뉴|기능명)|선택하|누르|눌러|라고 (?:표시|쓰|적)|여부\s*[:：]|[▫□☐◆▣▸>→/]|제\s*\d+\s*조|예를 들어|[①-⑳㉑-㉟]|에\s*(?:적어요|적으세요|적습니다|기재)|(?:이|은|을|를)\s*기입|^(?:예시|사례)')
_Q=re.compile(B+r'(?P<thing>신청\s*완료|접수\s*완료|등록\s*완료|제출\s*완료|결제\s*완료|납부\s*완료|발급\s*가능|신청\s*가능|참여\s*가능|수강\s*가능|지원\s*가능|접수\s*가능|이용\s*가능|참가\s*가능|신청\s*자격|지원\s*대상|신청\s*대상|지원금\s*지급|수당\s*지급|발급|선정|선발|폐강|감경|거주|참석|동의|구비|수강|가입|당첨|합격|탈락|승인|납부|제출|출석|이수|등록|재학|재직)\s*여부를\s+(?P<verb>(?:사전에 |먼저 |꼭 |다시 |직접 |반드시 |미리 |한 번 더 )?(?:확인|결정|조회|알려|안내|판단|확정|통보|검토|조사|점검))')
_DONE={'신청':'신청이','접수':'접수가','등록':'등록이','제출':'제출이','결제':'결제가','납부':'납부가'}
_CAN={'신청':'신청할','참가':'참가할','수강':'수업을 들을','참여':'참여할','발급':'발급할','이용':'이용할','접수':'접수할'}
_STATE={'지원대상':'지원을 받을 대상인지','신청대상':'신청할 대상인지','재학':'학교에 다니는지','재직':'직장에 다니는지',
        '동의':'동의하는지','신청자격':'신청할 자격이 있는지','승인':'승인됐는지','당첨':'당첨됐는지','선정':'선정됐는지',
        '선발':'뽑혔는지','합격':'합격했는지','탈락':'탈락했는지','폐강':'수업이 취소됐는지'}
_DECIDE={'감경':'내야 할 돈을 줄일지','지원금지급':'지원금을 줄지','수당지급':'수당을 줄지',
         '폐강':'수업을 취소할지'}
def question(s,env):
    def render(m):
        w=re.sub(r'\s','',m['thing'])
        if w not in env:return m[0]
        left=s[:m.start()]
        if re.search(r'(?:및|와|과|또는|이나|,|중복|본인|실제|아닌|의|별|인|기준|확인|남은|액수|상태|미성년자|국외|법인|졸업|서명|무단|미등록)\s*$',left):return m[0]
        if re.search(r'(입력|기재|표시|체크|명단|서명|작성|서류|증명서|허위|구비서류|확인서)',s[m.end():m.end()+7]):return m[0]
        verb=m['verb'];r=None
        if w.endswith('완료') and w[:-2]in _DONE:r=_DONE[w[:-2]]+' 끝났는지'
        elif w.endswith('가능') and w[:-2]in _CAN:
            if w in ('발급가능','접수가능'):return m[0]
            r=_CAN[w[:-2]]+' 수 있는지'
        elif re.search('결정|판단|검토|확정',verb):
            if w=='선정':return m[0] # yes/no is not a ranking
            if w=='감경' and not re.search('과태료|금액|벌금',env):return m[0]
            r=_DECIDE.get(w)
        elif w not in ('동의','폐강') or not re.search('사전|미리|계획|추후',left):
            r=_STATE.get(w)
        if r is None:return m[0]
        if r.startswith('학교에') and re.search(r'(학교|학과|대학|과정|학년|학기)(?:에서|의|에|에만)?\s*$',left):return m[0]
        if r.startswith('직장에') and re.search(r'(기업|업체|회사|기관|부서)(?:에서|의|에|에만)?\s*$',left):return m[0]
        if re.search(r'(받을|같은|또다른|된|이미|미리|다른|것의|받는|투자|함께하는|지원할|필요한|을|를|중인)\s*$',left):return m[0]
        return r+' '+verb
    return _Q.sub(render,s)
def run(s,env,terms):
    if not s or _CTRL.search(s) or len(s)>520 or not env:return s
    if re.search(r'[,ㆍ·/]\s*(?:미선정|제공기관|분할납부|개별통보|수강확정자|재등록|가산세)(?:\s|$)',s):return s
    old=s
    if re.search(r'[가-힣](?:의|세|료|금)\s+과세\s*대상|[가-힣](?:을|를) 위한 과세|해당 세금의',s):
        s=re.sub(B+r'((?:취득|재산|소득|양도소득|증여|상속|지방소득|부가가치|법인|주민|종합소득|종합부동산)세)\s+과세\s*대상\s*(?=물건[을이은에과]|면적[을이은에과]|주택[을이은에과]|토지[를가는에와]|소득[을이은에과])',r'\1를 매기는 ',s) if '과세대상'in terms else s
    s=question(s,env)
    if '수강확정자' in terms:
        s=ko_particles.noun(s,r'수강\s*확정자','수업을 듣기로 확정된 사람',False)
    if '동물등록' in terms and not re.search(r'등록번호|등록증|등록된|동물등록제|신고서|등록기관|등록비용|정보를 등록|등록을 하지 않은',s):
        s=re.sub(B+r'((?:반려동물|반려견|반려묘|고양이)(?:은|는|도)) 동물\s*등록을 (?=해|마|하|완료)',r'\1 동물과 주인의 정보를 알리는 동물등록을 ',s)
        s=re.sub(r'동물과 주인의 정보를 알리는 동물등록을 (해야|하면|해요)',r'동물과 주인의 정보를 등록\1',s)
    if '재등록'in terms and '신규'not in s:
        s=re.sub(B+r'재등록(?=하|해|할|했|한 )','다시 등록',s)
    if '위임받는사람'in terms:
        s=ko_particles.noun(s,r'위임받는 사람','대신 일을 맡는 사람',False)
    if '위임'in env and not re.search('위임장명|권한위임|직무위임|위임계약|위임명령',env):
        s=re.sub(B+r'위임받을 사람(?=의 (?:성명|연락처|정보|전화번호|주소)|에게 맡겨)','일을 대신할 사람',s)
    if '제공기관'in terms and re.search('서비스',env):
        s=re.sub(B+r'((?:[가-힣]+\s*)?서비스)\s*제공기관(은|이|을|에|에서|의|으로|과|에게|도|만)'+END,lambda m:m[1]+'를 제공하는 곳'+m[2],s)
        s=re.sub(B+r'제공기관 연락처','서비스를 제공하는 곳의 연락처',s)
    if '자격요건'in terms:
        s=re.sub(B+r'(신청|응시|참가|신고|등록|가입|지원|참여)\s+자격\s*요건을\s+(모두 |계속 )?충족(해야|하면|하는|하지|하거나|하도록|하고)'+END,
                 lambda m:m[1]+'에 필요한 조건을 '+(m[2]or'')+('갖춰야' if m[3]=='해야' else '갖추'+m[3][1:]),s)
        s=re.sub(B+r'(신청|응시|참가|신고|등록|가입|지원|참여)\s+자격\s*요건(을|이|은|에|만|도)'+END,r'\1에 필요한 조건\2',s)
    if '의무준수사항'in terms:
        if re.search(r'(지켜야 (?:할|하는)|반드시 지킬) 의무\s*준수\s*사항',s):
            s=re.sub(B+r'((?:반드시 |꼭 )?지켜야 (?:할|하는)|반드시 지킬) 의무\s*준수\s*사항(은|이|을|만|도|과)?'+END,lambda m:('' if m[1].startswith(('꼭','반드시')) else '반드시 ')+m[1]+' 내용'+(m[2]or''),s)
        else:s=ko_particles.noun(s,r'의무\s*준수\s*사항','반드시 지켜야 할 내용',False)
    if '미납'in terms and '미납액'in env:
        s=ko_particles.noun(s,r'미납액','아직 내지 않은 돈',False)
    if '분할납부'in terms and not re.search(r'신청서|고지서|분할납부제|분할납부액|나누어|나눠|여러 번',s):
        s=re.sub(B+r'분할\s*납부(해야|하면|하세요|해요|하고|한|하는|할|하거나|하지|해|했어요)'+END,lambda m:'나눠 '+{'해야':'내야','하면':'내면','하세요':'내세요','해요':'내요','하고':'내고','한':'낸','하는':'내는','할':'낼','하거나':'내거나','하지':'내지','해':'내','했어요':'냈어요'}[m[1]],s)
    if '개별통보'in terms or '개별통지'in terms:
        s=re.sub(B+r'개별\s*(?:통보|통지)(?=해요|합니다|해 |하고 |하니 |할 |하면 |하는 |해야 )','따로 통보',s)
    if '유선통보'in terms:
        s=re.sub(B+r'유선\s*통보(?=해요|할 |하고 |해야 |합니다|하는 |하니 )','전화로 통보',s)
    s=re.sub(B+r'(따로|전화로) 통보(해요|하고|할|하는|해야|하면|합니다|해|하니)'+END,lambda m:m[1]+' '+{'해요':'알려요','하고':'알리고','할':'알릴','하는':'알리는','해야':'알려야','하면':'알리면','합니다':'알립니다','해':'알려','하니':'알리니'}[m[2]],s)
    if '과세대상'in terms and not re.search(r'비과세|세금을 매기는|과세 제외|[가-힣](?:의|세|료|금) 과세',s):
        s=re.sub(B+r'과세\s*대상\s*(?=물건[을이은에과]|면적[을이은에과]|주택[을이은에과]|토지[를가는에와]|소득[을이은에과])','세금을 매기는 ',s)
    if '미선정'in env and '미선정' in s:
        s=re.sub(B+r'미선정\s*시'+END,'선정되지 않으면',s)
    if '감경'in terms and re.search('과태료|벌금|납부금액',env):
        s=re.sub(B+r'((?:부과된 |정해진 )?(?:금액|과태료|벌금))에서 (\d+(?:[.]\d+)?%)(?:를|을)? 감경받(아요|을 수 있어요)'+END,lambda m:m[1]+'보다 '+m[2]+' 덜 '+('내요' if m[3]=='아요'else '낼 수 있어요'),s)
        s=re.sub(B+r'부과된 금액보다 (?=\d+(?:[.]\d+)?% 덜 내)','내라고 정한 금액보다 ',s)
    if '가산세'in terms and not re.search('더 내|더 낼|추가로 내|추가로 낼|추가 세금|붙는 세금|세금을 더|가산세가|세금인|가산세\\(',s):
        s=re.sub(B+r'가산세를 (?=더해|더하고|더한|물어|포함|부담|내야|낼 수)','추가로 내는 세금인 가산세를 ',s,count=1)
    if '원상복구'in terms:
        s=re.sub(B+r'원상\s*복구(해야|하면|하세요|해요|하고|한|하는|할|하거나|하지|해|했어요)'+END,lambda m:'원래 상태로 '+{'해야':'돌려놓아야','하면':'돌려놓으면','하세요':'돌려놓으세요','해요':'돌려놔요','하고':'돌려놓고','한':'돌려놓은','하는':'돌려놓는','할':'돌려놓을','하거나':'돌려놓거나','하지':'돌려놓지','해':'돌려놓아','했어요':'돌려놨어요'}[m[1]],s)
    if '미선정' in env and not re.search(r'미선정자|미선정사유서|미선정대상|선정하지않을|선정되지않을|결과란',env):
        forms={'돼요':'선정되지 않아요','됐어요':'선정되지 않았어요','됩니다':'선정되지 않습니다','될 수 있어요':'선정되지 않을 수 있어요','되면':'선정되지 않으면','된':'선정되지 않은','되어':'선정되지 않아','될 경우':'선정되지 않을 경우'}
        s=re.sub(B+r'미선정(?:'+ '|'.join(forms) +')'+END,lambda m:forms[m[0][3:]],s)
    if '정원미달'in terms and re.search('강좌|모집|신청자|인원|수강|등록자',env):
        s=re.sub(B+r'정원\s*미달\s*시(?= |,|에 |에는 )','정원이 다 차지 않을 때',s)
        s=re.sub(B+r'정원\s*미달\s*(?=강좌[만는가를에의]|수업[만은이를에의])','정원이 다 차지 않은 ',s)
    if '원금균등분할상환'in terms and not re.search('원리금|변동|혼합|체증',env):
        s=re.sub(B+r'원금\s*균등\s*분할\s*상환(?:\s*방식)?(?:이에요|입니다)'+END,'빌린 원금을 같은 금액씩 나눠 갚아요',s)
    if '원리금균등분할상환'in terms and not re.search('원금균등|변동|혼합|체증',env):
        s=re.sub(B+r'원리금\s*균등\s*분할\s*상환(?:\s*방식)?(?:이에요|입니다)'+END,'원금과 이자를 합쳐 같은 금액씩 나눠 갚아요',s)
    if s==old or not preserves(old,s)or len(s)>len(old)+56:return old
    if re.search('따로 따로|대신 대신|더 더|다시 다시|할 수 있을 수|반드시 반드시|돈을 돈을|이용할 수 있는 서비스를 제공하는',s):return old
    return s

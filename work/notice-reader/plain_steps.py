"""Ordinary Korean actions, with the original grammatical scope.

Do not infer an instruction from a heading. Rephrase only a complete
pattern in its printed sense. A later safety pass can decline these
suggestions without losing the approved sentence or its original link.
"""
import re
B=r'(?<![가-힣A-Za-z0-9])'
E=r'(?=[\s.,!?()·]|$)'
_FORM=re.compile(r'눌러|누르|선택란|해당 칸|입력란|메뉴|동의란|서명란|선택하세요|항목명|제목은|라고 (?:써|적|읽|표시)|파일명|서류명|문구|직인|부서명|[☐□▣]')

def change(s,env,terms):
    if not s or _FORM.search(s):return s
    # Keep AND/OR, count, polarity and modality within the same predicate.
    if re.search('요건|충족|조건|기준',env) and not re.search(r'자격\s*요건',s):
        form={'해야':'갖춰야','하면':'갖추면','한':'갖춘','하는':'갖추는','하지':'갖추지','하고':'갖추고','하거나':'갖추거나'}
        s=re.sub(B+r'(?:조건|요건)(을 | 중 (?:어느 )?하나를 )((?:모두 |계속 )?)충족(해야|하면|한|하는|하지|하고|하거나)'+E,
                 lambda m:'조건'+m[1]+m[2]+form[m[3]],s)
        s=re.sub(B+r'요건을 (?=(?:모두 )?갖(?:추|춰|춘))','조건을 ',s)
        s=re.sub(B+r'기준을 (모두 |계속 )?충족(해야|하면|한|하는|하지|하고|하거나)'+E,
                 lambda m:'기준에 '+(m[1]or'')+'맞'+{'해야':'아야','하면':'으면','한':'는','하는':'는','하지':'지','하고':'고','하거나':'거나'}[m[2]],s)
    if re.search('비용|부담|수수료|이자|보증료|배송비|경비|금액|세금',env):
        s=re.sub(r'(비용|수수료|배송비|이자|보증료|요금|수강료|금액|경비|세금|공과금)([은는을를]) 본인이 부담(해요|해야 해요)'+E,
                 lambda m:m[1]+m[2]+' 본인이 '+('내요' if m[3]=='해요' else '내야 해요'),s)
    if re.search('신청일|신청당일',env):
        s=re.sub(B+r'신청일 기준 (?=주민등록|만 \d|본인|가구|거주|주소)','신청하는 날을 기준으로 ',s)
    if re.search('제출|첨부',env):
        s=re.sub(r'(서류|사본|증명서|신청서|확인서|동의서|영수증|진단서|위임장)([를을]) (직접 |함께 |따로 |반드시 |모두 )?제출해야 해요'+E,
                 lambda m:m[1]+m[2]+' '+(m[3]or'')+'내야 해요',s)
    if '실비'in env and re.search('경비|비용|지원|교통비|정산|환급|지급',env)and not re.search('보험|실비변상|강의실비|입실비|교실비|의료|입원|보상|진료|부실비|내역서',env):
        s=re.sub(B+r'실비\s+최대\s+(?=\d[0-9,. ]*(?:만|천)?\s*원)',r'실제로 쓴 비용 안에서 최대 ',s)
        s=re.sub(B+r'실비를\s+(?=지원|돌려|지급|보조|환급)','실제로 쓴 비용을 ',s)
        s=re.sub(B+r'실비로\s+(?=지원|돌려|지급|정산)','실제로 쓴 금액에 맞춰 ',s)
    # Scope words whose apparent suffix is actually part of a noun
    # (연중무휴, 대관령, 정보 입수, 원금 보장) require a different reading.
    if '연중' in env and not re.search('연중무휴|휴무없이|연중상시|연중내내|이미한해',env):
        if re.search('운영|신청|기간|등록|진행|지원|접수|이용|예약|발급|제공|기간|신고',env):
            s=re.sub(B+r'연중(?=\s+(?:가능|진행|받|운영|이용|신청|접수|등록|지원(?:해|하|받|할|합)|제공|열|예약|실시|신고))','한 해 내내',s)
        s=s.replace('위한 연중 지원이에요.', '위해 한 해 내내 지원하는 사업이에요.') if '사업'in env else s
    if '지참' in env:
        s=re.sub(B+r'지참해\s+(?=(?:[가-힣0-9]{1,12}\s*){0,3}(?:방문|가|오|확인|와|제시|신청|받|들어|참석|도착|이용|내|보여))','챙겨 ',s)
    if '재계약'in env and re.search('임대|거주|주택|입주|계약기간|집을|기간|근무|채용|고용',env) and not re.search('재계약서|특약|갱신청구|재계약권|갱신요구|재계약심사|[「」]',s):
        s=re.sub(B+r'재계약\s*(?=기준을|조건을|기준은|자격을|기준에)','다시 계약할 때의 ',s)
        s=re.sub(B+r'재계약(?:을\s*)?(하|해|할|했|한|합)',r'다시 계약\1',s)
        s=s.replace('다시 계약할 때의 기준을 충족하면','다시 계약할 조건에 맞으면')
    if '거치기간'in env and re.search('대출|원금|융자|상환|금리|이자',env) and not re.search('갚기 시작|원금을 갚는 일을 미뤄|빌린 돈을 갚지 않는|갚지 않|따로 미룰|납부 유예|보험료|보험금|예금|예치|적립',s):
        s=re.sub(B+r'거치\s*기간\s*없이(?=\s+(?:매|[0-9]|원금|처음|대출|갚|바로|균등|분할))','원금 갚는 일을 뒤로 미루지 않고',s)
        s=re.sub(B+r'거치\s*기간(?:은|이) 없(어요|습니다)[.]',r'원금 갚는 일을 미뤄 주는 기간은 없\1.',s)
        s=re.sub(B+r'거치\s*기간(?:은|이) (?=\d+\s*(?:년|개월))','원금 갚는 일을 미뤄 주는 기간은 ',s)
    if '소재불명'in env and re.search('임대인|채무자|소유자|신청자|보호자|상대방|행방|연락두절|거주',env)and not re.search('물건|부동산소재|유실물|소재불명자|주소지불명|사업장|법인',env):
        s=re.sub(B+r'소재\s*불명(?:이)?(고|거나|면|면서|에요|어서|인)'+E,
            lambda m:'어디에 있는지 알 수 '+{'고':'없고','거나':'없거나','면':'없으면','면서':'없으면서','에요':'없어요','어서':'없어서','인':'없는'}[m[1]],s)
    if '연락두절' in env and '연락이 끊' not in s and not re.search('소재불명[·ㆍ, /]',s):
        s=re.sub(B+r'연락\s*두절(인|이면|이고|이거나|이라면|로|이어서)'+E,
            lambda m:'연락이 '+{'인':'끊긴','이면':'끊기면','이고':'끊겼고','이거나':'끊겼거나','이라면':'끊겼다면','로':'끊겨','이어서':'끊겨서'}[m[1]],s)
    if '입수'in env and re.search('수영|물놀이|해수욕|해변|계곡|바다|하천|강물|수심|물살|안전요원',env) and not re.search('정보입수|자료입수|문건|시료|첨단장비|입수경로|입수자료|취수|유입수|입수자세',env):
        s=re.sub(B+r'입수(?:를)?\s*자제(해|해야|하는|하|할|했|합)',r'되도록 물에 들어가는 것을 피\1',s)
        s=re.sub(B+r'입수(?:가|는|를)?\s*금지(?:입니[다]|돼요|예요|입니다)[.]','물에 들어가면 안 돼요.',s)
        s=re.sub(B+r'입수하지 (마세요|않|못)',r'물에 들어가지 \1',s)
    if '소량의물'in env and re.search('복용|약을|마시|음용',env):
        s=re.sub(B+r'물을 조금과 함께(?=\s*(?:복용|먹|마시|삼키))','적은 양의 물과 함께',s) if '소량의 물을' not in s else s
        s=s.replace('소량의 물을 조금과 함께','적은 양의 물과 함께')
    if '대관'in env and re.search('빌려|장소|건물|회의실|강당|공간|대여|시설|전시실|공연장|대강당|체육|운동장|대관료|이용료|강의실',env) and not re.search('대관령|대관업무|대관담당|대관자|청와대|관공서|홍보팀|인사관리|부서',env):
        s=re.sub(B+r'대관\s+시간\s+전(?=에|부터| |까|[.,])','장소를 빌리기로 한 시간 전',s)
        s=re.sub(B+r'([가-힣]*(?:체육관|센터|시설|공간|강당|홀|강의실|회의실|공연장|전시실|강의장|운동장|예식장))(을|를) 대관(하면|하고|할|해요|한|해야|해서|하는|했|하려면|하지|하도록|하실)',
            lambda m:m[1]+m[2]+' 빌려 '+{'하면':'쓰면','하고':'쓰고','할':'쓸','해요':'써요','한':'쓴','해야':'써야','해서':'써서','하는':'쓰는','했':'썼','하려면':'쓰려면','하지':'쓰지','하도록':'쓰도록','하실':'쓰실'}[m[3]],s)
    if '결격사유'in env and re.search('채용|임용|입사|취직|고용',env) and not re.search('결격사유조회|결격사유서|범죄|지방공무원법|법제|동의서|확인서|회보서|결격사유표|결격사유등',env):
        s=re.sub(B+r'채용(?:에|의)? 결격\s*사유(?=가 (?:확인|없|있|발견|나타))','채용될 수 없는 이유',s)
        s=s.replace('채용할 수 없는 사유가 ','채용될 수 없는 이유가 ')
    if '납부다음날'in env or '납부한다음날'in env:
        s=s.replace('돈을 낸 기록은 다음 날','돈을 냈는지는 돈을 낸 다음 날')
    if '행정정보공동이용'in terms and not re.search('직접 확인|자료를 확인|정보를 확인|동의서|공동이용란|서비스|서류명|절차의 이름',s):
        s=re.sub(B+r'행정\s*정보\s*공동\s*이용에\s*(?=동의(?:하지|해|할|하면|하고|하세|한|하여|하셔|했|여부))','담당자가 다른 기관의 자료를 확인하는 데 ',s)
    s=re.sub(r'(가급적|가능하면|되도록|될 수 있으면) 되도록 물에',r'\1 물에',s)
    if re.search('원리금균등(?:분할)?상환',env) and not re.search('원금균등|체감식|체증식|변동금리|적립식|중도상환',env):
        # The sum is the same, not the amount of principal in each payment.
        s=re.sub(B+r'(?:원금과 이자를|원리금을) 균등하게 나누어 갚(아요|습니다)(?=[.]|$)',r'매번 원금과 이자를 합쳐 같은 금액을 갚\1',s)
    return s

def finish(rows,keys,units,core):
    """Apply only reversible prose changes after the last insertion.

    This pass is a veto-only editor of already verified statements. An
    identity change, an OCR uncertainty, even one more attached reference,
    or a failed check leaves the original and all source views intact.
    """
    from plain_review import preserves
    import everyday
    from reader_language import keeps_names
    idx={k:j+1 for j,k in enumerate(keys)};history=[]
    def identity(row):
        return [(s['id'],s['page'],s['ref'],s['quote'],s.get('offset')) for s in row['spans']]
    for i,row in enumerate(rows):
        if set(row)-{'role','text','spans','reviewed_role','when_needed','programmes','subject_key','subject','subject_title','editor_verified','decision_verified','reviewed_bundle'}:continue
        refs=row.get('spans') or []
        if not refs or not row.get('text'):continue
        if any(s.get('id')not in idx or not s.get('quote') or any(units[s['id']].get(p)for p in ('source_quality','ocr','diagram_context','parent_id','unresolved_columns','ambiguous_panel'))for s in refs):continue
        old=row['text'];src='\n'.join(s['quote']for s in refs)
        new=everyday.rewrite(old,src)
        if new==old or not preserves(old,new):continue
        if any(isinstance(term,str) and term and term in old and term not in new for term in [row.get('subject_title'),row.get('subject')]):continue
        if (re.search(r'([가-힣]{2,9}) \1(?:[ ,.?!]|$)|조금과 조금|신청을 신청|되도록 되도록|금지하지 마|반드시 되도록|원금 갚는 일을 뒤로 미루지 않고 원금 갚',new)
            or not keeps_names(old,new)):continue
        # Prefer to leave a region name unchanged during stylistic work.
        if any(place not in new for place in re.findall(r'(?<![가-힣])([가-힣]{1,8}(?:시|군|구|도|면|읍|구청|시청|센터|공사|기관|부서|공단))(?=가 |에서 |이 |를 |은 |는 |에 )',old)):continue
        if everyday.rewrite(new,src)!=new:continue
        fresh,bad=core.inspect(dict(t=new,role=row['role'],support=[dict(i=idx[s['id']],q=s['quote'])for s in refs]),keys,units)
        if bad or not fresh or fresh['text']!=new or identity(row)!=identity(fresh)or fresh['role']!=row['role']:continue
        history.append(dict(position=i,before=old,after=new,sources=[s['id'] for s in refs]))
        row['text']=new
    return history

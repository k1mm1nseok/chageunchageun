"""Conservative Korean sentence fragments for recurring administrative verbs.
The caller separates protected titles, values, codes and quotes and validates
the resulting sentence against the same source again. No inferred amounts.
"""
import re
import action_phrases
import ko_particles
B=r'(?<![가-힣a-zA-Z0-9])'
def replace_one(s,pattern,new):
    return re.sub(B+pattern,new,s,count=1)
def path(source):
    return {action_phrases.compact(t)for t,h in action_phrases.scan(source)}
def spoken(s,env,terms):
    if not s.strip():return s
    s=roles_in_context(s,env,terms)
    if re.search('필드|항목을 선택|메뉴|버튼|입력란|누르|선택하세요|파일 이름|메일 제목|신청경로|서류명|사업명|수업명|과목명|표시된|해당 칸에|표시하세요|에 표시|체크',s):return s
    if '업력' in terms:
        s=re.sub(B+r'업력이?\s*(\d+(?:년|개월)(?:\s+\d+개월)?)\s*(이상|이하|미만|초과)(인|으로|이면|일|이어야|이에요|인 경우|입니다)?(?=\s|[,.]|$)',
           lambda m:'사업을 시작한 지 '+m[1]+' '+m[2]+(m[3]or('인'if re.match(r' (?:청년|대표|기업|개인|소상|법인|업체|사람|사업자)',s[m.end():]) else '')),s)
    if '이수학기' in terms and not re.search('새로 이수|이수할 학기|앞으로|잔여|남은 학기|해외|이수 예정',s):
        s=replace_one(s,r'이수\s*학기(?: 수)?가\s*(\d+)\s*학기','지금까지 마친 학기가 '+r'\1학기')
        s=replace_one(s,r'이수\s*학기\s*수(?=를|는|의|가|\s)','지금까지 마친 학기 수')
    if re.search('학년|학기|대학|수강|교육과정|강의',env):
        s=re.sub(B+r'(\d+학년\s+\d+학기)\s*이수\s*대상자(?=이|인|이고|가|만|를|와|는|\s|,|\.)',r'\1 과정을 들을 학생',s)
        s=s.replace('과정을 들을 학생가','과정을 들을 학생이').replace('과정을 들을 학생를','과정을 들을 학생을').replace('과정을 들을 학생는','과정을 들을 학생은').replace('과정을 들을 학생와','과정을 들을 학생과')
        if '선수과목' in terms:
            s=re.sub(B+r'선수\s*과목을\s*이수하지\s*않았다면','먼저 들어야 할 과목을 마치지 않았다면',s)
            s=re.sub(B+r'선수\s*과목을\s*수강하지\s*않았다면','먼저 들어야 할 과목을 듣지 않았다면',s)
            if '먼저 들어야 할 과목' in s:
                s=re.sub(r'선수\s*과목과 그 과목', '먼저 들어야 할 과목과 그다음 과목',s)
            s=re.sub(B+r'선수\s*과목과\s+해당\s+과목','먼저 들어야 할 과목과 그다음 과목',s)
            s=re.sub(B+r'선수\s*과목이에요','먼저 들어야 할 과목이에요',s)
        if '분반' in terms:
            s=replace_one(s,r'분반과\s*(시간표|수업 시간)','수업을 들을 반과 '+r'\1')
        if '재학중' in terms:
            s=replace_one(s,r'재학\s*중이거나','학교에 다니고 있거나')
    if '연납' in terms and not re.search('한꺼번에|미리|한 번에|한 해 치',s):
        s=re.sub(r'(?<!연부)연납(하려는|할 때|한다면|하면|한 뒤|한 경우|할 경우|하더라도|해도|한 후|했는데|했다면|하는|하고|해요|하세요|한 사람)',
            lambda m:'한 해 치를 한꺼번에 '+{'하려는':'내려는','할 때':'낼 때','한다면':'낸다면','하면':'내면','한 뒤':'낸 뒤','한 경우':'낸 경우','할 경우':'낼 경우','하더라도':'내더라도','해도':'내도','한 후':'낸 후','했는데':'냈는데','했다면':'냈다면','하는':'내는','하고':'내고','해요':'내요','하세요':'내세요','한 사람':'낸 사람'}[m[1]],s,count=1)
        s=re.sub(B+r'([가-힣]+세)를 한 해 치를 한꺼번에',r'\1 한 해 치를 한꺼번에',s)
    if '일할계산'in terms:
        s=s.replace('일할 계산해','그 날짜 수만큼 계산해').replace('일할 계산한','날짜 수에 맞춰 계산한')
    if re.search('환불|환급',env):
        s=re.sub(B+r'전액\s*(?:환불|환급)(?:돼요|됩니다)(?=\.|$)',lambda m:'전부 돌아와요' if re.search(r'(?:[이가]|금이) $',s[:m.start()])else '낸 돈을 전부 돌려받아요',s)
        s=re.sub(B+r'(?:환불|환급)받을 수 없어요',lambda m:('' if re.search(r'[을를]\s*(?:다시\s*|전부\s*|전액\s*)?$',s[:m.start()])else '돈을 ')+'돌려받을 수 없어요',s)
        s=re.sub(B+r'환불되지 않아요','돈을 돌려받지 못해요',s)
        s=s.replace('환불액은','돌려받을 금액은')
    if re.search('미납|체납|납부',env):
        s=re.sub(B+r'(?:미납\s*시|미납하면|납부하지 않으면)(?=[ ,])',lambda m:'내지 않으면' if re.search(r'[을를] (?:기한 안에 )?$',s[:m.start()]) else '돈을 내지 않으면',s)
        s=s.replace('돈을 돈을 내지','돈을 내지')
        s=re.sub(r'(비|료|세|금)(?:를|을) (?:기한 안에 )?돈을 내지',lambda m:m[0].replace('돈을 ',''),s)
        s=re.sub(B+r'미납한\s+(세금|요금|회비|보험료|수수료)',r'아직 내지 않은 \1',s)
        def paid(m):
            obj=(m[1]or'').strip()
            if obj:
                if not obj.endswith(('을','를')):obj+='을' if (ord(obj[-1])-0xac00)%28 else '를'
                return obj+' 냈는지'+('는'if m[2]=='는' else '')
            start=s[:m.start()].rstrip()
            money='' if start.endswith(('을','를')) else '돈을 '
            # Avoid adding a second object in front of a nominal modifier.
            if money and re.search(r'[가-힣]+(?:비|세|료|금|값|돈|액)$',start):return m[0]
            return money+'냈는지'+('는'if m[2]=='는' else '')
        s=re.sub(B+r'((?:돈|[가-힣]{1,10}(?:료|비|세|금|값))(?:을|를)?\s+)?납부\s*여부(는|를)(?=[^.!?]{0,55}확인)',paid,s)
        s=s.replace('돈을 냈는지는 납부 다음 날','돈을 낸 기록은 다음 날')
        s=s.replace('돈을 냈는지 확인은','돈을 냈는지는').replace('돈을 돈을 ','돈을 ')
    if re.search('업체|사업|과제|가구|급여|조사|조건|관할|지원',env):
        s=re.sub(B+r'자부담금(?:은|이)(?=\s*\d)', '직접 내는 돈은',s)
    if re.search('소진|잔여',env) and not re.search('피로|마음|소진공|심리',s):
        def limit(m):
            subject=m[1]+('이'if(ord(m[1][-1])-0xac00)%28 else'가')
            return subject+(' 다 떨어질 때까지' if m[2] else ' 다 떨어지면')
        s=re.sub(B+r'((?:지원\s*)?(?:예산|돈|약품|물량|쿠폰|기금|물품|백신|지원금|재고|입장권|재원))(?:이|가|은|는)?\s*소진(?:될\s*경우|되면|될\s*때|될\s*시|시|\s+시)(\s*까지)?(?=$|[\s,.)]|예요|[입인]니|입니다|로\s)',limit,s)
        s=re.sub(r'다\s*떨어지면\s*까지(?=$|[\s,.)])','다 떨어질 때까지',s)
        s=re.sub(B+r'(약품|백신|재고)\s*잔여\s*수량을\s*(문의|확인)',r'\1이 얼마나 남았는지 \2',s).replace('재고이 얼마나','재고가 얼마나')
    if '납부필증' in terms and re.search(r'납부필증\(?스티커',env):
        s=replace_one(s,r'납부\s*필증\s*[(]스티커[)]를\s*붙','돈을 냈다는 표시로 스티커를 붙')
    if '행정정보공동이용'in terms and not re.search('담당자|공무원|다른 기관|담당 기관|기관끼리|확인하는 데',s):
        s=re.sub(B+r'행정정보\s*공동\s*이용(?:\s*사전\s*동의)?에\s*동의하지\s*않으면','담당자가 다른 기관의 정보를 확인하는 데 동의하지 않으면',s)
    if '법정대리인' in terms and not re.search('법에 따라|법에서|법적으로|대신할 수|대신 결정',s):
        s=replace_one(s,r'법정\s*대리인(?=\(|이 |이$|의 |은 |만 |이(?:어야|며|라|고)|,\s)','법에서 본인을 대신하도록 정한 법정대리인')
    if '명의인'in terms and '여권'in env and '여권에 이름' not in s:
        s=replace_one(s,r'여권\s*명의인(?=의|을|이|과|은|인|\s|[,])','여권에 이름이 적힌 사람')
    if '결격사유'in terms and '자격이 없는' not in s:
        s=re.sub(B+r'결격\s*사유(?:가 있|에 해당)(으면|하면|거나|하거나)',lambda m:'자격을 인정받지 못하는 사유가 있'+('거나' if '거나'in m[1]else '으면'),s)
        s=s.replace('채용 자격을 인정받지 못하는 사유가 있','채용할 수 없는 사유가 있')
    if '임대차계약서' in terms and re.search('주택|전세|월세|임차주택|거주|전입|세입자|등본|가구|민박',env) and not re.search('상가|사무실|점포|장비|자동차|빌린|빌려|빌릴|영업장|사업장|집주인|원본대조|원본 대조',s+env):
        if not re.search(r'(?:기재된|적힌|기록한|쓴|작성한|포함한|표시된|확인되는|확인할 수 있는|담긴|받은|된|하는|없는|있는|가진|가지고 있는|제출한|해당하는) 임대차\s*계약서',s):
            s=replace_one(s,r'임대차\s*계약서(?=[\s,·를는의에와가])','집을 빌릴 때 쓴 임대차계약서')
    if re.search('공모|출품|입상|촬영|전시|사진|응모|참가작',env):
        s=re.sub(B+r'출품자(?=가|는|의|를|만|에게|와|\s)', '작품을 낸 사람',s)
        s=s.replace('작품을 낸 사람가','작품을 낸 사람이').replace('작품을 낸 사람는','작품을 낸 사람은').replace('작품을 낸 사람를','작품을 낸 사람을').replace('작품을 낸 사람와','작품을 낸 사람과')
        s=re.sub(B+r'출품작(?=이|은|의|을|만|과|\s)','제출한 작품',s)
        s=re.sub(B+r'입상작(?=이|은|의|을|만|과|\s)','상을 받은 작품',s)
        s=re.sub(B+r'출품할 수 (없|있)',r'낼 수 \1',s)
        s=re.sub(B+r'출품한 (사진|작품|그림|영상|파일)',r'낸 \1',s)
        s=s.replace('단체 출품은 안 돼요','단체로는 작품을 낼 수 없어요')
        s=s.replace('단체로는 낼 수 없어요','단체로는 작품을 낼 수 없어요')
        s=s.replace('대신 낸 작품은 낼 수 없어요','대신 낸 작품으로는 참가할 수 없어요')
        s=s.replace('작품을 낸 사람이 직접 촬영한 사진','작품을 낸 사람이 직접 찍은 사진')
        if re.search('시상|상금|수상|공모|입상',env) and not re.search('사고|질환|부상자|상해|치료|배상|보험|손해|다치',s):
            s=re.sub(r'(상금(?:이나|과| 또는| 및)|상장(?:과|이나| 및)) 부상(?=을|이|,|과|[. ]|$)',r'\1 상과 함께 주는 부상',s)
    if re.search('공시송달|반송',env):
        s=s.replace('폐문 부재로','문이 닫혀 우편물을 받을 사람이 없어').replace('폐문 부재 등으로','문이 닫혀 받을 사람이 없는 등의 이유로')
        if re.search('보낸|우편|등기|안내문|서류',s)and not re.search('되돌아|돌아온',s):
            s=s.replace('반송되어','보낸 곳으로 돌아와').replace('반송됐어요','보낸 곳으로 돌아왔어요').replace('반송돼','보낸 곳으로 돌아와')
        if not re.search('대신|효력',s):
            s=s.replace('공시송달 공고를 했어요','공고로 서류 전달을 대신했어요').replace('공시송달 공고를 해요','공고로 서류 전달을 대신해요')
    return s

def roles_in_context(s,env,terms):
    """An actor can be explained only where the object is clear.
    Preserve field labels and contract terms as well as explicit exceptions."""
    if not s.strip():return s
    if re.search('버튼|메뉴|체크|표시하|번(째)? (?:칸|항목)|입력란|란에|서류명|제목|용도에서|제[0-9]+조|위임장에',s):return s
    if '본인인증'in terms and not re.search('인증서|인증기관|본인이 맞|본인인지',s):
        s=re.sub(B+r'본인\s*인증(?:을)?\s*(?:진행)?(해요|합니다|하세요|하고|한 뒤|한 후|해야 해요|한 다음|하시면|하면)',r'본인이 맞는지 확인\1',s)
        s=re.sub(B+r'((?:접수|신청|조회|접속|인증|발급|민원|등록)\s*번호)(?:나|\s*또는)\s*본인\s*인증이\s*필요해요',r'\1를 쓰거나 본인이 맞는지 확인해야 해요',s)
        if not re.search(r'(?:나|또는|와|과|및|거나|,|/|혹은|등)\s*본인\s*인증이',s):
            s=re.sub(B+r'본인\s*인증이\s*필요해요',r'본인이 맞는지 확인해야 해요',s)
    if '이메일' not in s and '정보주체'in terms and '개인정보'in env:
        s=re.sub(B+r'정보\s*주체의\s*동의(?=를|가|나|로|만|\s|[,.)]|$)','개인정보의 주인이 한 동의',s)
        s=s.replace('개인정보의 주인이 한 동의를 받아','개인정보의 주인에게 동의를 받아')
    if '수령일'in terms and not re.search('간주|받은 날|수령일자|수령일시|다음영업일',s):
        s=re.sub(B+r'(우편물|물품|카드|서류|우편|통지서|상품|경품|안내문|결과)\s*수령일\s*(?:의\s*)?다음\s*날',lambda m:m[1]+('을' if (ord(m[1][-1])-0xac00)%28 else '를')+' 받은 다음 날',s)
    if '임차인'in terms or '임대인'in terms:
        housing=re.search('주택|거주형태|아파트|전세|월세|거소|빌라',env)
        if (housing and not re.search('전용사무실|임대사업자|건물주|임대인확인|상가|점포|사업장|사무실|사업자|임대료상한|차량|공장|장비|토지|기계|시설물|법인|점유|주택임대차보호법|전대차|전차인|공동임차|임대차보호',env)
              and not re.search('빌려|세입자|임차인란|임대인란|일치|계약서상|명의|서명|임차인명|[가-힣] 확인서|동의서|임대인과 임차인|정보란|구분란',s)):
            for term,word in [('임차인','집을 빌린 사람'),('임대인','집을 빌려준 사람')]:
                if term in terms:
                    s=re.sub(B+term+r'(?=에게|으로|은|과|이[ 고므었면라에지든나]|의|을|도\s|만\s| 본인| 외| 중|[, ]또는|,|$)',word,s,count=1)
    if '비대면'in terms and not re.search('방문하지|만나지|직접 가지|서비스명|홈페이지|간편인증|앱은|현장에 오지',s):
        s=re.sub(B+r'비대면으로(?=도?\s+(?:참여|신청|접수|인터뷰|교육|심사|진행|조사|처리|강의))','직접 만나지 않고',s)
        s=re.sub(B+r'비대면\s+(조사|심사|면접|교육|수업)(?=는|은|을|를|에서|가|에 |에[도서]|[ ,])',r'직접 만나지 않고 하는 \1',s,count=1)
    if '면제'in terms and not re.search(r'일부|할인|(?:면제\s*(?:신청서|대상자\s*증명|증빙|사유|조건|혜택))|\d+\s*%|감면|내지 않아|면제한도|과세',s):
        s=re.sub(B+r'((?:[가-힣]+)?(?:수수료|수강료|교육비|통행료|입장료|참가비|응시료|입학금|대관료|등록금|이용료|부담금))\s*면제를\s*신청하는\s*(사람은|경우에는|분은)',lambda m:m[1]+('을'if(ord(m[1][-1])-0xac00)%28 else '를')+' 내지 않아도 되도록 신청하는 '+m[2],s)
        s=re.sub(B+r'(수강료|이용료|참가비|입장료|교육비|통행료|응시료|수수료|대관료)(?:가|는)\s*(?:전액\s*)?면제(?:돼요|입니다|예요|됩니다)(?=\.|$)',r'\1를 내지 않아도 돼요',s)
    return s

def direct_roles(s,env,terms):
    """Name the person and the action inside a sentence, never after it.
    Applies to propositions only. Preserve field titles and literal UI labels.
    Any more extensive paraphrase requires normal model and proof review.
    """
    if not s or re.search(r'메뉴|서류명|예시|제목|전체 명칭|라고 (?:적|쓰)|이라는 (?:글자|문구)|상호명|단어|법률상|제\s*\d+\s*조|입력란|양식명',s):return s
    if re.search('위임하|위임받|위임자|위임인|수임인',env) and not re.search('재위임|포괄위임|공동위임|법무|소송|법인|상법|주주|전자서명법',env):
        # Distinguish asking somebody to get a certificate from giving
        # somebody custody of the paper. Only an explicit issue instruction.
        if re.search(r'(?:증명서|확인서|허가서|면허증|등록증|여권|서류)발급(?:신청)?을.{0,34}위임',env):
            def doc(m):
                return m[1]+' 발급을 '+m[2]+' ' if m[1]+'발급'in env else m[0]
            s=re.sub(B+r'([가-힣]{0,10}(?:증명서|확인서|허가서|면허증|등록증|여권|서류))(?:을|를) (맡기는|맡긴) (?=(?:위임자|일을 맡기는 사람))',doc,s)
        s=re.sub(r'(?<![가-힣])(맡기는|맡긴) 일을 맡기는 사람',r'\1 사람',s)
        # An actor may already be introduced by a relative clause.
        # Expanding the name a second time duplicates the verb and can
        # switch the direction of the delegation.
        def speaker(m):
            recipient='받'in m[1]
            lead=m.string[:m.start()]
            if not recipient and re.search(r'(?:맡기는|맡긴|위임하는|위임한|부탁한|부탁하는|위탁한|위탁하는) $',lead):
                return '사람'+ko_particles.particle('사람',m[2])
            if recipient and re.search(r'(?:맡은|맡아주는|맡아 주는|맡아서 하는|위임받은|대신 처리하는|대신하는|대신 해 주는) $',lead):
                return '사람'+ko_particles.particle('사람',m[2])
            if re.search(r'(?:맡은|맡기는|대신 처리하는|위임받은|맡긴|위임한) $',lead):return m[0]
            if '사람' not in m[1] and m[2] in ('가','는','를','와','로'):
                return ('대신 일을 처리하는 사람' if recipient else '일을 맡기는 사람')+{'가':'이','는':'은','를':'을','와':'과','로':'으로'}[m[2]]
            return ('대신 일을 처리하는 사람' if recipient else '일을 맡기는 사람')+m[2]
        if not re.search('위임하는 사람[ ]*(?:칸|란)|위임받는 사람[ ]*(?:칸|란)|위임자의 서명란|위임자 칸|위임자 정보|일을 맡기는|일을 맡긴|대신 일을 처리',s):
            s=re.sub(B+r'(위임\s*(?:하는|받는|받은)\s*사람|위임자)(?!격|료|란|명|정보)(에게서|에게|으로|이며|이고|으로서|의|이|가|는|은|을|를|로|과|와|도|만|(?=\s+본인|\s+서명|[,·]))',speaker,s)
    if ('사본'in env and '사본'in s and not re.search(r'사본\s*(?:발급|확인|인정|가능|대조|파일|제출란)|스캔|출력|원본과|또는 사본|원본이나|원본[ㆍ·/]|복사|전자사본|대신|일부|사진으로|원본대조',s)):
        # A coordinated list like A와 B 사본 may refer to B alone.
        # Preserve the nominal scope and the distinction from an original.
        s=re.sub(B+r'((?:[가-힣]{0,12})?(?:계약서|면허증|확인서|증명서|자격증|신분증|여권|통장|영수증|등록증|결정문|자격증명|증서))(의)?\s*사본(?=으로|은|이|을|과|도|만|[, ]|$)',r'\1\2 복사본',s)
    if re.search('인증|본인확인',env) and not re.search('인증서|명의변경|인증기관|발급기관|등록기기|휴대폰인증서비스|인증회사',env):
        s=ko_particles.method(s)
    if re.search('인증|본인확인',env) and not re.search('의인증|개인인증서|인증번호|본인이 맞|본인인지|인증서로 본인|인증한 경우에 한해|본인인증기관',s):
        s=re.sub(B+r'본인\s*인증(?:을)?\s*(?:진행)?(해요|합니다|하세요|하고|하거나|한 뒤|한 후|해야 해요|한 다음|하시면|하면|해야|마친 뒤)',lambda m:'본인이 맞는지 확인'+('한 뒤' if m[1]=='마친 뒤' else m[1]),s)
        s=re.sub(B+r'본인\s*인증이\s*필요할 수 있어요','본인이 맞는지 확인해야 할 수 있어요',s) if not re.search(r'(?:나|또는|와|과|및|거나|,|/|혹은|등)\s*본인\s*인증이',s) else s
    if re.search('본인명의|본인통장|본인계좌|본인카드|신청인명의',env):
        if not re.search('명의인|명의변경|신고인|법인|대표자|공동명의',s):
            s=re.sub(B+r'본인\s*명의(?:의)?\s*(계좌|카드|통장|휴대전화|휴대폰)(?!번호|주|명|인증|사본|정보를)',r'본인 이름으로 등록한 \1',s,count=1)
    if '세입자' in s and re.search('거주|주소|주택|아파트|거소|월세|전세',env) and re.search('임차인|세입자',env) and not re.search('점포|법인|사무실|근린생활|상가|토지|기계|빌려|보호법|장비|공장|사업장|임차인란|빌딩|공동임차|세입자대표',env):
        if not re.search(r'[가-힣](?:는|은|을|를|던|진|한)\s+세입자',s):s=ko_particles.noun(s,r'세입자\s*본인','집을 빌린 당사자')
        s=re.sub(B+r'세입자(는|가|의|와|를|도|로)(?=[\s,.]|서 |만 |의 |도 |$)',lambda m:'집을 빌린 사람'+{'는':'은','가':'이','의':'의','와':'과','를':'을','도':'도','로':'으로'}[m[1]],s)
    if re.search('연납',env) and re.search('세금|자동차세|지방세|과세',env) and not re.search('연부연납|상속세|연금|보험료|납부횟수|한 해 치|한꺼번에',s+env):
        s=re.sub(B+r'연납분은','한 해 치를 한꺼번에 내는 경우에는',s,count=1) if '연납분'in env else s
        s=re.sub(B+r'연납을\s*신청(?=할|하|해)', '한 해 치를 한꺼번에 내겠다고 신청',s,count=1)
    if re.search('증빙|증명자료',env) and not re.search('스캔한|증빙자료명|증빙자료가 아닌|증빙서류명|증빙서류란|증빙서류 목록|증빙서류 제출|증빙자료 제출|첨부파일명',s):
        s=re.sub(B+r'재직\s*증빙\s*서류(?=[를가와는]|[, ])','직장에 다니는지 확인할 수 있는 서류',s)
        s=re.sub(B+r'재학\s*증빙\s*서류(?=[를가와는]|[, ])','학교에 다니는지 확인할 수 있는 서류',s)
        s=re.sub(r'(^|[.]\s+|와 |과 |는 |은 )증빙\s*(서류|자료)(?=를 |가 |와 |는 )',r'\1사실을 확인할 수 있는 \2',s,count=1)
    if re.search('개인정보|보험|주소|이름|보유기간',env) and not re.search('소유|매매|지분|면허|증명서|자격|기록물관리',s):
        s=re.sub(B+r'(정보|개인정보|자료|기록)(을|를)\s+보유(합니다|해요|하고|한 뒤|하는|할 수 있어요|하세요|하지 않아요)',r'\1\2 보관\3',s)
    return s

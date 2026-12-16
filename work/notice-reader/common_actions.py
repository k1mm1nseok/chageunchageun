"""Short verb phrases for common actions. Only transform the given text.

The conditions, stated authority, figures and official names must survive
as written. Only the protected parent does name and evidence verification.
"""
import re
B=r'(?<![가-힣a-zA-Z0-9])'

def sentences(t,s):
    if not t or not s:return t
    from reader_language import CARE
    if CARE.search(t):return t
    if '침수'in s and re.search('물|피해|대피|빗물|차량|지하|홍수|폭우|호우|우기|장마|수위|지역|재난|경보|침수시|침수된',s) and not re.search('보험|가전|경보발령|예보발령|침수제품',s):
        t=re.sub(B+r'침수(?:되면|될|되는|됐을|된|돼요|됐어요|됩니다|되어|되고|돼서|되지|된다|됐거나)(?=[ .,!\n]|$)',lambda m:{
             '침수되면':'물에 잠기면','침수될':'물에 잠길','침수되는':'물에 잠기는','침수됐을':'물에 잠겼을',
             '침수된':'물에 잠긴','침수돼요':'물에 잠겨요','침수됐어요':'물에 잠겼어요','침수됩니다':'물에 잠겨요',
             '침수되어':'물에 잠겨','침수되고':'물에 잠기고','침수돼서':'물에 잠겨서','침수되지':'물에 잠기지',
             '침수된다':'물에 잠긴다','침수됐거나':'물에 잠겼거나'}[m[0]],t)
        if re.search(r'건물|집안|도로|계단|공간|주택|차량|차도',t)and not re.search(r'[가-힣]+[이가은는] 침수 위험에 처',t):
            t=re.sub(B+r'침수 위험(에|이|을|도)(?=\s|[,.])',r'물에 잠길 위험\1',t)
        t=re.sub(B+r'침수 발생하면','물이 들어차면',t)
        t=t.replace('물에 잠긴 공간의 물이','물에 잠긴 곳에서 물이')
    if '폐강'in s and not re.search('도중|중도|학기중|중간|시작한뒤|진행중|시작후|개강후|중단',s) and re.search('강습|수업|강좌|교육|모집|수강|반별|인원|접수|과목|학습',s):
        t=re.sub(B+r'(강좌|강습|수업|과목|반)(가|이|는|은) 폐강(돼요|됩니다|될 수도 있어요|될 수 있어요|되면|될 경우)(?=[ ,.!]|$)',
           lambda m:m[1]+m[2]+' '+{'돼요':'열리지 않아요','됩니다':'열리지 않아요','될 수도 있어요':'열리지 않을 수도 있어요','될 수 있어요':'열리지 않을 수 있어요','되면':'열리지 않으면','될 경우':'열리지 않을 때'}[m[3]],t)
        t=re.sub(B+r'폐강될 수(?=도? 있)','수업이 열리지 않을 수',t)if not re.search('강좌[는가]|과목[은이]|수업[은이]|강습[이은]|반[이은]|강좌도|수업도|수업[이가]|수업[가-힣]+폐강',t) else t
        t=re.sub(B+r'강좌는 폐강하고 수강료를','강좌는 열지 않고 수강료를',t)
    if '이차보전'in s and re.search('대출|은행|금리|이자|융자|자금',s):
        t=re.sub(B+r'이자(?:의)? 일부를 보전(?=하|해|할|한|합)','이자 중 일부를 지원',t)
    if re.search('조건부서식',s)and re.search('엑셀|스프레드시트|표계산|계산식|셀서식|셀의|함수',s)and not re.search('신청서|문서서식|제출서류|동의서|첨부서식|파일명|서식번호',s):
        if len(t)<36:
            t=re.sub(B+r'조건부 서식을 활용해요[.]','조건에 맞는 칸을 꾸미는 조건부 서식을 써요.',t)
        if '조건에 맞'not in t:
            t=re.sub(B+r'조건부 서식(?=을 |과 |도 |의 |,| 및| 방법)','조건에 맞는 칸의 색이나 글자 모양을 자동으로 바꾸는 조건부 서식',t,count=1)
    if re.search(r'공개검증',s) and re.search(r'추천|선정|응모|포상|후보|수상|공모|작품|입상|공개검증결과',s) and not re.search('문제.{0,4}있는지|공개해|공개한|공개하여',t):
        publicly='온라인에 공개해요. 문제가 있는지 살펴봐요.' if len(t)<40 else '온라인에 공개해요. 누구나 살펴보고 문제가 있는지 확인할 수 있어요.'
        t=re.sub(B+r'온라인 공개\s*검증을 받아요\.',publicly,t)if re.search(r'(?:작품은|후보작은|후보작을|작품을) [^.]{0,22}온라인 공개',t)else t
        t=re.sub(B+r'공개\s*검증에서 결격 사유가 확인되어','공개해서 살펴본 결과 자격에 문제가 있어서',t)
    if ('서명또는인' in s or '서명또는날인' in s or '서명또는도장'in s or '서명또는(인)'in s) and not re.search('생략|서명란|불가|제외|직인|인감|하지|불필요|전자서명|별지|선택란',s):
        import signing_language
        t=signing_language.revise(s,t)
        t=re.sub(B+r'(이름|성명)과 서명 또는 도장을 (?:적어요|써요|표시해요)(?=[.]|$)',r'\1을 적고 서명하거나 도장을 찍어요',t)
        t=re.sub(r'(^|[.!?] |칸에는 |칸에 |적고 |쓰고 )서명 또는 도장을 (?:적어요|표시해요|써요)(?=[.]|$)',r'\1서명하거나 도장을 찍어요',t)
    if re.search(r'소재불명',s)and re.search(r'연락두절',s)and re.search('모두|충족',s):
        t=re.sub(r'([가-힣]+[이가]) 소재\s*불명이고 연락\s*두절인 경우도 모두 충족해야 하며,',r'\1 어디에 있는지 알 수 없고 연락도 끊겨야 해요.',t)
        t=re.sub(r'(?<![가-힣])([가-힣]+[인님])의 소재\s*불명과 연락\s*두절을 각각 증명하는 자료를 모두 내야 해요[.]',r'\1이 어디에 있는지 알 수 없다는 자료와 연락이 끊겼다는 자료를 둘 다 내야 해요.',t)
    return t

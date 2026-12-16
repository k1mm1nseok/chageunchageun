"""Counterexamples made from local word senses, not sample answer keys."""
from unittest import TestCase
from term_matching import sense_allowed as ok,local_match

class SenseTest(TestCase):
    def check(self,term,yes,no):
        for s in yes:self.assertTrue(ok(term,s),(term,s))
        for s in no:self.assertFalse(ok(term,s),(term,s))
    def test_verb(self):
        self.check('사장하다',['특허가 사장되지 않도록 연구한다.'],['직위 사장','사장님','부서장과 사장','연구 사장','연구 사장합계'])
        self.check('관장하다',['정책을 관장하는 부서'],['담당자 관장','업무를 맡은 관장님'])
        self.check('구제하다',['해충을 구제할 때'],['권리 구제 신청','피해를 구제하려고 할 때'])
        self.check('부상하다',['주요 쟁점으로 부상했다.'],['부상 시 치료','시상 부상','사고로 부상했다.'])
        self.check('유용하다',['보조금을 목적 외로 유용했다.'],['보조금 안내에 유용한 자료','자금 마련에 유용하게 썼다.'])
        self.check('사료하다',['필요하다고 사료됩니다.'],['시범 농가 사료'])
    def test_locations(self):
        self.check('전역',['군 복무 후 전역','장교로 전역한 경우'],['전국 시내 전역','훈련 장소는 도 전역'])
        self.check('플랜',['마스터 플랜 설명'],['상품명 월 정액 플랜'])
        self.check('힐링',['몸과 마음의 회복과 힐링'],['힐링 요가 수업'])
        self.check('탈취',['정보를 탈취한 경우'],['탈취 필터','수거 불가 모터 탈취'])
        self.check('프리미엄',['기본 요금에 프리미엄 추가'],['제품명 프리미엄'])
        self.check('배너, 배너 광고',['인터넷 배너 광고'],['접속 배너 선택','안내 배너'])
    def test_abbr(self):
        self.check('아이아르, IR',['스타트업의 투자 IR'],['IR 센서','투자 공지.\nIR 터치모니터','투자 대상 | IR'])
        self.check('아이피, IP',['특허 IP 보호'],['IP 주소','저작권 위반 접속 IP'])
        self.check('에이아이, AI',['생성형 AI 활용'],['AI 방역 교육','가축 AI'])
        self.check('피엠, PM',['프로젝트 PM 업무'],['미세먼지 PM','PM 운행'])
    def test_ems(self):
        record={'term':'이엠에스, EMS','aliases':['EMS']}
        for hint,yes,no in [('에너지 사용을 살피고 조절하는 체계','전력','응급'),('응급 의료 서비스','구급','에너지')]:
            r=dict(record,explanation=hint)
            self.assertTrue(local_match(r,'EMS '+yes))
            self.assertFalse(local_match(r,'EMS '+no))
            self.assertFalse(local_match(r,yes+' 우체국 국제우편 EMS'))
        self.assertFalse(ok(record['term'],'EMS'))
    def test_preserve(self):
        for k in ['환불','소급','지참','구비']:
            self.check(k+'하다',[k+' 적용',k+'하시면'],['범위'+k])
        self.assertFalse(ok('사장하다','이 기술을 사장했다. 사장 인사말'))

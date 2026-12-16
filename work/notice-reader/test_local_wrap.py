import unittest
import action_phrases as ap,reader_language as rl
class LocalTerms(unittest.TestCase):
    def test_paired(self):
        controls=[
            ('위임장','서류에 위임장을 첨부','위임장식 조명'),
            ('상환기간','대출 원금의 상환 기간 안내','상환 기간 상품권 교환'),
            ('재계약','재계약 신청 임대 조건','재계약 메뉴 번호는 일정'),
            ('보완요청','신청서 보완 요청 기한','기술 보완 요청'),
            ('미동의','신청인이 미동의한 경우','비동의어 미동의 선택'),
            ('본인부담','진료 비용은 본인 부담입니다','진료비 본인 부담 상한제'),
            ('신분증명서','신분 증명서를 제출하세요','제출 신분증명서 서식번호'),
            ('접수마감일','접수 마감일에 도착','접수 마감일 입력란 안내'),
            ('환불불가','결제 후 환불 불가','환불불가 메뉴'),
            ('추가접수','정원 미달 시 추가 접수','추가 접수번호'),
            ('연중','신청기간은 연중 상시','강연 중 신청기간 소개'),
            ('유선','담당자에게 유선으로 연락','담당자에게 유선 인터넷 문의'),
            ('관외','관외 주민도 신청 가능','도서관 이용자의 관외 대출 신청'),
            ('입수자제','해변에서 입수 자제','수영 기록 입수 자제'),
            ('입수','물놀이 중 입수 금지','수영 기록 입수 후'),
            ('경과','기간이 경과한 경우','사업의 추진 경과를 보고')
        ]
        for k,a,n in controls:
            with self.subTest(k=k):
                self.assertTrue(ap.applicable(k,a))
                self.assertFalse(ap.applicable(k,n))
                self.assertFalse(ap.applicable(k,a,'근거에 없는 풀이'))
    def test_soft_wrap_guard(self):
        self.assertTrue(ap.applicable('공시 송달','반송에 따른 공시송\n달 공고'))
        self.assertTrue(ap.applicable('자필서명','당사자가 자필\n  서명 또는 날인'))
        self.assertFalse(ap.applicable('자필서명','당사자가 자필\n       서명 또는 날인'))
        self.assertFalse(ap.applicable('소득공제','소득\n\n공제 신청'))
        self.assertFalse(ap.applicable('자필서명','제출 자필   서명'))
        self.assertFalse(ap.applicable('자필서명','제출 자필\t서명'))
        self.assertFalse(ap.applicable('연중','신청기간\n연중'))
        self.assertFalse(ap.applicable('유선','담당자 확인\n유선 인터넷'))
    def test_assigned(self):
        rows=ap.retrieve({'z':{'text':'수영장 이용 시 입수 자제'}},['z'],[])
        self.assertEqual([ap.compact(k)for _,k,_ in rows if '입수'in k],['입수자제'])
        cards=[dict(ids=[1,2,3],term=k,tone=t)for _,k,t in rows if '입수'in k]
        out=ap.addressed(cards,{1:'수영장 이용 시 입수 자제',2:'수영 기록 입수 자제',3:'물놀이 중 입수 자제'},low={3})
        self.assertEqual(out[0]['ids'],[1])
        self.assertIn('상환기간',rl.difficult('상환 기간 확인',['상환기간']))
        self.assertFalse(rl.difficult('대출금을 갚는 기간인 상환 기간을 확인해요.',['상환기간']))
    def test_homographs(self):
        for name,meaning,p,n in [
            ('호선','서로 뽑음','위원장 선출은 위원 중 호선','호 선: 3호선 A역에서 환승'),
            ('상동','위와 같음','앞의 내용과 동일한 경우 상동 표시','아파트 사거리 상동 정류장'),
            ('후문','나중에 들은 소식','회장에 관한 후문이 있다','기재 후 문의 바랍니다'),
            ('오기','잘못 적다','신청서 연락처 오기 및 누락','연락처 대조를 위해 오기 전 확인')]:
            self.assertTrue(ap.applicable(name,p,meaning))
            self.assertFalse(ap.applicable(name,n,meaning))
            self.assertFalse(ap.applicable(name,p+'\n'+n,meaning))

import unittest
import action_phrases as p
class SameSource(unittest.TestCase):
    def apply(self,s):
        hints=p.retrieve({'a':dict(text=s)},['a'],[])
        given=[dict(term=t,tone=h,ids=[1]) for _,t,h in hints]
        return {p.compact(x['term'])for x in p.addressed(given,{1:s})}
    def test_rounds(self):
        s='교육생 가접수(추첨) 이후 남은 자리만 추가접수'
        self.assertTrue({'가접수','추가접수'}<=self.apply(s))
        self.assertNotIn('가접수',self.apply('기존 신청 후 추가 접수'))
        self.assertEqual(self.apply('추가접수'),{'추가접수'})
    def test_refunds(self):
        self.assertTrue({'환불','환불불가'}<=self.apply('시작 직전 환불 신청은 가능. 사용 이후 환불 불가'))
        self.assertNotIn('환불',self.apply('결제 이후 환불 불가'))
    def test_where(self):
        self.assertTrue(p.covered_here('수수료',{'가맹점수수료'},'가맹점 수수료를 확인'))
        self.assertFalse(p.covered_here('수수료',{'가맹점수수료'},'가맹점 수수료와 카드 발급 수수료'))
        self.assertTrue(p.covered_here('세대',{'세대구성원'},'세대구성원 수 세     대'))

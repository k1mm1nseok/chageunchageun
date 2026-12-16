import unittest
from everyday import rewrite
from term_matching import matches_term
from action_phrases import scan
class OrdinaryReader(unittest.TestCase):
    def test_postpositions(self):
        for s in ('신청자께서도 확인','신청자에게만 주세요','신청자들은 제외','신청자로서 제출','신청자께서는 위임'):
            self.assertTrue(matches_term(s,['신청자']))
        for s in ('신청자격','신청자격은','예비신청자','신청자료','파일신청자에게'):
            self.assertFalse(matches_term(s,['신청자']))
        self.assertIn('관리주체',dict(scan('각 아파트 관리주체께서는 게시물을 확인하십시오.')))
    def test_role(self):
        q='위임자. 본인의 확인서 발급을 다른 사람에게 위임합니다.'
        for label in ['위임자는','일을 맡기는 사람은']:
            self.assertEqual(rewrite('확인서를 맡기는 '+label+' 서명하세요.',q),'확인서 발급을 맡기는 사람은 서명하세요.')
        self.assertEqual(rewrite('책을 맡기는 위임자는 서명하세요.',q),'책을 맡기는 사람은 서명하세요.')
    def test_valid_scope(self):
        q='면허 유효기간은 2027년 6월 2일부터 7월 4일까지입니다.'
        s='면허는 2027년 6월 2일부터 7월 4일까지 유효해요.'
        self.assertEqual(rewrite(s,q),s.replace('유효해요','인정돼요'))
        self.assertEqual(rewrite('약의 유효기간을 기록하세요.',q),'약의 유효기간을 기록하세요.')
    def test_modifier(self):
        z='별도의 소득 증빙자료를 요청할 수 있어요.'
        self.assertEqual(rewrite(z,z),'소득을 확인할 수 있는 별도의 자료를 요청할 수 있어요.')
        a='서명한 거래가 적힌 임대차계약서와 신분증을 꼭 가져가세요.'
        self.assertNotIn('적힌 집을',rewrite(a,'임차 주택의 임대차계약서 및 신분증 등'))
    def test_money(self):
        self.assertEqual(rewrite('이용료를 모두 납부해야 해요.','이용료를 납부해야 합니다.'),'이용료를 모두 내야 해요.')
        self.assertEqual(rewrite('회비의 반액 감면은 미리 신청하세요.','신청 시 회비 감면.'),'회비의 반액 감면은 미리 신청하세요.')
    def test_fake(self):
        s='내 번호가 도용돼 문자가 발송될 수 있어요.'
        self.assertEqual(rewrite(s,'번호 도용으로 문자 전송'),'누군가 내 번호를 허락 없이 써서 문자를 보낼 수 있어요.')
        t='위의 ‘명의도용방지서비스’ 항목은 그대로 두세요.'
        self.assertEqual(rewrite(t,t),t)
    def test_copy(self):
        self.assertEqual(rewrite('학생증 사본 발급을 요청해요.','학생증 사본 발급 신청'),'학생증 사본 발급을 요청해요.')
if __name__=='__main__':unittest.main()

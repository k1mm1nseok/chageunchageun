from unittest import TestCase
from ko_particles import particle,noun,method
from everyday import rewrite
class Korean(TestCase):
    def test_tail(self):
        for name,q,p in [('주민','가','이'),('회사','과','와'),('길','으로','로'),('사람','랑','이랑'),('대표','은','는'),('기관','도','도'),('입주자','께서','께서'),('주민','로서','으로서')]:
            self.assertEqual(particle(name,q),p)
        self.assertEqual(noun('담당자와 수령인의 전화번호','담당자','맡은 사람'),'맡은 사람과 수령인의 전화번호')
        self.assertEqual(noun('수령인은 신청인과 달라요.','수령인','받는 당사자'),'받는 당사자는 신청인과 달라요.')
        self.assertEqual(noun('신청인에게 연락해요.','신청인','신청자'),'신청자에게 연락해요.')
    def test_visit(self):
        x='서류는 방문 제출하고 문서 파일은 이메일로 제출하세요.'
        self.assertEqual(rewrite(x,x),'서류는 직접 가서 내고 문서 파일은 이메일로 보내세요.')
        for value in ['서류는 인터넷 또는 방문 제출하세요.','제안서를 인터넷으로 직접 제출해야 해요.']:
            y=rewrite(value,value)
            self.assertNotIn('방문 내',y)
            self.assertNotIn('직접 직접',y)
            self.assertEqual(y,rewrite(y,value))
    def test_role(self):
        t='신고인은 세입자 본인이 맞아야 해요.'
        self.assertEqual(rewrite(t,'아파트 거주지는 세입자 본인이 신청'),'신고인은 세입자 본인이 맞아야 해요.')
        t='집 소유자나 세입자 본인이 신청해요.'
        self.assertIn('집을 빌린 당사자가',rewrite(t,'주택은 세입자 본인 여부'))
    def test_method(self):
        x='스마트폰 본인 인증을 한 뒤 신청하세요.'
        self.assertEqual(method(x),'스마트폰으로 본인 인증을 한 뒤 신청하세요.')
        self.assertEqual(rewrite(x,x),'스마트폰으로 본인이 맞는지 확인한 뒤 신청하세요.')
        x='메뉴에서 휴대폰 본인 인증을 누르세요.'
        self.assertEqual(rewrite(x,x),x)

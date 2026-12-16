import unittest
from process_time import bind,table
class Named(unittest.TestCase):
    refs=['○ 납부 절차: 누리집 로그인 → 나의 내역 → 결제','○ 결제 기간: 2027. 3. 1. ~ 3. 19.']
    a='2027년 3월 1일부터 3월 19일까지 '
    b='누리집에서 로그인한 뒤, '
    c='나의 내역에서 결제해야 해요.'
    def test_shift(self):
        self.assertEqual(self.b+self.a+self.c,bind(self.refs,self.a+self.b+self.c))
        self.assertEqual([dict(순서=5,기간=6,해당단계='결제')],table({5:self.refs[0],6:self.refs[1]}))
    def test_no_shift(self):
        m=self.a+self.b+self.c
        for more in (' 16:00', ' 12시까지','(공휴일 제외)','까지 연장','이후'):
            self.assertEqual(m,bind([self.refs[0],self.refs[1]+more],m))
        for k in ('이용','로그인','로그인 및 결제','신청'):
            self.assertEqual(m,bind([self.refs[0],self.refs[1].replace('결제',k)],m))
        for t in (m.replace('19일','7일'),self.b+self.a+self.c,m.replace('결제','신청'),m.replace('뒤','경우')):
            self.assertEqual(t,bind(self.refs,t))
        self.assertEqual(m,bind(self.refs+['로그인 기간 3월 1일부터 3월 19일까지'],m))
    def test_other_path(self):
        d='수강생은 2026년 5월 9일부터 5월 11일까지 교재를 구입한 후 수업을 신청해야 해요.'
        refs=['구입 → 신청','신청기간: 2026년 5월 9일~5월 11일']
        self.assertEqual('수강생은 교재를 구입한 후 2026년 5월 9일부터 5월 11일까지 수업을 신청해야 해요.',bind(refs,d))

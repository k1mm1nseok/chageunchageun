from unittest import TestCase
from types import SimpleNamespace as B
import ruled_tables as z

class Window(TestCase):
    def setUp(self):
        x=[0,74,115,182,260]
        r=lambda i,a,b:(x[i],a,x[i+1],b)
        self.h=B(cells=[r(i,0,19) for i in range(4)])
        self.a=B(cells=[r(i,19,79 if i<2 else 49)for i in range(4)])
        self.b=B(cells=[None,None,r(2,49,79),r(3,49,79)])
        self.lines=[['신청기간','전시기간','구분','등록일'],['27.1.15.(금)~\n27.1.19.(화)','2월 1일~2월 8일','일반','1월 29일'],[None,None,'단체','1월 30일']]
        self.t=B(rows=[self.h,self.a,self.b],bbox=(0,0,260,79),extract=lambda:self.lines)
        self.p=B(edges=[dict(orientation='h',x0=115,x1=260,top=49)])
    def check(self):return z.shared_window(self.p,self.t)
    def test_parallel_periods(self):
        self.assertTrue(self.check())
        self.a.cells[0]=self.b.cells[3]=self.a.cells[3]=None
        self.assertEqual(z.open_header_sides(self.t),(0,3))
    def test_mixed_amount(self):
        self.lines[1][1]='1만원~2만원'
        self.assertFalse(self.check())
    def test_rule(self):
        self.p.edges[0]['x0']=0
        self.assertFalse(self.check())
    def test_extra(self):
        self.lines[1][0]+=' 연장 가능'
        self.assertFalse(self.check())
    def test_two_starts(self):
        self.lines[2][0]='2월 1일'
        self.assertFalse(self.check())
    def test_generic(self):
        self.lines[0][0]='참고'
        self.assertFalse(self.check())
    def test_same_date(self):
        self.lines[-1][-1]=self.lines[-2][-1]
        self.assertFalse(self.check())

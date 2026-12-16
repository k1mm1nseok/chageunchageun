from types import SimpleNamespace as O
import unittest
from glyph_owner import restore
class Owner(unittest.TestCase):
    def setUp(self):
        self.a=(0,0,70,15);self.b=(0,15,70,30)
        self.r={self.a:'12월',self.b:'월수납일'}
        self.t=O(bbox=(0,0,70,30),rows=[O(cells=[self.a]),O(cells=[self.b])],extract=lambda:[['12월'],['수납일']])
        self.p=O(chars=[dict(x0=5*i+1,x1=5*i+5,top=y,bottom=y+10,text=k)
                        for i,(y,k)in enumerate(zip([2,2,5.5,17,17,17],'12월수납일'))])
    def test_only_a_sliver_crosses(self):
        self.assertEqual(restore(self.p,self.t,self.r),{self.a:'12월',self.b:'수납일'})
    def test_not_missing_or_reordered(self):
        self.t.extract=lambda:[['21월'],['수납일']]
        self.assertIsNone(restore(self.p,self.t,self.r))
        self.t.extract=lambda:[['12월'],['납일']]
        self.assertIsNone(restore(self.p,self.t,self.r))
    def test_half_character_unassigned(self):
        self.p.chars[2].update(top=10,bottom=20)
        self.assertIsNone(restore(self.p,self.t,self.r))
    def test_new_money_digit(self):
        self.r[self.b]='월1수납일'
        self.assertIsNone(restore(self.p,self.t,self.r))

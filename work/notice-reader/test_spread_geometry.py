"""Synthetic two-topic publication and three-way leaflets."""
import unittest
from types import SimpleNamespace as O
from collections import Counter
import spread_geometry as g, panel_flow as pf
class Spreads(unittest.TestCase):
    def pair(self):
        self.l=['식당 이용 변경 공고','다음 달부터 이용 방법이 달라집니다.','휴일에는 점심을 제공하지 않아요.','행사가 있는 경우 달라질 수 있어요.',
            '평소에는 점심과 저녁 모두 제공', '저녁은 먼저 자리를 예약해 주세요.','안내 데스크에서 신청하실 수 있어요.','직원이 이용 절차를 안내합니다.','누구나 방문하여 이용 가능합니다.']
        self.r=['2. 이용 기간 안내','구분 이용 가능한 시간', '어린이 11시부터 입장 가능', '청소년 12시부터 입장 가능', '어른 13시부터 입장 가능',
           '저녁에는 별도의 이용권이 필요', '제공 시간은 상황에 따라 변경', '식사를 신청하신 분에 한하여 제공', '문의 연락처 1234-5678']
        self.source='\n'.join(a+'    '+b for a,b in zip(self.l,self.r))
        self.rows=[dict(text=t,bbox=[x,y,x+290,y+13]) for x,lines in [(23,self.l),(452,self.r)] for y,t in enumerate(lines,1) for y in [y*23]]
        self.table=O(bbox=[450,45,760,210],rows=[O(cells=[]) for _ in range(8)])
        self.chars=[]
        for v in self.rows:
            a,b,c,d=v['bbox']
            dx=(c-a)/len(v['text'])
            self.chars.extend(dict(text=t,x0=a+i*dx,x1=a+(i+1)*dx,top=b,bottom=d)for i,t in enumerate(v['text']))
    def proof(self):
        return g.trace(O(width=800,height=580,chars=self.chars,edges=[]),[self.table])
    def verify(self,proof,boxes=None):
        return g.verify(self.rows,800,580,self.source,proof,boxes or [self.table.bbox])
    def test_ruled_second_page(self):
        self.pair()
        hit=self.verify(self.proof())
        self.assertTrue(hit and hit.get('verified_print_spread'))
        parts=pf.blocks(hit)
        self.assertEqual(Counter(pf.compact(self.source)),Counter(pf.compact(''.join(t for t,v in parts))))
        self.assertTrue(all('print_span'in v for t,v in parts))
        self.assertTrue(all(('저녁에는' not in t if v['column']==1 else '점심과' not in t) for t,v in parts))
    def test_columns_are_not_interchangeable(self):
        self.pair()
        proof=self.proof()
        self.chars[0]['text'],self.chars[-1]['text']=self.chars[-1]['text'],self.chars[0]['text']
        self.assertFalse(self.verify(self.proof()))
        self.assertFalse(self.verify(proof,[[140,13,610,44]]))
        self.source=self.source.replace('13시','15시')
        self.assertFalse(self.verify(proof))
    def test_single_table_and_decorations(self):
        self.pair()
        self.table.bbox[0]=18
        self.assertFalse(self.proof())
        self.pair()
        t=O(width=800,height=580,chars=self.chars,edges=[dict(x0=22,x1=655,top=45,width=633,height=.2)])
        self.assertFalse(g.trace(t,[self.table]))
    def test_false_folds(self):
        self.assertFalse(g.folding_frame(O(rows=[O(cells=[(0,0,200,86),(200,0,400,86),(400,0,600,86)])]),600,290))
        self.assertTrue(g.folding_frame(O(rows=[O(cells=[(0,0,200,290),(200,0,400,290),(400,0,600,290)])]),600,290))

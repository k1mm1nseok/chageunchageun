"""Alternate layouts, conflicting counts, cell and role binding."""
from collections import defaultdict
import unittest,copy
import tariff_grid as g
import tariff_bands as b
from test_tariff_grid import data
def sheet(count=True):
    headers=['구역','시설명','정원','평일','주말']
    rows=([['3','','','','']] if count else [])+[
        ['서관','강당','12명','14,000','2 8,000'],
        ['서관','연습실','8명','9,000','18,000'],
        ['동관','강당','12명','14,000','21,000']]
    physical=[];boxes=[]
    for i,r in enumerate([headers]+rows,1):
        cells=[]
        for j,x in enumerate(r):
            rect=[j*100,i*20,j*100+100,i*20+20];cells.append(rect)
            physical.append(dict(bbox=rect,t=x))
        if i>1:boxes.append(cells)
    t=dict(title='교육시설 이용료',columns=headers,rows=rows,cell_boxes=boxes,header_bottom=40,
           bbox=[0,20,500,(len(rows)+2)*20],physical=physical,header_boxes=[z['bbox'] for z in physical[:5]])
    t['spec']=g.classify(t)
    return t
class Bands(unittest.TestCase):
    def test_render_verified_rows(self):
        for count in [True,False]:
            t=sheet(count);self.assertEqual(t['spec']['start'],int(count));p,s,words=data(t)
            words=[(*w[:4],b.compact(w[-1]))for w in words if w[-1]]
            self.assertTrue(g.proof(t,s,words))
            units,result,guide=g.compile_tariffs(g.fold(p,{1:t}))
            cs=result['items'][0]['clauses']
            self.assertEqual(len(cs),3)
            self.assertEqual(cs[0]['typed_fields']['fields']['fees'][1],['주말','28,000'])
            self.assertNotIn('원',cs[0]['text'])
            self.assertIn('강당',cs[0]['unit_evidence'])
            self.assertFalse(any('예약' in v['text']for v in guide['lines']))
    def test_ambiguous_amount(self):
        t=sheet();_,s,words=data(t)
        i=next(j for j,z in enumerate(words)if z[-1]=='2 8,000')
        x,y,w,h,_=words[i];words[i]=(x,y,x+3,h,'2')
        words.append((x+9,y,w,h,'8,000'))
        self.assertFalse(g.proof(t,s,words))
    def test_wrong_count_partial_or_reused_key(self):
        for index,value in [(0,'4'),(0,'3번'),(1,'합계'),(2,'0')]:
            t=sheet();t['rows'][0][index]=value;self.assertIsNone(g.classify(t))
        for index,value in [(0,''),(2,'미정'),(3,''),(4,'8,000/17,000')]:
            t=sheet();t['rows'][2][index]=value;self.assertIsNone(g.classify(t))
        t=sheet();t['rows'][3][0]=t['rows'][1][0]
        self.assertIsNone(g.classify(t))
    def test_merged_charge_or_tamper(self):
        t=sheet();t['cell_boxes'][2][4]=t['cell_boxes'][2][3];self.assertIsNone(g.classify(t))
        t=sheet();x=t['rows'][1];x[3],x[4]=x[4],x[3];self.assertFalse(g.intact(t))
    def test_no_extended_age(self):
        t=sheet()
        for title in ['회원(70세 이상) 전용 우선예약 좌석 현황','장애인(70세 이상) 전용 우선예약 객실 목록','청년 이용료']:
            t['title']=title;self.assertFalse(any(q[0] in ('대상','예약 방법')for q in b.lines(t)))
    def test_no_other_columns(self):
        for bad in ['주말 이후','감면대상','마감','당첨자','평일','평일 3%']:
            t=sheet();t['columns'][-1]=bad;self.assertIsNone(g.classify(t))

import unittest
from types import SimpleNamespace
import numeric_panels as n

class RecordProof(unittest.TestCase):
    def grid(self,first,caption='지역'):
        rows=[['구간','기준','비용',None,None],[None,None,'보통',caption,'혼합'],first]
        rows.extend([[str(i)+'명',str(i+5),str(i+2),'8,211',str(i+1)]for i in range(2,9)])
        coords=[[(0,0,10,20),(10,0,20,20),(20,0,50,10),None,None],
                [None,None,(20,10,30,20),(30,10,40,20),(40,10,50,20)]]
        coords.extend([[(i*10,j*10,i*10+10,j*10+10)for i in range(5)]for j in range(2,len(rows))])
        return n.panel([SimpleNamespace(cells=c)for c in coords],rows,0,len(rows),1)
    def test_all_printed_variants(self):
        for v in ('-','–','—','−','―','－',''):
            with self.subTest(symbol=v):
                p=self.grid(['1명','60','90','1,832',v])
                self.assertEqual(len(p['rows']),8)
                self.assertEqual(p['columns'],['구간','기준','비용 / 보통','비용 / 지역','비용 / 혼합'])
                self.assertEqual(p['rows'][0][-1],v)
                self.assertEqual(n.projection(p,0)['fields'][-1][1],v or '빈칸')
                self.assertEqual(n.projection(p,1)['fields'][0][1],'2명')
                self.assertEqual(p['cell_boxes'][0][0][1],20)
                lines=['구간 기준 비용','보통 지역 혼합']+[' '.join(z)for z in p['rows']]
                self.assertEqual(n.span(p,lines),(0,10))
                if v:
                    lines[2]=lines[2].replace(v,'0')
                    self.assertIsNone(n.span(p,lines))
    def test_ambiguous_early_row_must_not_become_a_header(self):
        for v in ('*','해당없음','- -','비고','8※','미정','확인','12 / 30','X'):
            self.assertIsNone(self.grid(['1명','60','90','1,832',v]))
    def test_distinguish_signed_measure_and_dash(self):
        self.assertTrue(n.one_value('-5'))
        self.assertFalse(n.one_value('-'))
        self.assertFalse(n.value_or_mark('--'))
        self.assertFalse(n.value_or_mark('+'))
        self.assertIsNone(self.grid(['구분','1명','2명','3명','4명']))
    def test_refuse_old_invalid_counts(self):
        p=self.grid(['1명','60','90','1,832','-'])
        for h,v in zip(p['header_paths'],p['rows'][0]):h.append(v)
        p['columns']=[' / '.join(h)for h in p['header_paths']]
        self.assertIsNone(n.projection(p,1))

from unittest import TestCase
import exact_examples as ex
import reading_map
from evidence_units import multiline_header

class Calculate(TestCase):
    def setUp(self):
        self.s='☞ 이용료 계산 예시: 한 건당 700,000원의 4%인 29,000원을 내요.'
        self.v=dict(kind='text',source='x',page=1,text=self.s,layout_evidence=[dict(text=self.s)])
    def test_quote_and_note(self):
        item=ex.proof(self.v)
        self.assertEqual(item['calculated'],28000)
        self.assertNotIn('28,000',item['text'])
        self.assertIn('29,000',item['text'])
        self.assertIn('28,000',item['source_note'])
        self.assertTrue(ex.warn([self.v],'29,000원을 내세요.'))
        valid=[]
        ex.complete(valid,['x'],{'x':self.v},reading_map)
        self.assertEqual(valid[0]['spans'][0]['quote'],self.s)
        self.assertEqual(len(valid),1)
    def test_unequivocal_only(self):
        for q in ['약 ', '최대 ', '한도 ', '10원 미만 절사 ', '소수점 버림 ', '추가 납부 ']:
            self.assertIsNone(ex.check(self.s.replace('700',q+'700')))
        self.assertIsNone(ex.check(self.s.replace('29,','28,')))
        self.assertIsNone(ex.check(self.s.split(':')[1]))
        self.assertIsNone(ex.proof(dict(self.v,ocr=True)))
        self.assertIsNone(ex.proof(dict(self.v,text=self.s.replace('29,','23,'))))
    def test_scale(self):
        data=ex.check('예시: 8만원 × 25% = 3만원')
        self.assertEqual((data['base'],data['printed'],data['calculated']),(80000,30000,20000))
        self.assertIsNone(ex.check('계산 예: 32,354원 × 12% = 3,850원'))
        self.assertIsNone(ex.check('예시: 3만원 × 20% = 6,000원'))
    def test_header(self):
        cols=['접수\n기간','지원\n한도'];r=[['상반기','500원'],['하반기','700원']]
        t=dict(method='pdf_coordinates_and_full_width_row_boundaries',columns=cols,rows=r,bbox=[7,5,130,73])
        lines=['제도','접수 지원','기간 한도','상반기 500원','하반기 700원','추가하는 말']
        p=dict(layout_evidence=[dict(text=s,bbox=[11,i*13+8,120,i*13+20])for i,s in enumerate(lines[1:-1])])
        self.assertEqual(multiline_header(p,t,lines),(1,5))
        for change in (lines+lines,lines[:2]+['기간 및 한도']+lines[3:],lines[:3]+[lines[4],lines[3]]):
            self.assertFalse(multiline_header(p,t,change))
        self.assertFalse(multiline_header(dict(p,ocr=True),t,lines))

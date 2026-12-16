import unittest
import source_bands as sb
def cell(text,a,y,c,b):return dict(text=text,bbox=[a,y,c,b])
def obj(role,name,v):return dict(role_box=role,printed_owner=name,printed_value=v)
class FormArea(unittest.TestCase):
    def setUp(self):
        self.cells=[cell('양\n도\n서',10,10,32,160),
                cell('양\n수\n인',32,10,55,90),cell('주소',55,10,100,25),
                cell('성명',55,25,100,42),cell('연락처',55,42,100,90),
                cell('양\n도\n인',32,90,55,160),cell('성명 날인',55,90,120,160)]
        self.p={'p':dict(page=2,text='양 양 주소\n수 성명\n도 인 연락처',page_geometry={'width':425},layout_cells=self.cells[:5]),
                'p2':dict(page=2,text='서 양 성명 날인 도 인',page_geometry={'width':425},layout_cells=self.cells[5:])}
        self.recs=[dict(kind='cell_grid',page=2,cells=self.cells)]
    def test_nested_label_partition(self):
        out=sb.apply(self.p,self.recs)
        self.assertEqual(list(out),['p'])
        self.assertEqual(len(self.p),2)
        self.assertEqual(out['p']['text'],self.p['p']['text']+'\n'+self.p['p2']['text'])
        code=list(sb.items(out['p']))
        self.assertIn('연락처',code[1][1]['text'])
        self.assertNotIn('연락처',code[2][1]['text'])
        party=[v for _,v in code]
        self.assertTrue(sb.verify(party,'양도인의 연락처를 쓰세요.'))
        self.assertFalse(sb.verify(party,'양수인의 연락처를 쓰세요.'))
    def test_unproven_native_text_never_replaced(self):
        self.p['p']['text']+=' 단, 이 경우를 제외함'
        self.assertEqual(sb.apply(self.p,self.recs),self.p)
        self.p['p']['text']=self.p['p']['text'].split(' 단,')[0].replace('연락처','처락연')
        self.assertEqual(sb.apply(self.p,self.recs),self.p)
    def test_changing_a_caption_and_ocr(self):
        self.p['p2']['ocr']=True
        self.assertEqual(sb.apply(self.p,self.recs),self.p)
        self.cells[1]['bbox'][3]=98
        self.assertFalse(list(sb.nested(self.cells)))
    def test_step_dates(self):
        steps=[obj('step','홍보','1월 12일 09:00'),obj('step','신청 접수','1월 14일 13:00')]
        self.assertTrue(sb.verify(steps,'신청은 1월 12일이에요.'))
        self.assertTrue(sb.verify(steps,'신청은 1월 14일 09:00부터 해요.'))
        self.assertFalse(sb.verify(steps,'홍보는 1월 12일에 해요. 접수는 1월 14일 오후 1시부터 해요.'))
        self.assertTrue(sb.verify([obj('step','홍보','11월'),obj('step','신청','상시')],'11월부터 신청할 수 있어요.'))
        self.assertFalse(sb.verify([obj('step','홍보','11월'),obj('step','신청','상시')],'신청은 언제든 가능해요.'))
        self.assertFalse(sb.verify([obj('step','신청 접수','상시'),obj('step','서류심사','접수 후 3주일 이내')],'접수 후 3주일 이내에 심사해요.'))

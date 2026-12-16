from unittest import TestCase
import printed_choices as pc,reading_map as rm,progressive as pg,typed_cells as tc
from reading_sources import AddressBook

class PrintedChoices(TestCase):
    def setUp(self):
        self.cols=['유형','신규 회원 이용불가','가격']
        lines=[['오전','가능','700원'],['오후','불가','800원']]
        tab=dict(columns=self.cols,rows=lines,cell_boxes=[[[2,7,24,23],[24,7,90,23],[90,7,151,23]]],
                 header_boxes=[[2,1,24,7],[24,1,90,7],[90,1,151,7]],coordinate_transcript=[0,3])
        pc.mark(tab)
        self.units={}
        for i,c in enumerate(lines):
            self.units[str(i)]=dict(kind='table_row',source='P',page=1,
                decision_caption=tab['decision_caption'],table_cells=dict(columns=self.cols,cells=c),
                text='\n'.join(a+': '+b for a,b in zip(self.cols,c)))
        self.p={'P':dict(page=1,text='전체 표',table_context=[tab])}
    def test_opposite(self):
        for msg in ['오전은 회원이 이용할 수 있어요.','오전은 이용할 수 없어요.','이용이 금지돼요.']:
            self.assertTrue(pc.warning([self.units['0']],msg))
            self.assertTrue(pg.verify(pg.row(['0'],'주요 안내',msg),self.units,'전체 표'))
        self.assertFalse(pc.warning([self.units['0']],'오전 가격은 700원이에요.'))
        self.assertFalse(pc.warning([self.units['1']],'오후는 이용할 수 없어요.'))
    def test_summary(self):
        k,b=rm.sources(self.units)
        flags=AddressBook(self.units,k,b,[]).payload['서로다른표기']
        self.assertEqual(len(flags),1)
        out=[]
        for repeat in range(2):pc.complete(out,k,self.units,rm)
        self.assertEqual(len(out),1)
        self.assertIn('이용 불가',out[0]['text'])
        self.assertIn('가능',out[0]['text'])
        self.assertIn('확인',out[0]['text'])
        self.assertEqual(out[0]['spans'][0]['quote'],self.units['0']['text'])
    def test_full_cell(self):
        x=pc.projects(self.units,self.p)
        self.assertEqual(len(x),2)
        for k,q in x.items():
            body=tc.claim(q)
            self.assertFalse(pc.warning([self.units[k]],body))
            self.assertIn('가격',body)
            self.assertFalse(pg.verify(pg.row([k],q['heading'],body),self.units,body))
    def test_ordinary(self):
        for title,val in [('출입가능여부','불가'),('가입여부','가능'),('신청불가능한사람','가능'),('신청 불가','불가'),('제출불가','가능한 사람')]:
            self.assertFalse(pc.pair([title],[val]))

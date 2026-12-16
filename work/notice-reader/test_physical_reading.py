"""Physical evidence, scope and workload invariants with synthetic text only."""
import copy,unittest
import layout_evidence as le, reading_map as rm, typed_cells as tc
import reader_batches, source_matrix as sm
from fact_checks import check_facts,normalize,quantities

def unit(t,**kk):
    return dict(dict(text=t,source='p2.4',page=2,kind='text'),**kk)

class Rows(unittest.TestCase):
    def setUp(self):
        self.uu=unit('장비 대여는 인당 최대 회까지 가능\n   2    7',coordinate_reading_lines=['장비 대여는 2인당 최대 7회까지 가능'])
    def test_project(self):
        self.assertEqual(sm.proof_text(self.uu),self.uu['coordinate_reading_lines'][0])
        self.assertEqual(sm.scoped_sources(['u'],{'u':self.uu})[1],self.uu['coordinate_reading_lines'][0])
        for t in ('*', self.uu['text'],self.uu['coordinate_reading_lines'][0]):
            spans=rm.original_spans([dict(i=1,q=t)],['u'],{'u':self.uu})
            self.assertEqual(spans[0]['reading_origin'],'coordinate_reading_lines')
            self.assertIn('2인당',spans[0]['quote'])
    def test_no_guess(self):
        for alter in [dict(coordinate_reading_lines=[v])for v in [
            '장비 대여는 7인당 최대 2회까지 가능','장비 대여는 2인당 최대 8회까지 가능',
            '장비 대여는 2인당 최대 7회까지 불가능', '장비 대여는 2인당 최대 7회까지 가능 1월',
            '장비 대여는 27인당 최대 회까지 가능','장비 대여는 인당 최대 회까지 가능 2 7']]+[
                {'ocr':True},{'source_quality':['missing']},{'unresolved_columns':True},{'table_cells':{'a':1}},
                {'coordinate_reading_lines':self.uu['coordinate_reading_lines']*2}]:
            self.assertEqual(sm.proof_text(dict(self.uu,**alter)),self.uu['text'],alter)
        self.assertFalse(rm.original_spans([dict(i=1,q='인당 최대 회까지')],['u'],{'u':self.uu}))
    def test_spacing(self):
        units={'k':unit('항목： ‘사용\x00가능’\n신청 5일 전')}
        spans=rm.original_spans([dict(i=1,q="항목: '사용 가능'")],['k'],units)
        self.assertIn('：',spans[0]['quote'])
        self.assertIn('\x00',spans[0]['quote'])
        self.assertFalse(rm.original_spans([dict(i=1,q='신청 3일 전')],['k'],units))
        self.assertFalse(rm.original_spans([dict(i=1,q='@')],['k'],units))
    def test_gutter(self):
        p={'panels':[[dict(text=t) for t in ss]for ss in (['신청하는 곳','새솔관'],['문의 032-123-4567','다음주까지'])]}
        self.assertEqual(le.column_text(p,'신청하는 곳 새솔관   문의 032-123-4567\n다음주까지'),['신청하는 곳\n새솔관','문의 032-123-4567\n다음주까지'])
        self.assertIsNone(le.column_text(p,'신청하는 곳 새솔관문의 032-123-4567\n다음주까지'))
        self.assertIsNone(le.column_text(p,'신청하는 곳 새솔관    문의 032-123-4576\n다음주까지'))
    def test_common_note(self):
        def note(parts,other=False):
            u={f'p2.4:t1r{j}':unit(t,kind='table_row',table_cells={'columns':['행','개편후 / 비고'],'cells':[str(j),t]}) for j,t in enumerate(parts)}
            if other:u['p2.4:t2r0']=unit('다른 일정',kind='table_row')
            x={'lines':[],'counts':{}}
            rm.projected_notes(x,list(u),u)
            return x['lines']
        self.assertEqual(len(note(['','모든 시간대','중앙 광장 경유'])[0]['spans']),2)
        for p in [['','일부 시간대','중앙 광장 경유'],['모든 시간대','','중앙 광장 경유'],['','모든 시간대','중앙 광장 미경유'],['','모든 시간대','중앙 광장 제외']]:
            self.assertFalse(note(p))
        self.assertFalse(note(['','모든 시간대','중앙 광장 경유'],True))
    def test_rates(self):
        self.assertFalse(check_facts('1ha당 60만 원','600천원/ha'))
        for src in ['650천원/ha','600천원/kg','600원/ha','600천원/ha²','600천원','1억 600천원/ha']:
            self.assertTrue(check_facts('1ha당 60만 원',src),src)
        self.assertFalse(check_facts('1명당 2000원','2,000원/인'))
        self.assertTrue(check_facts('1명당 2000원','2,000원/팀'))
        self.assertTrue(check_facts('1명당 2000원','1팀당 2,000원'))
        self.assertFalse(check_facts('한 팀은 3~8명이에요.','팀(3~8인)'))
        self.assertTrue(check_facts('한 팀은 3~8명이에요.','팀(3~8인분)'))
        self.assertFalse(check_facts('2명으로 계산','2인으로 인정'))
    def test_row_ordinal(self):
        self.assertFalse(tc.ordinal_claim('회차: 9\n시각: 15:08','9회차는 15:08이에요.'))
        self.assertTrue(tc.ordinal_claim('회차: 9\n시각: 15:08','8회차는 15:09이에요.'))
        self.assertTrue(tc.ordinal_claim('회차: 9\n시각: 15:08','9번 운행해요.'))

class Project(unittest.TestCase):
    def setUp(self):
        self.columns=['프로그램명','요일','시간','수강료(원)','모집인원(명)']
        self.row=['캘리그래피','월,금','10:00~12:00','18,000','15']
    def make(self,header,row,**opts):
        return unit('\n'.join(c+': '+a for c,a in zip(header,row)),kind='table_row',table_cells=dict(columns=header,cells=row),**opts)
    def test_catalog(self):
        u=self.make(self.columns,self.row)
        x=tc.project(u)
        self.assertEqual(x['kind'],'courses')
        self.assertIn('18,000원',tc.claim(x))
        self.assertFalse(check_facts(tc.claim(x),u['text']))
        for key in ('source_quality','parent_id','unresolved_columns'):
            self.assertFalse(tc.project(dict(u,**{key:True})))
        for c,v in [('특이사항','납부 후'),('대상','기초반'),('요일','월요일 제외'),('수강료(원)','무료(선정자만)'),('수강료(원)','미정')]:
            self.assertFalse(tc.project(self.make(self.columns+[c], self.row+[v])))
    def test_calendar(self):
        u=self.make(['일자 / 시간','5/01','5/02','5/04'],['본관','08:00','','19:32'])
        x=tc.project(u);self.assertEqual(x['kind'],'calendar')
        self.assertEqual(x['fields'][2],('5월 2일','빈칸'))
        self.assertFalse(tc.project(self.make(['일자','02/30','01/01'],['본관','08:00','19:12'])))
        self.assertFalse(tc.project(self.make(['일자','01/03','1/3'],['본관','08:00','19:12'])))
        self.assertFalse(tc.project(self.make(['항목','1/2','4/5'],['비율','08:00','19:12'])))
    def test_tables(self):
        us={'p2.4:t0r'+str(j):self.make(self.columns,self.row) for j in range(4)}
        p={'p2.4':{'table_context':[dict(method='merged_cell_rectangles_and_header_paths',columns=self.columns,rows=[self.row]*4)]}}
        self.assertEqual(len(tc.plan(us,p)),4)
        self.assertFalse(tc.plan(us,{'p2.4':dict(p['p2.4'],extraction_warnings=['missing'])}))
        self.assertFalse(tc.plan(dict(list(us.items())[:-1]),p))
        us['p2.4:t0r1']=self.make(self.columns,self.row[:-1]+['1'])
        self.assertNotIn('p2.4:t0r1',tc.plan(us,p))
    def test_work(self):
        u={i:unit('가'*k,source=i//2)for i,k in enumerate([200,170,130,180,20,40,29,25,36,61])}
        start=[list(range(8)),[8,9]]
        out=reader_batches.distribute(start,u)
        self.assertEqual(sum(out,[]),list(u));self.assertEqual(len(start),len(out))
        self.assertLess(len(out[0]),8)
        self.assertEqual(len(out[0])%2,0)
        self.assertEqual(reader_batches.distribute(start,u,runs=[list(range(8))]),start)

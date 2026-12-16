import unittest
import threshold_groups as m
class TestComplete(unittest.TestCase):
    def setUp(self):
        self.p={};self.u={}
        self.rows=[['1','참여 횟수','1회 이상'],['2','활동 시간','2시간 이상'],['3','점수','평균이 (-)가 아닐 것']]
        self.title=['번호','기준','요건']
        def add(id,bb,cols,rows):
            t=dict(bbox=bb,columns=cols,rows=rows,page=2,method='pdf_coordinates_and_full_width_row_boundaries')
            self.p[id]=dict(page=2,table_context=[t])
            for n,row in enumerate(rows):
                self.u[id+':t0r'+str(n)]=dict(source=id,page=2,kind='table_row',table_cells=dict(columns=cols,cells=row),
                  text='\n'.join(c+': '+y for c,y in zip(cols,row)))
        self.z='<참여 기록>\n다음 조건 중 두 가지 이상 충족\n번호 기준 요건\n'+'\n'.join(' '.join(l)for l in self.rows)
        add('p2.1',[0,1,200,400],['항목','기준'],[['활동',self.z]])
        add('p2.2',[50,50,193,380],self.title,self.rows)
    def test_source(self):
        groups=m.collect(self.u,self.p)
        self.assertEqual(len(groups),1)
        lead,rows=m.render(groups[0]);self.assertIn('3가지 중 2가지 이상',lead)
        self.assertIn('평균이 0이거나 0보다 큰 경우',rows[-1][1])
        self.assertEqual(m.signed_value('평균이 (-)일 때 제외할 것'),'평균이 (-)일 때 제외할 것')
    def test_incomplete(self):
        for val in [self.z.replace('두','네'),self.z.replace('두','세').replace('이상','이하'), self.z+' 예외',
                    self.z.replace('2시간','3시간'),self.z.replace('참여 기록','가점')]:
            self.assertIsNone(m.parse(val,self.title,self.rows))
        self.u.pop('p2.2:t0r1');self.assertFalse(m.collect(self.u,self.p))
    def test_nearby(self):
        self.p['p2.2']['table_context'][0]['bbox']=[100,0,160,345]
        self.assertFalse(m.collect(self.u,self.p))
    def test_untrusted(self):
        self.p['p2.2']['ocr']=True
        self.assertFalse(m.collect(self.u,self.p))
    def test_content(self):
        from reading_map import original_spans
        class Binder:pass
        Binder.original_spans=original_spans
        r={'items':[{'clauses':[{'fact_ids':['p2.2:t0r1']}]},{'clauses':[{'fact_ids':['p2.2:t0r2','p3.1:u0']}]}],'passages':self.p}
        lines=[{'text':'필수','spans':[{'id':'p2.2:t0r0'}],'role':'조건'}]
        m.attach(r,lines,self.u,list(self.u),Binder)
        self.assertEqual([s['id']for s in lines[0]['spans']],list(self.u))
        self.assertEqual(len(r['items']),2)
        self.assertEqual(r['items'][1]['clauses'][0]['fact_ids'][1],'p3.1:u0')
        self.assertEqual(len(r['items'][0]['clauses'][0]['details']),3)

import unittest,copy
import reading_map as rm, guide_protocol as gp, reading_sources as rs, source_context as sc
from test_physical_reading import unit
import ruled_tables, progressive
class Context(unittest.TestCase):
    def setUp(self):
        self.word='체험 기간 2026년 2월 3일~6일\n교육 시간 5일(목) 10:00~11:00'
    def test_qualification(self):
        self.assertIn('2026년 2월 5일(목) 10:00',sc.time_context(self.word))
        for t in [self.word.replace('목','수'),self.word.replace('~6일','~4일'), self.word.replace('~6일','~3월 6일'),self.word.replace('6일','31일'),self.word.replace('5일(목)','5일 전'),self.word.replace('5일(목)','5일')]:
            self.assertNotIn('2026년 2월 5일',sc.time_context(t))
        self.assertEqual(sc.date_conflicts('2026.2.5.(목)'),[])
        self.assertEqual(len(sc.date_conflicts('2026.2.5.(수)')),1)
    def test_never_borrow(self):
        u={'a':unit(self.word.splitlines()[0]),'b':unit(self.word.splitlines()[1])}
        l=dict(t='2026년 2월 5일 10:00부터 교육을 받아요.',role='일정',support=[dict(i=i,q='*')for i in (1,2)])
        self.assertIn('date_mismatch',rm.inspect(l,['a','b'],u)[1])
        u={'a':unit(self.word)}
        self.assertFalse(rm.inspect(dict(l,support=l['support'][:1]),['a'],u)[1])
    def test_binded_heading(self):
        ks=['a','b','c'];u={'a':unit('91번 임 시 변 경 안 내\n임시편을 안내합니다.'),'b':unit('2월 10일에 쉬는 날입니다.'),'c':unit('82번 휴무 안내',page=3)}
        data=dict(t='91번은 2월 10일에 쉬어요.',role='일정',support=[dict(i=2,q='*')])
        ok,err=rm.inspect(data,ks,u)
        self.assertFalse(err)
        self.assertEqual({s['id']for s in ok['spans']},{'a','b'})
        bad,err=rm.inspect(dict(data,t='82번은 2월 10일에 쉬어요.'),ks,u)
        self.assertIsNone(bad)
    def test_no_false_claim(self):
        u={'a':unit('신청서에 이름을 쓰세요.')}
        data=dict(t='이 문서에는 제출 방법이 없어요.',role='일정',support=[dict(i=1,q='*')])
        self.assertIn('unproven_absence',rm.inspect(data,['a'],u)[1])
    def test_map(self):
        u={'a':unit('공사 구역 위치도'),'b':unit('서쪽 초등학교\n동쪽 역\n오후 출입 통제'),'c':unit('통제 구간: 공원 동문에서 횡단 보도까지')}
        sc.map_labels(u)
        self.assertTrue(u['b']['diagram_context'])
        self.assertNotIn('diagram_context',u['c'])
        self.assertTrue(sc.diagram_claim([u['b']],'오후에 초등학교를 통제해요.'))
        self.assertFalse(sc.diagram_claim([u['b']],'그림에 동쪽 역 이름이 있어요.'))
        b=rs.AddressBook(u,list(u),rm.sources(u)[1],[])
        self.assertNotIn(2,b.index);self.assertIn(3,b.index)
    def test_coord_dash(self):
        from types import SimpleNamespace as NS
        edges=[dict(orientation='h',object_type='line',top=j,x0=i,x1=i+.38) for j in range(5) for i in range(45)]
        self.assertIsNotNone(ruled_tables.dash_settings(NS(edges=edges)))
        self.assertIsNone(ruled_tables.dash_settings(NS(edges=edges[:50])))
        self.assertIsNone(ruled_tables.dash_settings(NS(edges=[dict(t,object_type='rect_edge')for t in edges])))

class Decisions(unittest.TestCase):
    def setUp(self):
        self.u={'a':unit('가을 나들이 신청서 (앞쪽)\n참가일은 9월 23일입니다.'),'b':unit('참가비는 5000원입니다.')}
        self.k,self.d=rm.sources(self.u)
        self.book=rs.AddressBook(self.u,self.k,self.d,[])
        self.x=dict(role='비용',t='참가비는 5000원이에요.',ids=[2])
        self.y=dict(role='일정',t='9월 23일에 참가해요.',ids=[1])
        self.raw=dict(title=[],lines=[self.book.convert(x)for x in (self.x,self.y)])
        self.j=dict(decisions={'1':'keep','2':'keep'},title_ok=True,title_fix=[],corrections=[],edits=[],missing=[])
    def grade(self,**kw):
        vote=gp.decode_check(self.book,self.raw,dict(self.j,**kw))
        return rm.resolve(self.raw,vote,self.u,self.k)
    def test_lossless(self):
        self.assertEqual(len(self.grade()['lines']),2)
        for ids in ([3],[True],[1,3],[],['1'],[1.5]):
            self.assertFalse(self.book.convert(dict(self.x,ids=ids))['support'])
        self.assertEqual(self.book.addresses(self.book.convert(self.y)),self.y)
        self.assertEqual(self.book.title([dict(i=1,q='5000원')]),[])
    def test_decision(self):
        schema=gp.decisions(rm.ROLE,2)
        self.assertEqual(set(schema['properties']['decisions']['required']),{'1','2'})
        self.assertEqual(len(self.grade(decisions={'2':'keep'})['rejected']),1)
        self.assertEqual(len(self.grade(decisions={'1':'duplicate','2':'keep'})['lines']),1)
        self.assertEqual(len(self.grade(decisions={'1':'correct','2':'keep'})['rejected']),1)
        self.assertEqual(len(self.grade(edits=[dict(n=2,t='')])['rejected']),1)
    def test_affirmed_only(self):
        edit=dict(n=1,t='참가비는 6000원이에요.')
        res=self.grade(decisions={'1':'polish','2':'keep'},edits=[edit])
        self.assertEqual(res['lines'][0]['text'],self.x['t'])
        res=self.grade(decisions={'1':'correct','2':'keep'},corrections=[dict(n=1,line=dict(self.x,t=edit['t']))])
        self.assertEqual(len(res['lines']),1)
        self.assertEqual(len(res['rejected']),1)
    def test_title(self):
        z=rm.title_from([dict(i=1,q='가을 나들이 신청서 (앞쪽)')],self.k,self.u)
        self.assertEqual(z['text'],'가을 나들이 신청서')

class PrintedDayChecks(__import__('unittest').TestCase):
    def test_week_cross(self):
        from source_context import weekday_mismatch
        original='2027. 2. 8.(월)과 2027. 3. 8.(화)'
        self.assertTrue(weekday_mismatch(original,'2월 8일 화요일과 3월 8일 월요일'))
        self.assertFalse(weekday_mismatch(original,'2월 8일 월요일'))
    def test_relevant_only(self):
        from source_context import date_note
        event='2027. 2. 8.(일) 소풍, 2027. 2. 12.(금) 청소'
        self.assertIn('날짜와 요일',date_note(event,'2월 8일 소풍을 가요.'))
        self.assertFalse(date_note(event,'2월 12일에는 청소해요.'))

class ThroughTransport(__import__('unittest').TestCase):
    def test_transport_verify_render(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import reading_map as guide, progressive as pg, json
        title='시민 글쓰기 행사 안내'
        fact='청소년은 5월 6일까지 신청하세요.'
        p={'p1.1':{'page':1,'text':title},'p1.2':{'page':1,'text':fact}}
        u,_=pg.prepare(p)
        line=dict(role='신청 방법',t=fact,ids=[2])
        raw=dict(title=[dict(i=1,q=title)],purpose='행사',lines=[line])
        vote=dict(title_ok=True,title_fix=[],decisions={'1':'keep'},edits=[],corrections=[],missing=[])
        calls=[]
        def fake(req,loc,timeout):
            self.assertGreater(timeout,0)
            stage=req['text']['format']['name']
            payload=json.loads(req['input'])
            calls.append((stage,payload))
            return {'guide_check':vote,'guide_plan':raw}[stage]
        with TemporaryDirectory() as temp,patch.object(pg,'hints',return_value=[]),patch.object(pg.service,'provider_call',side_effect=fake):
            result=guide.generate(u,Path(temp),None)
            self.assertEqual([v[0]for v in calls],['guide_plan','guide_check'])
            self.assertTrue(result)
            self.assertEqual(calls[0][1]['sources']['2'],fact)
            self.assertFalse((Path(temp)/'guide-failure.json').exists())
            final={'passages':p}
            guide.attach(final,u,result)
            self.assertEqual(final['title'],title)
            self.assertEqual(final['reading_guide']['lines'][0]['text'],fact)

class ScopedHeaders(__import__('unittest').TestCase):
    def test_local_heading(self):
        import source_matrix as sm
        shared=[1,2,3,8]
        t=dict(columns=['사업','서류','서류'],rows=[['임대','본인','대리인'],['임대','신분증','위임장'],['구입','계약서','계약서']],
               cell_boxes=[[shared,[3,2,4,3],[4,2,5,3]],[shared,[3,3,4,8],[4,3,5,8]],[[1,8,3,10],[3,8,5,10],[3,8,5,10]]])
        u=dict(sm.table_rows(t))
        self.assertIn('서류 / 대리인: 위임장',u[1]['text'])
        self.assertEqual(u[2]['text'],'사업: 구입\n서류: 계약서')
        t['cell_boxes'][0][0]=[1,2,3,3]
        self.assertIsNone(sm.local_paths(t,1))
    def test_same_value_different_header(self):
        import source_matrix as sm
        t=dict(columns=['구분','오전','오후'],rows=[['비용','10원','10원']],cell_boxes=[[[1,2,3,4],[3,2,5,4],[3,2,5,4]]])
        self.assertEqual(dict(sm.table_rows(t))[0]['text'].count('10원'),2)

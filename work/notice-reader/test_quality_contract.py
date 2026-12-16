"""Quality regressions. All examples synthetic, all provider calls stubbed."""
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import progressive as pg
import scoped_guidance as scope
import source_quality as q
import grounded_phrases as plain
from test_progressive import passages
from term_matching import matches_term,lexical_text

class QualityContract(TestCase):
    def test_table_binding_and_shared_column(self):
        rows=[dict(columns=['구분','이용자','마감시각','수량'],cells=['기본',who,time,count])
              for who,time,count in [('학생','09:00','2회'),('대학생','11:00','4회')]]
        self.assertFalse(scope.table_errors(rows,'학생은 오전 9시까지 2회, 대학생은 오전 11시까지 4회예요.'))
        self.assertTrue(scope.table_errors(rows,'학생은 오전 11시까지 2회, 대학생은 오전 9시까지 4회예요.'))
        self.assertTrue(scope.table_errors(rows,'학생은 09:00까지 4회예요. 대학생은 11:00까지 2회예요.'))
    def test_shared_and_unique_dates(self):
        rows=[dict(columns=['신청방법','접수일','요금'],cells=[who,day,'30만원'])
              for who,day in [('우편','2027.4.1.'),('방문','2027.4.3.')]]
        self.assertFalse(scope.table_errors(rows,'우편은 4월 1일, 방문은 4월 3일이에요. 모두 30만원이에요.'))
        self.assertTrue(scope.table_errors(rows,'우편은 4월 3일, 방문은 4월 1일이에요. 모두 30만원이에요.'))
    def test_prose_binding(self):
        src='가족회원은 5만 원, 일반회원은 3만 원입니다.'
        self.assertFalse(scope.prose_errors(src,'일반회원은 3만원이에요. 가족회원은 5만원이에요.'))
        self.assertTrue(scope.prose_errors(src,'일반회원은 5만원이에요. 가족회원은 3만원이에요.'))
        self.assertFalse(scope.prose_errors('강좌별로 달라요.','가족회원은 3만 원이에요.'))
    def test_exclusion_caption_stops(self):
        u,_=pg.prepare(passages('신청 제외 대상','- 휴학생','- 졸업생','접수 시간','- 평일'))
        ctx=scope.list_context(u)
        keys=list(u)
        self.assertEqual(ctx,{keys[1]:keys[0],keys[2]:keys[0]})
        for t in ['휴학생은 신청할 수 있어요.','휴학생은 제외되지 않아요.']:
            self.assertTrue(scope.check_list_context(dict(ids=[keys[1]],body=t),u,ctx))
        self.assertFalse(scope.check_list_context(dict(ids=[keys[1]],body='휴학생은 신청할 수 없어요.'),u,ctx))
        u[keys[1]]['page']=2
        self.assertEqual(scope.list_context(u),{})
    def test_fee_caption(self):
        u,_=pg.prepare(passages('수수료 면제 대상','- 국가유공자'))
        ctx=scope.list_context(u)
        self.assertTrue(ctx)
        self.assertTrue(scope.check_list_context(dict(ids=list(ctx),body='수수료가 면제되지 않아요.'),u,ctx))
        self.assertFalse(scope.check_list_context(dict(ids=list(ctx),body='수수료를 내지 않아도 돼요.'),u,ctx))
    def test_fee_contradictions(self):
        src='입장료는 면제합니다. 이용료는 납부 유예입니다.'
        self.assertTrue(q.contradictions(src,'입장료는 나중에 내요. 이용료는 면제예요.'))
        self.assertFalse(q.contradictions(src,'입장료는 안 내도 돼요. 이용료는 나중에 내요.'))
        self.assertFalse(q.contradictions('입장료 면제 대상이 아닙니다.','입장료를 내야 해요.'))
    def test_local_alternatives(self):
        src='면허증 또는 여권을 내세요. 방문 또는 우편으로 접수합니다.'
        self.assertTrue(q.contradictions(src,'면허증과 여권을 모두 내세요. 방문 또는 우편 접수예요.'))
        self.assertFalse(q.contradictions(src,'면허증과 여권을 모두 낼 필요는 없어요.'))
    def test_spaced_heading(self):
        self.assertFalse(matches_term('납 부 기 간',['부기']))
        self.assertTrue(matches_term('납 부 기 간',['납부 기간']))
        self.assertEqual(lexical_text('납 부\n기 간'),'납 부\n기 간')
    def test_separate_senses(self):
        u={'k':dict(text='본세 안내입니다. 세금 상담은 내일이에요.')}
        self.assertEqual(q.scoped_hints([],u,['k']),[])
        u['k']['text']='재산세 본세가 10만원이에요.'
        self.assertEqual(q.scoped_hints([],u,['k'])[0][1],'본세')
        self.assertFalse(q.scoped_hints([dict(role='keep_original_name',term='본세',eligible_units=['k'])],u,['k']))
    def test_legal_terms_are_distinct(self):
        for src,term in [('기준 중위소득의 70% 이하','기준 중위소득'),('가구 중위소득의 50%','중위소득')]:
            self.assertEqual([n for _,n,_ in q.scoped_hints([],{'k':dict(text=src)},['k'])],[term])
    def test_plain_actions(self):
        for text,easy in [('신분증을 지참하세요.','신분증을 가져가세요.'),('세금을 납부해야 해요.','세금을 내야 해요.'),
                          ('시내에 거주하는 사람만 가능해요.','시내에 사는 사람만 가능해요.'),
                          ('유선으로 문의하세요.','전화로 문의하세요.')]:
            self.assertEqual(plain.simplify_checked(text,text),easy)
            self.assertEqual(plain.simplify_checked(text,'다른 안내'),text)
            self.assertEqual(plain.simplify_checked(text,'「'+text+'」'),text)
    def test_draft_and_review_get_same_scoped_guides(self):
        src='신청 시 구비서류를 5월 2일까지 제출해야 합니다.'
        requests=[]
        def stub(stage,idx,prompt,data,*args):
            requests.append(data)
            if stage=='quick_draft':
                return dict(rows=[dict(ids=[1],h='신청',t='신청할 때 구비서류를 5월 2일까지 내야 해요.')])
            return dict(ok=[],fix=[dict(i=1,t='신청할 때 미리 준비한 서류를 5월 2일까지 내야 해요.')],unclear=[])
        with TemporaryDirectory() as tmp,patch.object(pg,'send',side_effect=stub):
            pg.generate(passages(src),Path(tmp),dict(references=[]))
        self.assertEqual(len(requests),2)
        for req in requests:
            self.assertEqual(req['hints'][0][:2],([1],'구비서류'))
            self.assertTrue(req['원문별점검'])
        self.assertIn('구비서류',str(requests[1]['targets'][0]['쉬운말점검']))
    def test_single_row_in_full_table(self):
        p=passages('안내')
        p['p1.1']['table_context']=[dict(columns=['대상','지원액'],rows=[['일반','12만원'],['특별','15만원']])]
        units=pg.units_from(p)
        self.assertTrue(scope.other_row_errors(['p1.1:t0r0'],units,'특별은 12만원을 지원해요.'))
        self.assertFalse(scope.other_row_errors(['p1.1:t0r0'],units,'일반은 12만원을 지원해요.'))
    def test_hours_are_not_attached_to_implicit_owner(self):
        u=pg.units_from(passages('운영시간 08:00~12:00'))
        self.assertIn('이용 시간',q.plan(u,list(u),{})[next(iter(u))]['links'])
        self.assertTrue(pg.verify(pg.row(list(u),'안내','접수처 운영시간은 08:00~12:00예요.'),u,'운영시간 08:00~12:00'))
    def test_percent_boundary(self):
        from easy_language import reading_notes
        for suffix,tip in [('초과','포함하지'),('미만','포함하지'),('이하','60%와'),('이상','60%와')]:
            notes=reading_notes('비율이 60% '+suffix+'인 사람은 제외해요.',['p'],[])
            self.assertIn(tip,notes[0]['explanation'])
            self.assertNotIn('해야',notes[0]['explanation'])
    def test_notes_prioritize_meaning(self):
        c=dict(state='generated',sources=['p'],text='임대주택은 무주택세대구성원이어야 해요.',
               reading_notes=[dict(term=t,origin='numeric_boundary_rule') for t in ('50% 이하','70% 이하','만 60세 이상')])
        plain.reading_aids(c,'임대주택 신청 대상은 무주택세대구성원입니다.',[])
        terms=[n['term'] for n in c['reading_notes']]
        self.assertIn('무주택세대구성원',terms)
        self.assertIn('만 60세 이상',terms)
        self.assertEqual(len(terms),3)

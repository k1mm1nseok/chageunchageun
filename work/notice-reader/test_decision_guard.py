"""Synthetic notices with intentionally damaged model responses. Offline only."""
from unittest import TestCase
from test_scope_guidance import docs,run,clauses
from test_progressive import passages,issue
import progressive as pg
import decision_guard as dg
from grounded_phrases import simplify_checked

def generated(r):
    return '\n'.join(c['text'] for c in clauses(r) if c['state']=='generated')

class Decisions(TestCase):
    def test_equal_quantity_not_inclusive(self):
        for orig,correct,wrong in [('미만','보다 낮으면','보다 높으면'),('초과','보다 많으면','보다 적으면')]:
            self.assertFalse(issue('비율이 37% '+orig,'비율이 37%'+correct))
            for ending in (wrong,'보다 적지 않으면',' 이상',' 이하','보다 높지 않다면'):
                self.assertTrue(issue('비율이 37% '+orig,'비율이 37%'+ending))
    def test_restore_weekday_before_review(self):
        s='등록은 2027년 3월 2일(화) 10:30부터 3월 4일(목) 15:00까지입니다.'
        a='등록은 2027년 3월 2일 10:30부터 3월 4일 15:00까지예요.'
        r,_=run(docs(s),[a])
        self.assertIn('2일(화)',generated(r));self.assertIn('4일(목)',generated(r))
        self.assertTrue(issue(s,s.replace('10:30','15:00',1).replace('목) 15:00','목) 10:30')))
        self.assertTrue(issue(s,s.replace('화','수')))
    def test_age_exception_must_not_disappear(self):
        d=docs('신청 대상은 만 22~31세입니다.','다만, 졸업생은 증명서를 내면 연령 상한을 최대 2년 연장할 수 있습니다.',
               '만 32세 이상은 신청할 수 없습니다.','상담은 평일에 받습니다.')
        ans=['신청 대상은 만 22~31세예요.','졸업생은 증명서를 내면 나이 상한을 최대 2년 연장할 수 있어요.',
             '만 32세 이상은 신청할 수 없어요.','상담은 평일에 받아요.']
        ok,_=run(d,ans)
        self.assertIn('졸업생',generated(ok));self.assertNotIn('32세 이상은 신청할 수 없어요',generated(ok))
        r,_=run(d,ans,{2:'unclear'})
        self.assertEqual(generated(r),'상담은 평일에 받아요.')
        self.assertTrue(any('p2.1' in c['sources'] and 'p3.1' in c['sources'] for c in clauses(r)))
    def test_missing_exception_beneficiary_and_steps(self):
        source='다만, 대학생은 증명서를 내면 최대 4주까지 연장할 수 있습니다.'
        for t in ['다만 누구나 증명서를 내면 최대 4주까지 연장할 수 있어요.',
                  '다만 대학생은 최대 4주까지 연장할 수 있어요.',
                  '다만 대학생은 증명서를 내면 최대 4주까지 지원해요.']:
            self.assertTrue(dg.exception_error(source,t))
    def test_independent_bullets(self):
        src='* 회비는 9000원\n* 환불은 7일 이내에 신청해야 합니다.'
        u,_=pg.prepare(passages(src));self.assertEqual(len(u),2)
        r,_=run(docs(src),['회비는 9000원을 내야 해요.','환불은 9일 이내에 신청해야 해요.'])
        self.assertIn('9000원',generated(r));self.assertNotIn('9일',generated(r))
        for marker in ['다만, ','또는 ','해당 ']:
            units,_=pg.prepare(passages(src.replace('* 환불','* '+marker+'환불')))
            self.assertTrue(len(units)==1 or pg.scope.linked_runs(units)==[list(units)])
        linked,_=pg.prepare(passages('* 등록은 온라인으로 합니다.\n* 다만, 아동은 제외됩니다.'))
        self.assertEqual(len(linked),2)
        self.assertEqual(pg.scope.linked_runs(linked),[list(linked)])
    def test_column_owners(self):
        unit={'table_cells':dict(columns=['장소','여는 시간','닫는 시간'],cells=['창고','09:30','17:00'])}
        self.assertFalse(dg.cell_errors(unit,'창고의 여는 시간은 09:30이고 닫는 시간은 17:00이에요.'))
        for t in ('여는 시간은 17:00, 닫는 시간은 09:30이에요.','창고는 17:00, 09:30이에요.'):
            self.assertTrue(dg.cell_errors(unit,t))
    def test_unresolved_layout(self):
        p=passages('장비 보관소    환불 접수 13:00')
        p['p1.1']['unresolved_columns']=[p['p1.1']['text']]
        r,_=run(p,['장비 보관소는 13:00에 문을 열어요.'])
        self.assertFalse(generated(r))
    def test_ordinary_language(self):
        self.assertEqual(simplify_checked('직전 근무지에서 근로개시일 전에 확인해요.','직전 근무지와 근로개시일'), '바로 전에 일한 곳에서 일을 시작하는 날 전에 확인해요.')
        self.assertEqual(simplify_checked('직전 근무지에서 확인해요.','인사팀에서 확인'), '직전 근무지에서 확인해요.')
    def test_fee_elsewhere_and_unrelated_fee(self):
        p=docs('참가비는 3000원입니다.','다만, 회원은 면제됩니다.','참가비 3000원을 내세요.','가입비는 3000원입니다.')
        ans=['참가비는 3000원이에요.','다만, 회원은 면제돼요.','참가비 3000원을 내세요.','가입비는 3000원이에요.']
        r,_=run(p,ans,{2:'unclear'})
        self.assertNotIn('참가비',generated(r));self.assertIn('가입비',generated(r))
        self.assertTrue(any(c.get('exception_context') and '함께' in c['text'] for c in clauses(r)))
    def test_never_repair_unknown_owner(self):
        self.assertEqual(dg.mark_exception('단, 회원은 면제','누구나 면제돼요.'),'누구나 면제돼요.')
    def test_date_swap_and_incomplete_comparative(self):
        a='4월 1일 10:20부터 4월 4일 17:00까지'
        self.assertTrue(issue(a,'4월 1일 17:00부터 4월 4일 10:20까지'))
        self.assertTrue(issue('85% 초과','85%보다 높지 않아요.'))
    def test_modal_direction(self):
        self.assertTrue(issue('수강할 수 있습니다.','수강할 수 없어요.'))
        self.assertTrue(issue('연장 가능','연장할 수 없어요.'))
        self.assertTrue(issue('입장 불가능','입장할 수 있어요.'))
        self.assertFalse(issue('참여 가능','참여할 수 있어요.'))
        self.assertFalse(dg.polarity_errors('납부가 불가피합니다.','납부할 수 있어요.'))
    def test_distribution(self):
        self.assertFalse(issue('1인당 최대 2건','한 사람은 최대 2건까지 신청해요.'))
        self.assertTrue(issue('1인당 최대 2건','총 2건까지 신청해요.'))
        self.assertTrue(issue('1인당 최대 2건','한 사람은 최대 3건까지 신청해요.'))
    def test_method_specific_decisions(self):
        self.assertFalse(dg.polarity_errors('팩스 접수 불가, 창구 이용','팩스 접수는 할 수 없어요. 창구에서 접수할 수 있어요.'))
        self.assertTrue(dg.polarity_errors('온라인 신청 가능, 전화 신청 불가','전화 신청은 가능해요. 온라인 신청은 할 수 없어요.'))
        self.assertTrue(dg.polarity_errors('전자우편 신청 가능','이메일 신청은 할 수 없어요.'))

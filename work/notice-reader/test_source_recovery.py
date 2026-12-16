import unittest
from source_recovery import *
from fact_checks import normalize,thresholds,check_facts,restore_source_year_notation
from reading_map import numeric_crosscheck,inspect
import condition_links as rules,decision_guard as guard
def unit(text,p=1,**other):return dict(text=text,page=p,source='p1',kind='text',**other)
class Calendar(unittest.TestCase):
    a='□ 접수기간\n(      수) 5. 10(금  ) 12:30 ~ 5. 12(     ) 18:00'
    b='□ (접수기간) 5. 10(수) 12:30 ~ 5. 12(금) 18:00'
    def test_coordinates(self):
        self.assertTrue(printed_time(self.a,self.b))
        for bad in [self.b.replace('12:30','12:40'),self.b.replace('수)','금)').replace('금) 18','수) 18'),self.b.replace('12:30','18:00').replace('18:00','12:30',1).replace('금) 18:00','금) 18:01'),self.b.replace('5. 10','5. 12').replace('~ 5. 12','~ 5. 10'),self.b+'\n다른 날']:
            self.assertFalse(printed_time(self.a,bad))
    def test_printed_sources(self):
        from source_matrix import proof_text
        u=unit(self.a,coordinate_reading_lines=[self.b])
        self.assertEqual(proof_text(u),self.b)
        for flag in ['source_quality','ocr','parent','unresolved_columns']:
            if flag=='parent':continue
            self.assertEqual(proof_text(dict(u,**{flag:1})),self.a)
    def test_no_guessed_year(self):
        t='접수는 2030년 5월 10일(수) 12:30부터예요.'
        self.assertEqual(source_notation(t,self.b,[]),'접수는 5월 10일(수) 12:30부터예요.')
        for w in ['5월 12일','2023.5.10','작년 5.10','음력 5월 10일','5월 10일에 1년 계약']:
            self.assertEqual(source_notation(t,w,[]),t)
        self.assertIn('weekday',numeric_crosscheck(t.replace('수)','금)'),self.b))
    def test_month_notation(self):
        self.assertEqual(restore_source_year_notation('2032년 2월 사업','’32.2월 사업')[0],'’32.2월 사업')
        self.assertEqual(restore_source_year_notation('2032년 3~8월 수입','’32.3~8월 수입')[0],'’32.3~8월 수입')
        self.assertEqual(restore_source_year_notation('2032년 2월 사업','’32.2~4월 사업')[0],'2032년 2월 사업')
class Scope(unittest.TestCase):
    def test_threshold(self):
        s='임용일에 정년을 도과한 경우(만 64세)'
        self.assertEqual(numeric_crosscheck('64세를 넘긴 사람',s),[])
        self.assertIn('boundary',numeric_crosscheck('64세 이상인 사람',s))
        self.assertIn('boundary',numeric_crosscheck('64세를 넘긴 사람','정년(64세)에 도달한 사람'))
    def test_possible_denial(self):
        s='마감 전에는 변경 신청이 가능합니다. 마감 뒤에는 신청이 불가할 수 있습니다.'
        self.assertFalse(guard.polarity_errors(s,'마감하기 전에는 신청할 수 있어요. 마감 뒤에는 신청되지 않을 수 있어요.'))
        self.assertTrue(guard.polarity_errors(s,'언제든 신청할 수 있어요.'))
        self.assertTrue(guard.polarity_errors(s,'마감 후 신청할 수 없어요.'))
        self.assertTrue(guard.polarity_errors('접수 불가','접수되지 않을 수 있어요.'))
    def test_conditional_exception(self):
        src='만 17세 미만(친권자 또는 후견인 동의서 제출 시 제외)'
        self.assertFalse(rules.compare(src,'17세 미만도 친권자나 후견인의 동의서를 내면 나이 제한에서 제외돼요.'))
        self.assertTrue(rules.compare(src,'친권자의 동의서를 내면 제외돼요.'))
        self.assertTrue(decision_context(src,'친권자나 후견인의 동의서를 내면 신청할 수 있어요.'))
    def test_different_periods(self):
        s='60일 이내에 시작해야 한다. 유지 기간은 5년이다.'
        self.assertTrue(decision_context(s,'원문은 서로 다르게 말해요.'))
        self.assertFalse(decision_context(s,'60일 이내에 시작하고 5년 동안 유지해야 해요.'))
    def test_absence(self):
        def valid(s,t):return inspect(dict(t=t,role='주의할 점',support=[dict(i=1,q=s)]),['a'],dict(a=unit(s)))[1]
        self.assertNotIn('unproven_absence',valid('해외 경력은 미인정','해외 경력은 인정하지 않아요.'))
        self.assertIn('unproven_absence',valid('해외 경력 심사','해외 경력은 인정하지 않아요.'))
        self.assertIn('unproven_absence',valid('해외 경력 미인정','나이 제한은 정하지 않아요.'))
    def test_route(self):
        u={'a':unit('시내버스 운행 안내'),'b':unit('-37번 배차 변경'),'c':unit('통화 345-6789')}
        def extra():return route_heading(list(u),u,[dict(page=1,id='c',quote='통화 345-6789')],'37번 노선 문의')
        self.assertEqual([i['i'] for i in extra()],[1,2])
        u['d']=unit('-72번 노선');self.assertFalse(extra())
class Amount(unittest.TestCase):
    def test_people(self):
        self.assertFalse(check_facts('1명당 9만 원','인당 9만 원'))
        for s in ('3인당 9만 원','기업당 9만 원','상인당 9만 원','사업자 1명 총액 9만 원'):
            self.assertTrue(check_facts('1명당 9만 원',s))
    def test_thresholds(self):
        s='총급여 2천만 원(종합소득금액 1천만 원) 이하'
        self.assertFalse(numeric_crosscheck('총급여 2천만 원 이하, 종합소득금액 1천만 원 이하',s))
        self.assertTrue(numeric_crosscheck('총급여 2천만 원 이상',s))
        self.assertTrue(numeric_crosscheck('총급여 2천만 원 이하','총급여 2천만 원(세금 제외)'))
        self.assertTrue(check_facts('총급여 1천만 원 이하, 종합소득금액 2천만 원 이하',s))
        self.assertFalse(numeric_crosscheck('60% 미만','60퍼센트 미만'))
        self.assertTrue(numeric_crosscheck('60% 이상','60퍼센트 미만'))
    def test_match_label(self):
        rows=[dict(table_cells=dict(columns=['등급','인원','지원액'],cells=z))for z in [('가형','1명','80만원'),('나형','3명','각 20만원')]]
        t,e=paired_amounts(rows,'가형 1명 80만 원, 나형 3명에게 각 20만 원이에요.')
        self.assertFalse(e);self.assertIn('1명에게',t)
        self.assertTrue(paired_amounts(rows,'가형 1명 20만원, 나형 3명에게 각 80만원이에요.')[1])
        self.assertTrue(paired_amounts(rows,'가형 3명 80만 원')[1])
    def test_one_row(self):
        def box(a,s):return dict(text=s,bbox=[a,50,a+30,60])
        v=[dict(box(a,s),bbox=[a,72,a+25,82])for a,s in [(10,'직원'),(57,'7명')]]
        u=dict(a=unit('구분 모집인원',layout_evidence=[box(10,'구분'),box(52,'모집인원')]),b=unit('직원 7명',layout_evidence=v))
        def proof():return capacity_line(list(u),u,[dict(id='a',quote=u['a']['text'])],'모집 인원은 7명이에요.')
        self.assertEqual(proof(),[dict(i=2,q='직원 7명')])
        u['c']=unit('대리 3명');self.assertFalse(proof());del u['c']
        u['b']['page']=2;self.assertFalse(proof());u['b']['page']=1
        u['b']['text']+=' 이내';self.assertFalse(proof());u['b']['text']='직원 7명'
        v[1]['bbox']=[111,72,143,82];self.assertFalse(proof())

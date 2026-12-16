import unittest
from reporting_window import bind
from fact_checks import check_facts
class Window(unittest.TestCase):
    q='담당 기관은 분기 보고(활동 실적 및 증빙 서류 제출)를 해야 한다. 지원금은 매월 준다.'
    t='담당 기관은 분기마다 활동 실적과 증빙 서류를 보고해야 해요. 지원금은 매월 지급해요.'
    def test_period_bound_to_same_activity(self):
        out=bind(self.q,self.t)[0]
        self.assertIn('한 분기(석 달) 동안의 활동 실적과 증빙 서류',out)
        self.assertIn('매월 지급',out)
        self.assertFalse(check_facts(out,self.q))
        self.assertNotIn('마다',out)
        self.assertEqual(bind(self.q,out)[0],out)
    def test_no_new_deadline_or_automatic_frequency(self):
        for q in [self.q.replace('분기','3분기'),self.q.replace('분기','지난 분기'),self.q.replace('분기','반기'),self.q.replace('실적','지출'),self.q.replace('분기 보고','분기 보고서')]:
            self.assertEqual(bind(q,self.t)[0],self.t)
        for t in ['지원금은 석 달마다 지급되므로 확인하세요.','한 분기(석 달) 동안 제출해요.','여섯 달 안에 내세요.','보고서는 석 달 이내에 작성해요.']:
            self.assertTrue(check_facts(t,'연말 보고'),t)

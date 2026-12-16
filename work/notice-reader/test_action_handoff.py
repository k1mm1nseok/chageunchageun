import unittest
import action_handoff as m
import action_finish as f,reading_map as core
class ActionAudit(unittest.TestCase):
    def setUp(self):
        self.base=dict(핵심=[dict(t='등록은 3월 2일까지예요.',ids=[2])],
                       상황=[dict(n=2,t='서류는 되돌려 주지 않아요.',ids=[7])],
                       원문={2:'등록 기한 3월 2일',4:'승인 후 반드시 담당자와 상담한 뒤 본인 이름으로 등록',7:'서류는 반환하지 않음'},
                       본문후보=[dict(p=1,t='승인 후 담당자와 반드시 상담한 뒤 본인 이름으로 등록하세요.',ids=[4])])
        self.selection={'role':'할 일','why':'할 일과 서류','delta':'담당자와 반드시 상담'}
        self.report=dict(이번결정=dict(p1=self.selection,s2='앞으로'),add=[],ahead=[])
    def test_critical(self):
        task,request,ask=m.plan(self.base,f.schema(core.ROLE))
        self.assertTrue(ask)
        self.assertEqual(set(request['properties']['이번결정']['required']),{'p1','s2'})
        self.assertEqual(m.decisions(self.base,self.report),dict(add=[dict(self.selection,p=1)],ahead=[2]))
        self.assertEqual(task['본문후보'],self.base['본문후보'])
    def test_protected_fields(self):
        for wrong in [dict(p1='앞으로',s2='앞으로'),dict(p1='이미있음'),dict(p2='불명확',s2='그대로'),dict(p1=dict(self.selection,t='자유 입력'),s2='그대로')]:
            self.assertIsNone(m.decisions(self.base,dict(self.report,이번결정=wrong)))
    def test_ignore_transfers(self):
        v=dict(self.report,이번결정=dict(p1='불명확',s2='그대로'),add=[dict(self.selection,p=1)],ahead=[2])
        self.assertEqual(m.decisions(self.base,v),dict(add=[],ahead=[]))
    def test_not_a_global_bag(self):
        b='신청 후 본인이 직접 환불 서류를 제출해야 해요.'
        self.assertTrue(m.maybe(b,['신청 후 본인이 직접 요금을 내세요.','대리인은 환불 서류를 제출해야 해요.'],'본인이 직접 환불 서류 제출'))
        self.assertFalse(m.maybe(b,[b],'제출'))
    def test_basic_notice(self):
        d=dict(핵심=[dict(t='5월에 열려요.')],원문={},상황=[],본문후보=[])
        self.assertFalse(m.plan(d,f.schema(core.ROLE))[2])

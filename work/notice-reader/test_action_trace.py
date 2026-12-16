import unittest
from types import SimpleNamespace
import action_trace as trace
import decision_slots as slots
import reading_map

class ActionTrace(unittest.TestCase):
    def setUp(self):
        raw=['온라인에서 혜택을 신청하세요.', '등록 신청은 2027년 3월 5일 오후 4시까지 받습니다.', '접수된 신청은 취소가 불가합니다.']
        self.keys=[f'p1.{i}:u1' for i in range(1,4)]
        self.units={k:dict(source=k.split(':')[0],page=1,kind='text',text=q)for k,q in zip(self.keys,raw)}
        self.labels=dict(enumerate(raw,1))
        data={i:dict(i=i,q=q)for i,q in self.labels.items()}
        self.book=SimpleNamespace(raw=data,labels=self.labels,payload={},convert=lambda x:dict(role=x['role'],t=x['t'],support=[data[i] for i in x['ids']]))
        self.a=dict(lines=[dict(text='인터넷으로 신청해요.',role='신청 방법',proposal=1,spans=[dict(id=self.keys[0],quote=raw[0])])],counts={})
        self.p=[dict(n=1,line=dict(role='신청 기간',ids=[1,2],t='3월 5일 오후 4시까지 인터넷으로 신청해요.'))]
    def test_never_publishes(self):
        import copy
        before=copy.deepcopy(self.a)
        qs=trace.questions(self.a,self.book,self.p)
        self.assertEqual(self.a,before)
        self.assertEqual([q['anchor'][0]for q in qs],[3,2])
        self.assertFalse(any('t'in q for q in qs))
        self.assertEqual(len(trace.questions(self.a,self.book,self.p,['2'])),1)
        self.book.payload['lower_confidence']=[2,3]
        self.assertEqual(trace.questions(self.a,self.book,self.p),[])
    def test_suppressed_deadline(self):
        q=trace.questions(self.a,self.book,self.p)
        s=dict(role='신청 기간',ids=[2],t='등록 신청은 2027년 3월 5일 오후 4시까지 받아요.')
        slots.fulfill(self.a,q,dict(대조결과={'q1':'secondary','q2':{'add':s}}),self.book,self.keys,self.units,reading_map)
        self.assertEqual(self.a['decision_checks'][1]['status'],'added')
        self.assertEqual(self.a['lines'][1]['spans'][0]['id'],self.keys[1])
        self.assertEqual(len(trace.questions(self.a,self.book,self.p)),1)
    def test_wrong_or_missing(self):
        qs=trace.questions(self.a,self.book,self.p)
        for q in [dict(role='기간',ids=[1],t=self.labels[2]),dict(role='기간',ids=[2],t='등록은 2027년 3월 6일 오후 5시까지예요.'),dict(role='결과',ids=[2],t='결과 발표는 2027년 3월 5일 오후 4시예요.')]:
            slots.fulfill(self.a,qs,{'대조결과':{'q2':{'add':q}}},self.book,self.keys,self.units,reading_map)
            self.assertEqual(len(self.a['lines']),1)
    def test_disclaimer(self):
        qs=trace.questions(self.a,self.book,self.p)
        bad=dict(role='주의할 점',ids=[3],t='취소할 수 없으니 담당자에게 문의하세요.')
        slots.fulfill(self.a,qs,{'대조결과':{'q1':{'add':bad}}},self.book,self.keys,self.units,reading_map)
        self.assertEqual(len(self.a['lines']),1)
    def test_procedure(self):
        yes=trace.traits
        self.assertTrue(yes('신청이 완료됐는지 확인해요.')&yes('신청 완료 확인'))
        self.assertTrue(yes('오류가 없으면 저장하세요.')&yes('저장 버튼을 누릅니다.'))
        self.assertTrue(yes('승인 후 취소나 변경은 불가능해요.')&yes('신청을 취소할 수 없어요.'))
        self.assertFalse(yes('전기차 상품 안내문'))
        self.assertFalse(yes('시스템 관리자를 지정합니다.'))
        self.assertTrue(yes('담당자는 안전요원을 배치해야 합니다.'))
        self.assertTrue(yes('사용료와 인원 중 어린이 수와 성인 수',True)&yes('총인원과 어린이 수를 적어요.',True))
    def test_same_clocks(self):
        self.assertIn(('clock',16,30),trace.numbers('오후 4시 반까지'))
        self.assertIn(('clock',16,30),trace.numbers('16:30까지'))
        self.assertNotIn(('clock',4,0),trace.numbers('4시간'))
        self.assertIn(('clock',0,0),trace.numbers('오전 12시'))

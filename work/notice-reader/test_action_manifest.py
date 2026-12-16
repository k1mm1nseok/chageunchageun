import unittest
from types import SimpleNamespace
import reading_map, action_manifest as m, decision_slots, decision_reconcile
from reading_sources import AddressBook

class StepTests(unittest.TestCase):
    def setUp(self):
        raw=['이용 조건과 유의 사항', '구분: 가족 요건\n내용: 함께 등록된 부모와 자녀를 모두 포함합니다.\n※ 세대분리된 배우자도 같은 세대에 포함합니다.', '수급자, 차상위계층이면서 가구 소득 기준 75% 이하', '우편 접수는 마감일 도착분까지 인정합니다.', '요금: 이용료 3,000원, 일일 입장은 5,000원']
        self.keys=[f'p1.{i}:u1'for i in range(1,len(raw)+1)]
        self.units={k:dict(source=k.split(':')[0],page=1,kind='text',text=q)for k,q in zip(self.keys,raw)}
        self.book=AddressBook(self.units,self.keys,dict(sources=dict(enumerate(raw,1))),[])
        self.signals=m.actions(self.book)
        self.result=dict(lines=[],counts={})
    def test_absent(self):
        book=SimpleNamespace(payload={'lower_confidence':[3]},labels={1:'교통편을 안내합니다.',2:'작성 예시: 우편 소인일 기준',3:'우편은 도착한 날 기준입니다.'})
        self.assertFalse(m.actions(book))
    def choose(self,term):
        return next((k,e)for k,e in self.signals.items()if term in e['keys'])
    def test_partial_row(self):
        k,e=self.choose('배우자')
        source=self.book.labels[e['at']]
        a=[dict(text='등록된 가족 모두를 포함해요.',spans=[dict(quote=source)])]
        self.assertFalse(m.evidence(e,a))
        a[0]['text']='배우자와 주소가 달라도 같은 세대에 포함해요.'
        self.assertTrue(m.evidence(e,a))
        a[0]['spans'][0]['quote']='배우자'
        self.assertFalse(m.evidence(e,a))
    def test_threshold(self):
        k,e=self.choose('수급')
        self.assertFalse(m.expresses(e,'기초생활수급자나 차상위계층이고 소득이 80% 이하여야 해요.'))
        self.assertFalse(m.expresses(e,'소득의 75% 이하예요.'))
        self.assertTrue(m.expresses(e,'수급자나 차상위계층이고 가구 소득이 75% 이하여야 해요.'))
        _,e=self.choose('돈')
        self.assertFalse(m.expresses(e,'요금은 3,000원이에요.'))
        self.assertTrue(m.expresses(e,'이용료는 3,000원, 하루 입장은 5,000원이에요.'))
    def test_uncertain(self):
        for verdict in ('unclear','context',''):
            r=m.trace(self.result,self.signals,{'step_review':{k:verdict for k in self.signals}},self.book)
            self.assertEqual(r,[])
            self.assertEqual(self.result['lines'],[])
    def _slots(self):
        k,e=self.choose('우편')
        return e,m.trace(self.result,self.signals,{'step_review':{k:'essential'}},self.book)
    def test_scope_and_reference(self):
        e,qs=self._slots()
        self.assertEqual(qs[0]['anchor'],[e['at']])
        for t,i in [('우편으로도 신청할 수 있어요.',e['at']),('우편은 마감일에 도착해야 해요.',1),('우편은 7월 31일까지 도착해야 해요.',e['at'])]:
            line=dict(t=t,ids=[i],role='신청 방법')
            decision_slots.fulfill(self.result,qs,{'대조결과':{'q1':{'add':line}}},self.book,self.keys,self.units,reading_map)
            self.assertFalse(self.result['lines'])
    def test_fulfill(self):
        e,qs=self._slots()
        line=dict(t='우편으로 신청하면 마감일까지 도착해야 해요.',ids=[e['at']],role='신청 방법')
        for _ in range(2):
            decision_slots.fulfill(self.result,qs,{'대조결과':{'q1':{'add':line}}},self.book,self.keys,self.units,reading_map)
            self.assertEqual(len(self.result['lines']),1,self.result)
    def test_schema(self):
        from guide_protocol import decisions
        original=decision_reconcile.extend(decisions(['대상'],3),[])
        out=m.schema(original,self.signals)
        self.assertEqual(out['$defs'],original['$defs'])
        self.assertEqual(out['required'].count('step_review'),1)
        self.assertEqual(set(out['properties']['step_review']['properties']),set(self.signals))
        self.assertNotIn('step_review',original['required'])
if __name__=='__main__':unittest.main()

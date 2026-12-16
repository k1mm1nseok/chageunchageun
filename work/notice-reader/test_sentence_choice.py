import unittest
import sentence_choice as sc,action_finish as af,action_handoff as ah,added_value as av
from notice_relations import flat
class Selection(unittest.TestCase):
    def test_literal_range(self):
        t='학원을 다니는 사람은 매달 8일 신청할 수 있어요. 3월 1일에는 열지 않아요.'
        self.assertEqual(len(sc.parts(t)),2)
        self.assertEqual(sc.parts(t)[1],'3월 1일에는 열지 않아요.')
        x='2026. 3. 5. 에 담당자와 전화한 후 서류를 보냅니다. 3월 4일은 보낼 수 없습니다.'
        self.assertIn('2026. 3. 5.',sc.parts(x)[0])
        x+=' 다른 지역은 또 다른 조건을 보고 적용해야 하는지 거주하는 지역의 담당자에게 전화해서 접수가 가능한지 여부를 확인한 후 알려 준 곳으로 신청서를 보내면 담당자가 다시 확인해요.'
        self.assertTrue(all(p in x and 2<=len(flat(p))<=84 for p in sc.parts(x)))
        self.assertEqual(flat(x),''.join(map(flat,sc.parts(x))))
    def test_source_binding(self):
        rows={1:['서명해요.','우편으로 내세요.'],2:['사진을 붙이세요.']}
        v=dict(add=[dict(p=1,delta=2),dict(p=2,delta=2),dict(p=2,delta=True)],ahead=[1],이번결정={'p2':dict(delta=1),'s1':'앞으로','p4':dict(delta=1)})
        u=sc.decode(v,rows)
        self.assertEqual([a['delta']for a in u['add']],['우편으로 내세요.','',''])
        self.assertEqual(u['이번결정']['p2']['delta'],rows[2][0])
        self.assertFalse(u['이번결정']['p4']['delta'])
        self.assertEqual(v['add'][0]['delta'],2)
        for injection in (-1,0,True,'1','서명해요.',[],{}):
            self.assertFalse(sc.decode({'add':[dict(p=1,delta=injection)]},rows)['add'][0]['delta'])
    def test_priorities_use_text(self):
        d=dict(제목='공고',원문={1:'신청할 때 반드시 원본 제출',2:'주민 신청'},핵심=[dict(n=1,t='지역 주민이 신청해요.',ids=[2])],상황=[],본문후보=[dict(p=1,t='신청할 때 반드시 증명서 원본을 제출하세요.',ids=[1])])
        s=af.schema(['신청 방법'])
        b,s1,p,idx=sc.encode(d,s,av.DELTA)
        self.assertIsInstance(d['본문후보'][0]['t'],str)
        self.assertNotIn('4~32자',p)
        self.assertEqual(s1['properties']['add']['items']['properties']['delta']['type'],'integer')
        self.assertEqual(s['properties']['add']['items']['properties']['delta']['type'],'string')
